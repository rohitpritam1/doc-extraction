"""Download CORD v2 (test + validation splits only) from Hugging Face and keep text + ground truth.

The images are dropped. The text we feed the extractors is rebuilt from the dataset's own word-level
annotations (`valid_line`): words grouped by line (row_id), lines ordered top to bottom, words left to right.
Category labels are NOT included in the text.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO = "naver-clova-ix/cord-v2"
# SHA-256 of the files as downloaded on 2026-12-13. A mismatch means the dataset changed upstream.
SHA256 = {
    "test": "51c65f1788faff392abe2a0b55b023eb23e9be551c509138eaa3a832514224e7",
    "validation": "0d0f6dac11fdcc549de2746aa9f53136a3bc22a2a1aff2b0b847f7622ad60c15",
}
FILES = {
    "test": "data/test-00000-of-00001-9c204eb3f4e11791.parquet",
    "validation": "data/validation-00000-of-00001-cc3c5779fe22e8ca.parquet",
}
ROOT = Path(__file__).resolve().parent.parent


def build_text(valid_line: list[dict]) -> str:
    rows: dict[int, list[dict]] = {}
    for grp in valid_line:
        for w in grp["words"]:
            rows.setdefault(w["row_id"], []).append(w)
    lines = []
    for rid, ws in rows.items():
        ys = [(w["quad"]["y1"] + w["quad"]["y3"]) / 2 for w in ws]
        ws = sorted(ws, key=lambda w: w["quad"]["x1"])
        lines.append((sum(ys) / len(ys), " ".join(w["text"] for w in ws)))
    lines.sort(key=lambda t: t[0])
    return "\n".join(t for _, t in lines)


def main() -> None:
    try:
        import truststore
        truststore.inject_into_ssl()
    except ImportError:
        pass
    import pyarrow.parquet as pq
    from huggingface_hub import hf_hub_download

    out_dir = ROOT / "data"
    out_dir.mkdir(exist_ok=True)
    for split, fn in FILES.items():
        path = hf_hub_download(REPO, fn, repo_type="dataset", local_dir=str(ROOT / "data" / "raw"))
        digest = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        if digest != SHA256[split]:
            raise SystemExit(f"{split}: SHA-256 {digest} does not match the expected {SHA256[split]}")
        col = pq.read_table(path, columns=["ground_truth"]).column(0)
        rows = []
        for i, cell in enumerate(col):
            g = json.loads(cell.as_py())
            rows.append({"id": f"{split}-{i:03d}", "text": build_text(g["valid_line"]), "gt_parse": g["gt_parse"]})
        with open(out_dir / f"cord_{split}.jsonl", "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(split, len(rows), "documents")


if __name__ == "__main__":
    main()
