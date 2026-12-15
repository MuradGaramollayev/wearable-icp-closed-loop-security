"""Run all experiments: python -m wearable_icp.reproduce [--quick]"""

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from .config import Config
from .detector import evaluate
from .simulation import run_adaptive, run_open_loop
from .trust import AUTH_OVERHEAD, overhead_percent

ROOT = Path(__file__).resolve().parents[2]
SEED = 2026
GREY, AMBER, BLUE, RED = "#64748b", "#b45309", "#1d4ed8", "#b91c1c"


def final(trace) -> dict[str, float]:
    """Mean over the last 10 minutes, and the peak."""
    return {
        "last_10_min": float(trace.deviation[-600:].mean()),
        "peak": float(trace.deviation.max()),
    }


def main() -> None:
    """Command-line entry point."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quick", action="store_true", help="small run, writes nothing")
    quick = parser.parse_args().quick
    config = Config()
    traces = {
        "none": run_open_loop(config, sessions=False),
        "static": run_open_loop(config, sessions=True),
        "adaptive": run_adaptive(config, SEED),
        "attack_unprotected": run_adaptive(config, SEED, attack_from=1800, protected=False),
        "attack_protected": run_adaptive(config, SEED, attack_from=1800, protected=True),
    }
    repeats = 3 if quick else 50
    detector = {}
    for intensity in (0.05, 0.10, 0.20, 0.30):
        seeds = np.random.SeedSequence([SEED, round(1000 * intensity)]).spawn(repeats)
        rates = np.array([evaluate(np.random.default_rng(s), config, intensity) for s in seeds])
        detector[str(intensity)] = dict(
            zip(("detection", "false_positive"), map(float, rates.mean(axis=0)), strict=True)
        )
    results = {
        "seed": SEED,
        "detector_runs": repeats,
        "deviation": {name: final(trace) for name, trace in traces.items()},
        "overhead_bytes": AUTH_OVERHEAD,
        "overhead_percent": {str(n): overhead_percent(n) for n in (8, 16, 64, 256, 2048)},
        "detector": detector,
    }
    print(json.dumps(results, indent=2))
    if quick:
        return

    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results/results.json").write_text(json.dumps(results, indent=2) + "\n", newline="\n")
    folder = ROOT / "docs/figures"
    plt.rcParams.update(
        {
            "figure.dpi": 150,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "axes.axisbelow": True,
            "grid.alpha": 0.25,
        }
    )
    minutes = np.arange(config.duration_s) / 60

    figure, axis = plt.subplots(figsize=(7, 3.8))
    for name, colour, label in (
        ("none", GREY, "No countermeasure"),
        ("static", AMBER, "Static LBNP sessions"),
        ("adaptive", BLUE, "Adaptive closed loop"),
    ):
        axis.plot(minutes, traces[name].deviation, color=colour, lw=2, label=label)
    axis.set(xlabel="Time (min)", ylabel="Deviation from 1 g baseline (a.u.)", ylim=(0, 1.05))
    axis.legend(frameon=False, loc="upper left", bbox_to_anchor=(0.0, 1.18), ncol=3, fontsize=9)
    figure.tight_layout()
    figure.savefig(folder / "control_response.png")

    figure, axis = plt.subplots(figsize=(7, 3.8))
    for name, colour, label in (
        ("adaptive", GREY, "No attack"),
        ("attack_unprotected", RED, "Attack, no trust layer"),
        ("attack_protected", BLUE, "Attack, with trust layer"),
    ):
        axis.plot(
            minutes,
            traces[name].deviation,
            color=colour,
            lw=2,
            label=label,
            ls="--" if name == "adaptive" else "-",
        )
    axis.axvline(30, color="black", lw=1, ls=":")
    axis.text(30.5, 0.95, "attack starts", fontsize=9)
    axis.set(xlabel="Time (min)", ylabel="Deviation from 1 g baseline (a.u.)", ylim=(0, 1.05))
    axis.legend(frameon=False, loc="upper left", bbox_to_anchor=(0.0, 1.18), ncol=3, fontsize=9)
    figure.tight_layout()
    figure.savefig(folder / "attack_response.png")

    sizes = np.logspace(np.log10(8), np.log10(2048), 200)
    figure, axis = plt.subplots(figsize=(6, 3.4))
    axis.semilogx(sizes, overhead_percent(sizes), color=BLUE, lw=2)
    axis.axvspan(8, 64, color=AMBER, alpha=0.1)
    axis.text(9, 12, "sensor frames", fontsize=9, color=AMBER)
    axis.set(xlabel="Payload (bytes)", ylabel="Overhead (% of payload)", ylim=(0, None))
    figure.tight_layout()
    figure.savefig(folder / "overhead.png")


if __name__ == "__main__":
    main()
