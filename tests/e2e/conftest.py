"""Shared fixtures for the browser end-to-end suite (``pytest -m e2e``).

The suite only runs when ``-m`` selects ``e2e``; any other run skips these
tests, so a plain ``uv run pytest`` needs neither Playwright nor a browser.
Install with ``uv sync --extra e2e && uv run playwright install chromium``.

Environment knobs:

* ``E2E_SLOWMO_MS``: delay between Playwright actions, so recorded videos are
  watchable. Defaults to 300 when ``--video`` is on, else 0.
* ``PLAYWRIGHT_CHROMIUM_EXECUTABLE``: launch this Chromium binary instead of
  the one ``playwright install`` downloads (for containers with a
  preinstalled browser of a different build).
"""

from __future__ import annotations

import importlib.util
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
EXTRACTOR_WEB = REPO_ROOT / "skills" / "data-extractor" / "web"

_HAVE_PLAYWRIGHT = importlib.util.find_spec("pytest_playwright") is not None
if not _HAVE_PLAYWRIGHT:
    # Without the e2e extra, the page/context fixtures do not exist.
    collect_ignore_glob = ["test_*.py"]


def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    """Skip e2e tests unless the run explicitly selected them with ``-m e2e``."""
    if "e2e" in (config.option.markexpr or ""):
        return
    skip = pytest.mark.skip(reason="browser e2e test: run with `pytest -m e2e`")
    for item in items:
        if item.get_closest_marker("e2e"):
            item.add_marker(skip)


# --------------------------------------------------------------------------
# Browser / context configuration (overrides pytest-playwright fixtures)
# --------------------------------------------------------------------------

VIEWPORT = {"width": 1280, "height": 720}


def _slowmo_ms(pytestconfig: pytest.Config) -> int:
    env = os.environ.get("E2E_SLOWMO_MS")
    if env is not None:
        return int(env)
    video = pytestconfig.getoption("video", default="off")
    return 300 if video in ("on", "retain-on-failure") else 0


if _HAVE_PLAYWRIGHT:
    from playwright.sync_api import Error as PlaywrightError

    @pytest.fixture(scope="session")
    def browser_type_launch_args(browser_type_launch_args, pytestconfig):
        args = dict(browser_type_launch_args)
        exe = os.environ.get("PLAYWRIGHT_CHROMIUM_EXECUTABLE")
        if exe:
            args["executable_path"] = exe
        slowmo = _slowmo_ms(pytestconfig)
        if slowmo and not args.get("slow_mo"):
            args["slow_mo"] = slowmo
        return args

    @pytest.fixture(scope="session")
    def browser_context_args(browser_context_args):
        return {
            **browser_context_args,
            "viewport": VIEWPORT,
            "record_video_size": VIEWPORT,
            "accept_downloads": True,
        }

    @pytest.fixture(autouse=True)
    def _offline_cdn(context):
        """Serve the Tailwind CDN script locally when the network blocks it.

        index.html loads Tailwind from cdn.tailwindcss.com, and the app hides
        its panels with Tailwind's ``hidden`` class. Try the real CDN first so
        videos look right; fall back to a stub defining the classes the app's
        behaviour depends on (``hidden`` panels, the absolutely positioned
        drawing layer over the image), so tests are deterministic offline.
        """
        stub = (
            "(function(){var s=document.createElement('style');"
            "s.textContent='.hidden{display:none!important}.relative{position:relative}"
            ".absolute{position:absolute}.inset-0{inset:0}.inline-block{display:inline-block}"
            ".w-full{width:100%}.flex{display:flex}.gap-2{gap:.5rem}.gap-3{gap:.75rem}';"
            "document.head.appendChild(s);})();"
        )

        def handle(route):
            try:
                resp = route.fetch(timeout=5000)
                if resp.ok:
                    route.fulfill(response=resp)
                    return
            except PlaywrightError:  # host blocked or offline: use the stub
                pass
            route.fulfill(status=200, content_type="application/javascript", body=stub)

        context.route(re.compile(r"^https://cdn\.tailwindcss\.com/.*"), handle)
        # Fail fast: nothing in these apps should take 10 s to appear.
        context.set_default_timeout(10_000)

    @pytest.fixture(autouse=True)
    def console_errors(request, context):
        """Fail any test whose pages log a console error or throw.

        Tests that trigger an error on purpose declare the expected messages
        with ``@pytest.mark.allow_console_errors(r"regex", ...)``.
        """
        errors: list[str] = []
        context.on(
            "console",
            lambda msg: (
                errors.append(f"console.{msg.type}: {msg.text}")
                if msg.type == "error"
                else None
            ),
        )
        context.on("weberror", lambda err: errors.append(f"pageerror: {err.error}"))
        yield errors
        marker = request.node.get_closest_marker("allow_console_errors")
        allowed = [re.compile(p) for p in (marker.args if marker else ())]
        unexpected = [e for e in errors if not any(p.search(e) for p in allowed)]
        assert not unexpected, "Unexpected browser console errors:\n" + "\n".join(
            unexpected
        )


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        "allow_console_errors(*patterns): console errors a test expects (regexes)",
    )


# --------------------------------------------------------------------------
# data-extractor server
# --------------------------------------------------------------------------


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture(scope="session")
def extractor_url(tmp_path_factory) -> str:
    """Start skills/data-extractor/web/server.py with uvicorn; yield its URL."""
    pytest.importorskip("fastapi")
    pytest.importorskip("multipart")
    port = _free_port()
    log = (tmp_path_factory.mktemp("extractor-server") / "server.log").open("w")
    proc = subprocess.Popen(
        [
            sys.executable,
            "-m",
            "uvicorn",
            "server:app",
            "--app-dir",
            str(EXTRACTOR_WEB),
            "--host",
            "127.0.0.1",
            "--port",
            str(port),
        ],
        stdout=log,
        stderr=subprocess.STDOUT,
        env={**os.environ, "ANTHROPIC_API_KEY": ""},
    )
    url = f"http://127.0.0.1:{port}"
    deadline = time.monotonic() + 30
    while True:
        if proc.poll() is not None:
            raise RuntimeError(f"server exited early; see {log.name}")
        try:
            with urllib.request.urlopen(url + "/", timeout=1) as r:
                if r.status == 200:
                    break
        except OSError:
            if time.monotonic() > deadline:
                proc.kill()
                raise RuntimeError(f"server not ready after 30s; see {log.name}")
            time.sleep(0.1)  # readiness poll for a subprocess, not a test wait
    yield url
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
    log.close()


# Known values plotted in the synthetic chart; mocked extraction returns them.
CHART_CATEGORIES = ["A", "B", "C", "D", "E"]
CHART_VALUES = [3.0, 7.0, 2.0, 9.0, 5.0]


@pytest.fixture(scope="session")
def chart_png(tmp_path_factory) -> Path:
    """A synthetic bar chart with known values (no real data)."""
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    path = tmp_path_factory.mktemp("charts") / "synthetic_bar.png"
    fig, ax = plt.subplots(figsize=(6, 4), dpi=100)
    ax.bar(CHART_CATEGORIES, CHART_VALUES, color="#3b82f6")
    ax.set_xlabel("Group")
    ax.set_ylabel("Expression (a.u.)")
    ax.set_title("Synthetic expression by group")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path
