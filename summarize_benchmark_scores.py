"""Recompute the Paper2LCI benchmark scores from the released evaluation files.

Uses only the Python standard library. Run from the repository root:
    python summarize_benchmark_scores.py
"""
import json
import statistics
from pathlib import Path

DIMENSIONS = ["groundedness", "coverage", "consistency", "accuracy", "traceability"]

files = sorted((Path(__file__).parent / "result_package").glob("paper*/evaluation_refined_*.json"))
records = [json.loads(f.read_text(encoding="utf-8")) for f in files]
totals = [4 * sum(r["scores"][d] for d in DIMENSIONS) for r in records]

print(f"Papers: {len(records)}")
for d in DIMENSIONS:
    values = [r["scores"][d] for r in records]
    print(f"{d:<13} {statistics.mean(values):.2f} +/- {statistics.stdev(values):.2f}")
print(f"{'total':<13} {statistics.mean(totals):.1f} +/- {statistics.stdev(totals):.1f}")
print(f"Papers scoring at least 90: {100 * sum(t >= 90 for t in totals) / len(totals):.1f}%")
