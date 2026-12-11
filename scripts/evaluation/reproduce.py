"""Export genuine supplementary host observations; never connects to hardware.

Run with Python 3 on Linux/WSL and a C11 compiler. No Python packages required.
The existing Makefile tests remain the original regression authority.
"""
import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import shlex
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[2]
SOURCES = [
    "scripts/evaluation/capture_two_contexts.c",
    "adaptive-ml/src/preference.c",
    "adaptive-ml/embedded/ml_features.c",
    "adaptive-ml/embedded/ml_runtime.c",
    "audio_passthrough/Core/Src/adaptive_audio.c",
    "audio_passthrough/Core/Src/audio_controls.c",
    "audio_passthrough/Core/Src/noise_filter.c",
    "audio_passthrough/Drivers/CMSIS/DSP/Source/FilteringFunctions/arm_lms_norm_f32.c",
    "audio_passthrough/Drivers/CMSIS/DSP/Source/FilteringFunctions/arm_lms_norm_init_f32.c",
]
FLAGS = ["-std=c11", "-O2", "-Wall", "-Wextra", "-Wpedantic", "-Werror",
         "-D__GNUC_PYTHON__", "-DARM_MATH_AUTOVECTORIZE", "-DAUDIO_NLMS",
         "-DAUDIO_ADAPTIVE_ML", "-DAUDIO_APP_CONTROL", "-DCONTROL_HOST_TEST"]
INCLUDES = ["adaptive-ml/include", "adaptive-ml/embedded", "audio_passthrough/Core/Inc",
            "audio_passthrough/Drivers/CMSIS/DSP/Include"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path,
                        default=ROOT / "docs/evidence/nittany-ai-2026-12-11")
    args = parser.parse_args()
    compiler = shlex.split(os.environ.get("CC", "cc"))
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="wavelength-evidence-") as build:
        executable = Path(build) / "capture"
        command = compiler + FLAGS + ["-I" + p for p in INCLUDES] + SOURCES + ["-lm", "-o", str(executable)]
        subprocess.run(command, cwd=ROOT, check=True)
        trace = subprocess.check_output([str(executable)], text=True)
        sweep = subprocess.check_output([str(executable), "sensitivity"], text=True)
    (out / "two-contexts.csv").write_text(trace, encoding="utf-8")
    (out / "sensitivity.csv").write_text(sweep, encoding="utf-8")
    rows = list(csv.DictReader(io.StringIO(trace)))
    tails = [r for r in rows if r["phase"].endswith("_tail")]
    assert len(rows) == 722 and len(tails) == 160
    assert all(r["corrections"] == "2" and r["examples"] == "2" and
               r["enabled"] == "1" and r["command_sequence"] == "4" for r in tails)
    errors = [abs(int(r["applied_percent"]) - int(r["reference_percent"])) for r in tails]
    metadata = {
        "kind": "Supplementary synthetic host experiment, December 2026; no physical measurements",
        "production_source_commit": "700d6256d2e767c381941da10049dd96205f67f0",
        "instrumentation_checkout": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "platform": platform.platform(), "python": platform.python_version(),
        "compiler": subprocess.check_output(compiler + ["--version"], text=True).splitlines()[0],
        "flags": FLAGS, "random_seed": 12345, "amplitudes": [0.15, 0.0015],
        "simulated_blocks": 18000, "simulated_seconds": 72,
        "trace_rows": len(rows), "sampled_tail_rows": len(tails),
        "tail_block_assertions": 4000, "tail_mae_percentage_points": sum(errors) / len(errors),
        "tail_max_error_percentage_points": max(errors),
        "foreground_predictions_at_end": int(rows[-1]["predictions"]),
        "final_corrections": int(rows[-1]["corrections"]),
        "final_examples": int(rows[-1]["examples"]),
        "source_sha256": {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
                          for p in SOURCES + ["adaptive-ml/tests/test_two_environments.c",
                                             "adaptive-ml/include/preference.h",
                                             "adaptive-ml/embedded/ml_runtime.h",
                                             "scripts/evaluation/reproduce.py"]},
    }
    (out / "experiment.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k, v in metadata.items() if k != "source_sha256"}, indent=2))


if __name__ == "__main__":
    main()
