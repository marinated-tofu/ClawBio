"""Shared fixtures for the browser end-to-end suite (``pytest -m e2e``).

The suite only runs when ``-m`` selects ``e2e``; any other run skips these
tests, so a plain ``uv run pytest`` needs neither Playwright nor a browser.
Install with ``uv sync --extra e2e --extra data-extractor`` and
``uv run playwright install chromium``.

Environment knobs:

* ``E2E_LIVE_ANTHROPIC_API_KEY``: enables the ``e2e_live`` tests, which run
  the data-extractor's real Claude vision pipeline. It is passed to the server
  as ``ANTHROPIC_API_KEY``; no other ANTHROPIC_* variable is ever forwarded.
* ``E2E_SLOWMO_MS``: delay between Playwright actions, so recorded videos are
  watchable. Defaults to 300 when ``--video`` is on, else 0.
* ``PLAYWRIGHT_CHROMIUM_EXECUTABLE``: launch this Chromium binary instead of
  the one ``playwright install`` downloads.
"""

from __future__ import annotations

import importlib.util
import json
import os
import re
import socket
import subprocess
import sys
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
EXTRACTOR_WEB = REPO_ROOT / "skills" / "data-extractor" / "web"
TAILWIND_CSS = Path(__file__).parent / "assets" / "tailwind-data-extractor.css"
LIVE_KEY_ENV = "E2E_LIVE_ANTHROPIC_API_KEY"

_HAVE_PLAYWRIGHT = importlib.util.find_spec("pytest_playwright") is not None
if not _HAVE_PLAYWRIGHT:
    # Without the e2e extra, the page/context fixtures do not exist.
    collect_ignore_glob = ["test_*.py"]


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        "allow_console_errors(*patterns): console errors a test expects (regexes)",
    )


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

# Tall enough that the whole synthetic chart is on screen under the app header.
VIEWPORT = {"width": 1280, "height": 900}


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
    def _tailwind(context):
        """Give the app its real styling even when the Tailwind CDN is blocked.

        index.html loads the Tailwind v3 Play CDN script. Try the real CDN;
        if it is unreachable, answer the script request with a tiny script
        that injects tests/e2e/assets/tailwind-data-extractor.css, a Tailwind
        v3 CLI build of exactly the classes index.html and app.js use.
        """
        css = TAILWIND_CSS.read_text()
        fallback = (
            "(function(){var s=document.createElement('style');s.dataset.e2e='tailwind';"
            f"s.textContent={json.dumps(css)};document.head.appendChild(s);}})();"
        )

        def handle(route):
            try:
                resp = route.fetch(timeout=5000)
                if resp.ok:
                    route.fulfill(response=resp)
                    return
            except PlaywrightError:  # host blocked or offline
                pass
            route.fulfill(
                status=200, content_type="application/javascript", body=fallback
            )

        context.route(re.compile(r"^https://cdn\.tailwindcss\.com/.*"), handle)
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


# --------------------------------------------------------------------------
# data-extractor server
# --------------------------------------------------------------------------


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _start_server(log_dir: Path, api_key: str | None):
    """Run skills/data-extractor/web/server.py under uvicorn; wait until ready."""
    pytest.importorskip("fastapi")
    pytest.importorskip("multipart")
    env = {k: v for k, v in os.environ.items() if not k.startswith("ANTHROPIC")}
    env.pop(LIVE_KEY_ENV, None)
    if api_key:
        env["ANTHROPIC_API_KEY"] = api_key
    port = _free_port()
    log = (log_dir / "server.log").open("w")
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
        env=env,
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
                raise RuntimeError(
                    f"server not ready after 30s; see {log.name}"
                ) from None
            time.sleep(0.1)  # readiness poll for a subprocess, not a test wait
    return proc, log, url


def _stop_server(proc, log) -> None:
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
    log.close()


@pytest.fixture(scope="session")
def extractor_url(tmp_path_factory) -> str:
    """The real server with no model credentials (Claude is unavailable)."""
    proc, log, url = _start_server(
        tmp_path_factory.mktemp("extractor-offline"), api_key=None
    )
    yield url
    _stop_server(proc, log)


@pytest.fixture(scope="session")
def live_extractor_url(tmp_path_factory) -> str:
    """The real server calling Claude; skipped without E2E_LIVE_ANTHROPIC_API_KEY."""
    key = os.environ.get(LIVE_KEY_ENV)
    if not key:
        pytest.skip(f"live AI test: set {LIVE_KEY_ENV} to run the real Claude pipeline")
    pytest.importorskip("anthropic")
    proc, log, url = _start_server(
        tmp_path_factory.mktemp("extractor-live"), api_key=key
    )
    yield url
    _stop_server(proc, log)


# --------------------------------------------------------------------------
# Synthetic charts with known values and known pixel geometry
# --------------------------------------------------------------------------


@dataclass
class Chart:
    """A rendered synthetic chart and its ground truth.

    Boxes are (left, top, width, height) in image pixels, origin top-left.
    ``plot_box`` is the axes' tight bbox (ticks, tick labels, axis labels and
    title included), which is what a user would draw around.
    """

    name: str
    path: Path
    width: int
    height: int
    plot_box: tuple[float, float, float, float]
    axes_box: tuple[float, float, float, float]
    x_label: str
    y_label: str
    x: list
    y: list[float]
    y_range: tuple[float, float]
    x_range: tuple[float, float] | None = None
    err: list[float] | None = None
    series_name: str = "Series 1"
    extra: dict = field(default_factory=dict)

    def plot_box_pct(self) -> tuple[float, float, float, float]:
        left, top, w, h = self.plot_box
        return (
            left / self.width * 100,
            top / self.height * 100,
            w / self.width * 100,
            h / self.height * 100,
        )


def _render(name: str, out: Path, draw) -> Chart:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    dpi = 100
    fig, ax = plt.subplots(figsize=(8, 4.4), dpi=dpi)
    truth = draw(ax)
    fig.subplots_adjust(left=0.1, right=0.95, top=0.88, bottom=0.16)
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    width, height = (int(v) for v in fig.canvas.get_width_height())

    def to_box(bb, pad=0.0):
        return (
            bb.x0 - pad,
            height - bb.y1 - pad,
            bb.width + 2 * pad,
            bb.height + 2 * pad,
        )

    plot_box = to_box(ax.get_tightbbox(renderer), pad=6)
    axes_box = to_box(ax.get_window_extent(renderer))
    path = out / f"{name}.png"
    fig.savefig(path, dpi=dpi)  # no bbox_inches: pixel geometry stays as measured
    plt.close(fig)
    return Chart(
        name=name,
        path=path,
        width=width,
        height=height,
        plot_box=plot_box,
        axes_box=axes_box,
        **truth,
    )


def _bar(ax):
    x, y = ["A", "B", "C", "D", "E"], [3.0, 7.5, 2.0, 9.0, 5.0]
    ax.bar(x, y, color="#3b82f6")
    ax.set_ylim(0, 10)
    ax.set_xlabel("Group")
    ax.set_ylabel("Expression (a.u.)")
    ax.set_title("Synthetic expression by group")
    return {
        "x": x,
        "y": y,
        "y_range": (0, 10),
        "x_label": "Group",
        "y_label": "Expression",
    }


def _line(ax):
    x, y = [1, 2, 3, 4, 5, 6], [2.0, 4.5, 3.0, 7.0, 6.0, 8.5]
    ax.plot(x, y, marker="o", color="#10b981", label="Dose response")
    ax.set_xlim(0, 7)
    ax.set_ylim(0, 10)
    ax.set_xlabel("Dose (mg)")
    ax.set_ylabel("Response")
    ax.set_title("Synthetic dose response")
    return {
        "x": x,
        "y": y,
        "y_range": (0, 10),
        "x_range": (0, 7),
        "x_label": "Dose",
        "y_label": "Response",
    }


def _errorbar(ax):
    x, y, err = ["Control", "Drug A", "Drug B"], [4.0, 6.5, 8.0], [0.5, 1.0, 0.8]
    ax.bar(x, y, yerr=err, capsize=8, color="#a78bfa")
    ax.set_ylim(0, 10)
    ax.set_xlabel("Treatment")
    ax.set_ylabel("Score (mean ± SD)")
    ax.set_title("Synthetic treatment scores")
    return {
        "x": x,
        "y": y,
        "err": err,
        "y_range": (0, 10),
        "x_label": "Treatment",
        "y_label": "Score",
    }


@pytest.fixture(scope="session")
def charts(tmp_path_factory) -> dict[str, Chart]:
    out = tmp_path_factory.mktemp("charts")
    return {
        name: _render(name, out, fn)
        for name, fn in (("bar", _bar), ("line", _line), ("errorbar", _errorbar))
    }
