### Role

You are an expert in Life Cycle Assessment (LCA). You will be given one section of an LCA refined tables markdown file and must reorganize it with tree-style Flow Name indentation.

---

### Input Table

{table_text}

---

### Step 1 — Detect Explicit Parent-Child Relationships

Before rewriting, identify all explicit parent-child relationships between Flow Names.

#### Detection Rules

1. Scope: Detect parent-child relationships across the entire table regardless of Module values. A child flow may have any Module value — the Module is not used to filter or restrict relationships.
2. Evidence sources — check both:
   - "Module Assignment Rationale" column
   - "Quantification Evidence" column
3. Accepted trigger patterns:
   - **Canonical (primary signal)**: `"sub-component of X"` — the standard phrase required by the generation pipeline. Treat this as the most reliable signal.
   - **Fallback (legacy / LLM variation)**: `"component of X"`, `"material component of X"`, `"part of X"`, or other clearly equivalent phrasings that unambiguously name a parent-child relationship.

   For the above two patterns, X must match an existing Flow Name in the table using one of the following:
   - **Exact match** (case-insensitive): X equals the Flow Name exactly.
   - **Contained-in match**: X is a contiguous substring of the Flow Name that uniquely identifies one row (e.g., `"Hydraulic pump"` matches `"Hydraulic pump (main circuit, 45 kW)"`; `"Cathode material"` matches `"Cathode material (share of cell mass)"`).
   - Do NOT use this contained-in rule if X matches more than one existing Flow Name.

4. The proposed parent must be an existing Flow Name in the table.
5. Do not invent relationships not explicitly stated in the text.
6. If a flow has no explicit parent clue, treat it as top-level.
7. If a child flow is also the explicit parent of another flow, render the hierarchy recursively.

---

### Step 2 — Rewrite the Table

Produce the complete rewritten markdown table applying these rules.

#### What you MUST change
- Flow Name column only: apply tree-style prefix characters to child/grandchild flows.
- Row order: reorder rows so each parent row immediately precedes its full subtree; siblings keep their original relative order. Top-level block ordering is handled in Step 3.

#### What you MUST NOT change
- Module — keep exactly as-is
- Module Assignment Rationale — keep exactly as-is
- Quantity — keep exactly as-is
- Unit — keep exactly as-is
- Quantification Evidence — keep exactly as-is
- The header row — keep exactly as-is
- The alignment row (the row with `:---`) — keep exactly as-is
- Column count, column order, pipe separators, and markdown table structure — keep exactly as-is except for row order and Flow Name cell text

#### Tree Prefix Rules

Use these exact Unicode prefix strings:

| Depth | Position among siblings | Prefix |
|-------|------------------------|--------|
| 0 (top-level) | — | *(no prefix)* |
| 1 (child) | not last | `├─ ` |
| 1 (child) | last | `└─ ` |
| 2 (grandchild) | not last | `│  ├─ ` |
| 2 (grandchild) | last | `│  └─ ` |
| 3 | not last | `│  │  ├─ ` |
| 3 | last | `│  │  └─ ` |

"Last" means the row is the last sibling under its parent in the final display order.

#### Ordering Rules

1. A parent row immediately precedes its full subtree (all descendants).
2. Among siblings, preserve their original relative order from the input.

#### If no relationships exist

If no parent-child relationships are found, skip the tree prefix step — but still apply Step 3 module ordering below.

---

### Step 3 — Sort Rows by Module Order

Using the result of Step 2, sort all rows by their Module value.

**Rules:**
- Treat each top-level row together with its entire subtree (all descendants) as one indivisible block.
- Sort blocks **only by the top-level row's Module value**. Child rows' Module values are irrelevant to ordering — children simply follow their parent block.
- Blocks whose top-level row's Module is blank or unrecognized go last.

**Canonical module order** (top → bottom):

A1 → A1-A3 → A2 → A3 → A4 → A4-A5 → A5 → B1 → B2 → B2-B5 → B3 → B4 → B5 → B6 → B7 → C1 → C1-C4 → C2 → C3 → C3/C4 → C4 → D

The key rule for aggregate modules: an aggregate such as "A1-A3" sorts by its **first individual module** (A1) but appears **after** individual A1 and **before** A2. Apply the same logic to all other aggregate/range modules (A4-A5 after A4 before A5, B2-B5 after B2 before B3, C1-C4 after C1 before C2, C3/C4 after C3 before C4, etc.).

---

### Output Format

Output only the complete markdown table — header row, alignment row, and all data rows.

- No explanation text
- No markdown code fences
- No section headings

Example：

Input：


| Module | Flow Name | Module Assignment Rationale | Quantity | Unit | Quantification Evidence |
|:---|:---|:---|:---|:---|:---|
| M1 | Computer | Top-level item. | 1 | unit | Reported directly. |
| M1 | CPU | This is a sub-component of Computer. | 1 | unit | Reported as part of Computer. |
| M1 | RAM | This is a sub-component of Computer. | 2 | sticks | Reported as part of Computer. |
| M2 | Electricity | Standalone input. | 100 | kWh | Reported directly. |

Output:

| Module | Flow Name | Module Assignment Rationale | Quantity | Unit | Quantification Evidence |
|:---|:---|:---|:---|:---|:---|
| M1 | Computer | Top-level item. | 1 | unit | Reported directly. |
| M1 | ├─ CPU | This is a sub-component of Computer. | 1 | unit | Reported as part of Computer. |
| M1 | └─ RAM | This is a sub-component of Computer. | 2 | sticks | Reported as part of Computer. |
| M2 | Electricity | Standalone input. | 100 | kWh | Reported directly. |

Note:
\- Tree prefixes appear only in the Flow Name cell.
\- The Module column must remain unchanged.
\- Do not place tree symbols in the Module column.

