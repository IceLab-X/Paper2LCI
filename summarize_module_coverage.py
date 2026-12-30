"""Recompute life cycle module coverage (Figure 8 of the paper) from the released tables.

Requires openpyxl. Run from the repository root:
    python summarize_module_coverage.py
"""
import re
from pathlib import Path

import openpyxl

ROOT = Path(__file__).parent
STAGES = {
    "Product (A1-A3)": {"A1", "A2", "A3"},
    "Distribution & Setup (A4-A5)": {"A4", "A5"},
    "Use & Operation (B1-B7)": {f"B{i}" for i in range(1, 8)},
    "End-of-Life (C1-C4)": {f"C{i}" for i in range(1, 5)},
    "Beyond the System Boundary (D)": {"D"},
}


def parse_modules(label):
    """Expand a module label such as 'A1-A3' or 'C3/C4' into single modules."""
    label = re.sub(r"[–—]", "-", label).replace(" ", "").upper()
    modules = set()
    for part in re.split(r"[/,+;&]", label):
        match = re.fullmatch(r"([ABC])(\d)-([ABC])?(\d)", part)
        if match:
            modules |= {match[1] + str(i) for i in range(int(match[2]), int(match[4]) + 1)}
        elif re.fullmatch(r"[ABC]\d|D", part):
            modules.add(part)
    return modules


def read_flows(path):
    """Yield (modules, has_quantity) for each row; a blank module repeats the one above."""
    header, module = None, ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            header = None
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
        if header is None:
            header = [c.lower() for c in cells]
            continue
        if set("".join(cells)) <= set("-: "):
            continue
        row = dict(zip(header, cells))
        module = row.get("module", "") or module
        yield parse_modules(module), bool(re.search(r"\d", row.get("quantity", "")))


sheet = openpyxl.load_workbook(ROOT / "Paper2LCI_benchmark_corpus.xlsx").active
papers = [r[0] for r in sheet.iter_rows(min_row=2, values_only=True) if str(r[3]).strip() == "cradle-to-grave"]
flows = {p: list(read_flows(ROOT / "result_package" / p / "refined_tables.md")) for p in papers}

print(f"Cradle-to-grave papers: {len(papers)}")
for title, need_quantity in (("At least one flow", False), ("At least one flow with a quantity", True)):
    covered = {
        p: {s for s, mods in STAGES.items() if any(m & mods and (q or not need_quantity) for m, q in flows[p])}
        for p in papers
    }
    print(f"\n{title}")
    for stage in STAGES:
        print(f"  {stage:<32}{100 * sum(stage in c for c in covered.values()) / len(papers):5.1f}%")
    print(f"  {'All five stage groups':<32}{100 * sum(len(c) == 5 for c in covered.values()) / len(papers):5.1f}%")
