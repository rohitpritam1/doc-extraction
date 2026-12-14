"""python -m docext.report [results/<run dir>]  -> docs/*.png and results/<run>/report.md (numbers only from the run files)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from .score import FIELDS, rate, straight_through  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
SYSTEMS = ["baseline", "haiku", "sonnet"]
LABEL = {"baseline": "Rules baseline", "haiku": "Claude Haiku", "sonnet": "Claude Sonnet"}
COLOR = {"baseline": "#8a8a8a", "haiku": "#2a9d8f", "sonnet": "#3b5bdb"}


def load(run: Path) -> dict[str, list[dict]]:
    return {s: [json.loads(l) for l in open(run / f"{s}.jsonl", encoding="utf-8")] for s in SYSTEMS if (run / f"{s}.jsonl").exists()}


def ok(r: dict) -> bool:
    return all(r["correct"].values())


def curve_points(rows: list[dict]) -> dict:
    n = len(rows)
    pt = lambda sel: (len(sel) / n, (sum(ok(r) for r in sel) / len(sel)) if sel else float("nan"), len(sel))  # noqa: E731
    has_conf = any(r["confidence"] is not None for r in rows)
    pts = {"No review": pt(rows), "Lenient rule": pt([r for r in rows if r["auto_lenient"]]), "Strict rule": pt([r for r in rows if r["auto"]]),
           "Confidence >= 90": pt([r for r in rows if (r["confidence"] or 0) >= 90]),
           "Strict + confidence >= 90": pt([r for r in rows if r["auto"] and (r["confidence"] or 0) >= 90])}
    if not has_conf:
        pts = {k: v for k, v in pts.items() if "onfidence" not in k}
    conf = sorted([r for r in rows if r["confidence"] is not None], key=lambda r: -r["confidence"])
    sweep = []
    for k in range(10, len(conf) + 1, 1):
        sel = conf[:k]
        sweep.append((k / n, sum(ok(r) for r in sel) / k))
    return {"points": pts, "sweep": sweep}


def main() -> None:
    run = Path(sys.argv[1]) if len(sys.argv) > 1 else sorted(p for p in (ROOT / "results").glob("*_test*") if (p / "summary.json").exists())[-1]
    data = load(run)
    summ = json.loads((run / "summary.json").read_text())["systems"]
    (ROOT / "docs").mkdir(exist_ok=True)
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False})

    # 1 per-field accuracy
    fig, ax = plt.subplots(figsize=(9, 4.2))
    names = FIELDS + ["all_correct"]
    w = 0.26
    for i, s in enumerate(SYSTEMS):
        if s not in summ:
            continue
        vals = [summ[s]["fields"][f] if f in FIELDS else summ[s]["all_correct"] for f in names]
        y = [v["rate"] for v in vals]
        err = [[v["rate"] - v["lo"] for v in vals], [v["hi"] - v["rate"] for v in vals]]
        ax.bar([x + (i - 1) * w for x in range(len(names))], y, w, yerr=err, capsize=2, color=COLOR[s], label=LABEL[s])
    ax.set_xticks(range(len(names)))
    ax.set_xticklabels(["total", "subtotal", "tax", "cash paid", "change", "line items", "ALL fields"])
    ax.set_ylim(0, 1.05)
    ax.set_ylabel("Exact-match accuracy (95% Wilson CI)")
    ax.set_title("Per-field accuracy, 100 test receipts")
    ax.legend(loc="lower left", frameon=False)
    fig.tight_layout(); fig.savefig(ROOT / "docs" / "field_accuracy.png", dpi=150); plt.close(fig)

    # 2 cost vs accuracy
    fig, ax = plt.subplots(figsize=(6.5, 4.2))
    for s in SYSTEMS:
        if s not in summ:
            continue
        a = summ[s]["all_correct"]
        x = max(summ[s]["cost_per_1000_usd"], 0.01)
        ax.errorbar(x, a["rate"], yerr=[[a["rate"] - a["lo"]], [a["hi"] - a["rate"]]], fmt="o", color=COLOR[s], capsize=3, ms=8)
        ax.annotate(f'{LABEL[s]}\n${summ[s]["cost_per_1000_usd"]:.2f} / 1,000 docs', (x, a["rate"]), textcoords="offset points", xytext=(8, -26), fontsize=9)
    ax.set_xscale("log"); ax.set_ylim(0, 1.0)
    ax.set_xlabel("API-equivalent cost per 1,000 documents (USD, log scale; rules = 0)")
    ax.set_ylabel("All six fields correct")
    ax.set_title("Cost against accuracy")
    fig.tight_layout(); fig.savefig(ROOT / "docs" / "cost_vs_accuracy.png", dpi=150); plt.close(fig)

    # 3 straight-through trade-off
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    marks = {"No review": "s", "Lenient rule": "^", "Strict rule": "o", "Confidence >= 90": "D", "Strict + confidence >= 90": "P"}
    for s in SYSTEMS:
        if s not in data:
            continue
        c = curve_points(data[s])
        if c["sweep"]:
            ax.plot(*zip(*c["sweep"]), color=COLOR[s], alpha=0.35, lw=1.5)
        for name, (x, y, _) in c["points"].items():
            ax.scatter([x], [y], marker=marks[name], color=COLOR[s], s=60, zorder=3, label=None)
    ax.set_xlabel("Straight-through rate (share of documents auto-approved)")
    ax.set_ylabel("Accuracy of the auto-approved documents")
    ax.set_xlim(0, 1.03); ax.set_ylim(0.3, 1.03)
    ax.set_title("Straight-through rate against accuracy of the approved documents\n(lines: approving in order of the model's own confidence)")
    from matplotlib.lines import Line2D
    l1 = ax.legend(handles=[Line2D([], [], marker="o", ls="", color=COLOR[s], label=LABEL[s]) for s in SYSTEMS], frameon=False, fontsize=8, loc="lower left")
    ax.add_artist(l1)
    ax.legend(handles=[Line2D([], [], marker=m, ls="", color="#444", label=n) for n, m in marks.items()], frameon=False, fontsize=8, loc="lower center")
    fig.tight_layout(); fig.savefig(ROOT / "docs" / "straight_through.png", dpi=150); plt.close(fig)

    # markdown
    pc = lambda r: f'{100*r["rate"]:.0f}% ({100*r["lo"]:.0f}-{100*r["hi"]:.0f})'  # noqa: E731
    L = [f"Run: `{run.name}`  backend: {json.loads((run / 'summary.json').read_text())['backend']}", "",
         "| System | " + " | ".join(FIELDS) + " | all fields | invalid JSON | $ / 1,000 docs | s / doc |", "|---|" + "---|" * (len(FIELDS) + 4)]
    for s in SYSTEMS:
        if s in summ:
            m = summ[s]
            L.append(f"| {LABEL[s]} | " + " | ".join(pc(m["fields"][f]) for f in FIELDS) + f" | {pc(m['all_correct'])} | {pc(m['invalid_json'])} | {m['cost_per_1000_usd']:.2f} | {m['mean_latency_s']:.1f} |")
    L += ["", "| System | Rule | Auto-approved | Accuracy of auto-approved | Wrong docs caught | Wrong docs missed |", "|---|---|---|---|---|---|"]
    for s in SYSTEMS:
        if s in data:
            rows = [{**r, "conf90": (r["confidence"] or 0) >= 90, "both90": r["auto"] and (r["confidence"] or 0) >= 90} for r in data[s]]
            for nm, key in (("strict", "auto"), ("lenient", "auto_lenient"), ("confidence >= 90", "conf90"), ("strict + confidence >= 90", "both90")):
                if s == "baseline" and ("conf" in key or key == "both90"):
                    continue
                t = straight_through(rows, key)
                L.append(f"| {LABEL[s]} | {nm} | {pc(t['stp'])} | {pc(t['auto_accuracy'])} | {t['errors_caught']} | {t['errors_missed']} |")
    (run / "report.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
