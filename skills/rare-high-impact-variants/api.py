"""API entry point for skill registry and orchestrator integration."""

from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

_mod_path = Path(__file__).parent / "rare_high_impact_variants.py"
_spec = spec_from_file_location("rare_high_impact_variants", _mod_path)
_mod = module_from_spec(_spec)
_spec.loader.exec_module(_mod)


def run(input_path: str, output_dir: str = "/tmp/rare-high-impact-variants",
        max_af: float = _mod.DEFAULT_MAX_AF, sample: str | None = None) -> dict:
    """Count, write the report and the reproducibility bundle, and return the result dict."""
    result = _mod.run_analysis(_mod.validate_input(Path(input_path), sample), max_af)
    if result["status"] == "no_consequence_annotation":
        raise ValueError("no carried variant has a consequence annotation; annotate the VCF first")
    _mod.write_report(result, Path(output_dir))
    _mod.write_reproducibility(Path(output_dir), Path(input_path), max_af, sample)
    return result
