"""Plot exported observations only. Requires matplotlib; no hardware access."""
import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=Path(__file__).resolve().parents[2] /
                        "docs/evidence/nittany-ai-2026-12-11")
    args = parser.parse_args()
    data = args.data
    with (data / "two-contexts.csv").open() as f:
        trace = list(csv.DictReader(f))
    with (data / "sensitivity.csv").open() as f:
        sweep = list(csv.DictReader(f))
    plt.rcParams.update({"font.size": 9, "axes.spines.top": False,
                         "axes.spines.right": False, "pdf.fonttype": 42,
                         "savefig.dpi": 300})

    def save(fig, name):
        fig.savefig(data / (name + ".png"), bbox_inches="tight")
        fig.savefig(data / (name + ".pdf"), bbox_inches="tight")
        plt.close(fig)

    t = [float(r["simulated_seconds"]) for r in trace]
    fig, axes = plt.subplots(2, 1, sharex=True, figsize=(7.2, 4.8), layout="constrained",
                             gridspec_kw={"height_ratios": [3, 1]})
    axes[0].plot(t, [int(r["reference_percent"]) for r in trace], "--", color="0.6",
                 linewidth=1, label="Scene reference (asserted only in settled tails)")
    axes[0].plot(t, [int(r["applied_percent"]) for r in trace], color="#225b89",
                 linewidth=1.1, label="Actual applied DSP target")
    for r in trace:
        if r["phase"].startswith("teach_"):
            axes[0].axvline(float(r["simulated_seconds"]), color="#ad5838", linestyle=":")
    axes[0].set(ylabel="Noise-reduction target (%)", ylim=(0, 100),
                title="Supplementary synthetic host run: one correction per context")
    axes[0].legend(loc="lower right", fontsize=8)
    axes[1].step(t, [int(r["corrections"]) for r in trace], where="post", label="Corrections")
    axes[1].step(t, [int(r["examples"]) for r in trace], where="post", linestyle="--",
                 color="#ad5838", label="Stored contexts")
    axes[1].set(xlabel="Simulated audio time (s)", ylabel="Count", yticks=[0, 1, 2], ylim=(-.1, 2.4))
    axes[1].legend(loc="lower right", fontsize=8)
    for ax in axes:
        ax.grid(alpha=.2)
    save(fig, "two-context-recall")

    fig, ax = plt.subplots(figsize=(7.2, 3.6), layout="constrained")
    labels = {"baseline": "No corrections", "one_correction": "A corrected to 80",
              "two_corrections": "A = 80, B = 30", "conflicting_same_A": "Identical A corrected again to 30"}
    for stage, style, color in zip(labels, [":", "--", "-", "-."] , ["0.45", "#3d7b5d", "#225b89", "#ad5838"]):
        rows = [r for r in sweep if r["stage"] == stage]
        ax.plot([float(r["primary_feature"]) for r in rows],
                [float(r["predicted_percent"]) for r in rows], linestyle=style,
                color=color, label=labels[stage], linewidth=1.4)
    ax.set(xlabel="Primary normalized feature (reference = min(primary + 0.05, 1))",
           ylabel="Floating-point prediction (%)", ylim=(20, 90), xlim=(0, 1),
           title="Supplementary estimator sweep: locality, fallback and conflict")
    ax.legend(fontsize=8); ax.grid(alpha=.2)
    save(fig, "locality-and-conflict")

    visits = []
    means = []
    maxima = []
    for visit in range(1, 11):
        for scene in ("A", "B"):
            rows = [r for r in trace if r["phase"] == f"recall_{scene}_tail" and int(r["visit"]) == visit]
            errors = [abs(int(r["applied_percent"]) - int(r["reference_percent"])) for r in rows]
            visits.append(f"{scene}{visit}"); means.append(sum(errors) / len(errors)); maxima.append(max(errors))
    fig, ax = plt.subplots(figsize=(7.2, 2.8), layout="constrained")
    ax.plot(range(20), maxima, "o", markersize=4, label="Maximum sampled error")
    ax.plot(range(20), means, "+", color="#ad5838", label="Mean sampled error")
    ax.set(xticks=range(20), xticklabels=visits, ylim=(-.5, 1.5),
           xlabel="Settled recall visit (8 exported observations each)",
           ylabel="Absolute error (percentage points)",
           title="Supplementary host recall error: 160 exported tail observations")
    ax.legend(fontsize=8); ax.grid(alpha=.2)
    save(fig, "recall-error")


if __name__ == "__main__":
    main()
