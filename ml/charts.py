import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_pdf import PdfPages


def charts(report, dest):
    rows = list(report["results"].values())
    labels = [s.title() for s in report["results"]]
    ink = "#142855"
    blue = "#2453d4"
    teal = "#087b72"
    grey = "#64748b"

    def page(title, sub):
        fig = plt.figure(figsize=(13.33, 7.5), facecolor="white")
        fig.text(
            0.06,
            0.936,
            "AIHIRE    /    CLASSIC 1.4                                           DAiSEE    /    LOCAL RESEARCH",
            color=blue,
            weight="bold",
            fontsize=11,
        )
        fig.text(0.06, 0.853, title, color=ink, weight="bold", fontsize=24)
        fig.text(0.06, 0.797, sub, color=grey, fontsize=13)
        return fig

    def save(fig, name, foot):
        fig.text(0.06, 0.044, foot, color=grey, fontsize=11)
        pdf.savefig(fig)
        fig.savefig(dest / (name + ".png"), dpi=165)
        plt.close(fig)

    def bars(ax, series, title):
        ax.set_title(title, loc="left", fontsize=16, color=ink, weight="bold", pad=15)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#e2e8f0")
        pos = np.arange(4)
        width = 0.82 / len(series)
        for j, (name, values, color) in enumerate(series):
            b = ax.bar(
                pos + (j - (len(series) - 1) / 2) * width,
                np.array(values) * 100,
                width * 0.94,
                color=color,
                label=name,
            )
            ax.bar_label(b, fmt="%.1f", padding=3, fontsize=9, color=ink)
        ax.set_xticks(pos, labels)
        ax.set_ylim(0, 110)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, colors=grey)
        ax.legend(loc="upper center", frameon=False, ncol=len(series), fontsize=10)

    with PdfPages(dest / "report.pdf") as pdf:
        test = report["splits"]["test"]
        fig = page(
            "Held-out results by behaviour",
            f"{test['usable']:,} test clips from {test['participants']} participants. All values are percentages. Higher is better.",
        )
        for j, (key, title) in enumerate(
            [("macro_f1", "Macro F1"), ("accuracy", "Accuracy")]
        ):
            bars(
                fig.add_axes([0.065 + 0.485 * j, 0.22, 0.415, 0.48]),
                [
                    (name, [r[k][key] for r in rows], col)
                    for name, k, col in [
                        ("Majority", "majority", grey),
                        ("Classic 1.3", "classic13", blue),
                        ("Classic 1.4", "test", teal),
                    ]
                ],
                title,
            )
        fig.text(
            0.06,
            0.11,
            "    |    ".join(
                f"{k}   {r['selected']['algorithm']}" for k, r in zip(labels, rows)
            ),
            color=ink,
            fontsize=12,
        )
        save(
            fig,
            "comparison",
            "Same test split as Classic 1.3. These clip labels cannot establish feelings or predict job performance.",
        )
        fig = page(
            "Model selection on validation clips",
            "Each bar shows the best validation macro F1 (%) for that algorithm across the weighting and parameter choices.",
        )
        bars(
            fig.add_axes([0.065, 0.17, 0.88, 0.53]),
            [
                (
                    name,
                    [
                        max(
                            a["validation"]["macro_f1"]
                            for a in r["candidates"]
                            if a["algorithm"] == algo
                        )
                        for r in rows
                    ],
                    color,
                )
                for name, algo, color in [
                    ("Logistic regression", "Logistic", grey),
                    ("Random forest", "Forest", blue),
                    ("XGBoost", "XGBoost", teal),
                    ("LightGBM", "LightGBM", "#8652c5"),
                ]
            ],
            "Validation macro F1",
        )
        save(
            fig,
            "selection",
            "The highest validation macro F1 selects each model. Test performance can be lower.",
        )
        fig = page(
            "Prediction errors by label",
            "Rows show annotated levels. Columns show predicted levels. Counts are shaded by the percentage within each row.",
        )
        for j, (label, r) in enumerate(zip(labels, rows)):
            ax = fig.add_axes(
                [0.105 + (j % 2) * 0.48, 0.475 - (j // 2) * 0.36, 0.345, 0.245]
            )
            a = np.asarray(r["test"]["confusion"])
            pct = a / np.maximum(a.sum(axis=1, keepdims=True), 1)
            ax.imshow(pct, cmap="Blues", vmin=0, vmax=1, aspect="auto")
            for (i, k), num in np.ndenumerate(a):
                ax.text(
                    k,
                    i,
                    str(num),
                    ha="center",
                    va="center",
                    color="white" if pct[i, k] > 0.56 else ink,
                )
            levels = ["Very low", "Low", "High", "Very high"]
            ax.set_xticks(range(4), levels)
            ax.set_yticks(range(4), levels)
            ax.set_title(label, loc="left", weight="bold", color=ink)
            ax.tick_params(length=0)
            ax.spines[:].set_visible(False)
        save(
            fig,
            "confusion",
            "Diagonal cells count correct predictions. Rare labels may have very few test examples.",
        )
        fig = page(
            "Precision and recall on test clips",
            "Each level has equal weight in the macro averages. The JSON report includes precision, recall and support for every level.",
        )
        bars(
            fig.add_axes([0.065, 0.17, 0.88, 0.53]),
            [
                (name, [r["test"][k] for r in rows], col)
                for name, k, col in [
                    ("Macro precision", "macro_precision", grey),
                    ("Macro recall", "macro_recall", blue),
                    ("Macro F1", "macro_f1", teal),
                ]
            ],
            "Scores (%)",
        )
        save(
            fig,
            "metrics",
            "DAiSEE   /   Gupta et al. (2018) and Kamath et al. (2016). Research use only.",
        )
