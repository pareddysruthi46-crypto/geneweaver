"""Helpers for exporting analysis results to files."""

import json
from pathlib import Path


def write_json_output(data, output_dir, filename="analysis_results.json"):
    """Write analysis data to a JSON file in the requested directory."""
    directory = Path(output_dir)
    directory.mkdir(parents=True, exist_ok=True)

    output_path = directory / filename
    output_path.write_text(
        json.dumps(data, indent=2),
        encoding="utf-8",
    )
    return output_path
