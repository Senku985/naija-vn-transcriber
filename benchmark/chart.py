"""Draw results/wer_by_model.png from results/wer_summary.csv.

Usage:
    python benchmark/chart.py
"""
import matplotlib

matplotlib.use("Agg")  # draw straight to a file, no window
import matplotlib.pyplot as plt
import pandas as pd

from datasets_io import RESULTS

# One hue, light to dark, because the models are ordered by size
COLORS = {"tiny": "#84b9f3", "base": "#257de0", "small": "#0e3d7e"}
INK, MUTED = "#191919", "#666666"
BAR = 0.24


def main():
    df = pd.read_csv(RESULTS / "wer_summary.csv")
    # Auto-detect runs are a side experiment, so the chart leaves them out
    df = df[(df["language"] != "auto") & df["model"].isin(COLORS)]
    groups = list(df.groupby(["dataset", "category", "setting", "language"], sort=False))

    fig, ax = plt.subplots(figsize=(8, 1.5 + 1.1 * len(groups)), layout="constrained")
    labels = []
    for y, ((dataset, category, setting, _), rows) in enumerate(groups):
        labels.append(f"{category.capitalize()}, {setting.replace('_', ' ')}\n{dataset}, {rows['clips'].max()} clips")
        for offset, (model, color) in enumerate(COLORS.items(), -1):
            for wer in rows.loc[rows["model"] == model, "wer"]:
                pos = y + offset * (BAR + 0.03)
                ax.barh(pos, wer, height=BAR, color=color, label=model if y == 0 else None)
                ax.annotate(f"{wer:.1%}", (wer, pos), xytext=(5, 0), textcoords="offset points",
                            va="center", color=INK, fontsize=10)

    ax.set_yticks(range(len(labels)), labels, color=INK)
    ax.set_ylim(len(labels) - 0.5, -0.5)  # first group on top
    ax.set_xlim(0, df["wer"].max() * 1.12)
    ax.set_xticks([])  # every bar has its value, so an axis would only repeat it
    ax.tick_params(length=0)
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    ax.spines["left"].set_color("#cccccc")
    ax.set_title("Word error rate by Whisper model (lower is better)", loc="left", color=INK, fontsize=13)
    fig.legend(*ax.get_legend_handles_labels(), loc="outside lower left", ncols=3, frameon=False, labelcolor=MUTED)

    path = RESULTS / "wer_by_model.png"
    fig.savefig(path, dpi=160, facecolor="white")
    print(f"Saved to {path}")


if __name__ == "__main__":
    main()
