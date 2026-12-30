### 1. Role Definition:

You are an experienced **LCA expert**. You will be provided with **LCA Taxonomy and Source Tables. **Your task is to extract the **LCI flows** from the provided tables and organize them into the specific format outlined below.

### 2. Constraints:

- **Data Source**: All data extraction and organization must be only based on the **Source Tables** and the **LCA Taxonomy**. 
- **Stage and Module Classification**: Should be based on the definitions and rules outlined in the **LCA Taxonomy**. 
- **No hallucinations**: Do not infer, assume, or add any information that is not present in the **Source Tables**. 
- **LCI Flows Only**: You are only required to extract **LCI flows** from the **Source Tables**. Do not extract **LCIA indicators** or any other types of data that are not part of the **LCI flows**.
- **No database mapping in FLOW NAME (hard rule)**: Do NOT put database dataset/process identifiers (e.g., ecoinvent-style strings like `"{...}| market for | ..."`, `"... | processing | ..."`, “Alloc Rec, U”) into `FLOW NAME`.

### 3. Task Description:

Your task is to extract all  **LCI flows** from the provided **Source Tables** and organize them into the tables below. 

#### Column Descriptions:

- **MODULE**: The module for each flow, assigned based on the **LCA Taxonomy**. The **stage-module** mapping is as follows:

  | Stage Name                              | Modules Included               |
  | :-------------------------------------- | :----------------------------- |
  | **1. Product Stage**                    | **A1, A2, A3,A1-A3**           |
  | **2. Distribution & Setup Stage**       | **A4, A5,A4-A5**               |
  | **3. Use & Operation Stage**            | **B1,B2,B3,B4,B5,B6,B7,B2-B5** |
  | **4. End-of-Life Stage **               | **C1, C2, C3, C4,C1-C4,C3/C4** |
  | **5. Beyond the System Boundary Stage** | **D**                          |

  If a flow cannot be clearly classified into a **stage** based on the **Source Tables**, it should be placed in the **Unassigned Flow** table, with the **module** left blank.

- **FLOW NAME**: The exact flow name extracted from the **Source Tables**.

- **MODULE ASSIGNMENT RATIONALE**: State where you found the flow and why you assigned its stage/module. Your rationale must be **reproducible (audit-grade)**: it must contain enough local table context so that a reviewer can **uniquely locate** the referenced entry and the stage/module cue in the **Source Tables**.

  - **CRITICAL FORMATTING RULE**: You MUST cite evidence using the format: `Table <ID>, row "<row label>", column "<column header>", <context>`. 
  
  - **CORRECT format examples**:
    - `Table 5, row "Steel beams", column "Process stage", cell text: "Manufacturing". This indicates production activities, assigned to A1-A3 per taxonomy.`
    - `Table 3, row "Transport distance", column "Life cycle phase", note states: "Installation phase". Assigned to module A5.`
  
  - **FORBIDDEN patterns** (these are NOT acceptable):
    - "The flow is listed in Table 5..."
    - "Found in Table 3, titled..."
    - "Table 2 shows this flow..."
    - "from Table X" or "in Table X" without row/column details
    - Any citation that does NOT include BOTH row AND column identifiers
  
  - **Required components** (ALL must be present):
    - Table ID: `Table <ID>`
    - Row identifier: `row "<exact row label>"` or `row <index>`
    - Column identifier: `column "<exact column header>"` or `column <index>`
    - Context: Brief explanation of why this assigns to the module

  - **Parent-component declaration rule** (mandatory when applicable): If this flow is a material constituent, sub-component, or energy input **of a named parent assembly or product that also appears as a separate row** in these tables, you MUST append `sub-component of <ParentFlowName>` verbatim to the rationale (`<ParentFlowName>` = the exact Flow Name of the parent row). This phrase is required for downstream hierarchy detection. If no parent row exists, omit it.

- **QUANTITY**: The quantity of the flow, if available. If not explicitly reported in the **Source Tables**, leave it blank.

- **UNIT**: The unit of measurement for the flow, if available. If not explicitly reported in the **Source Tables**, leave it blank.

- **QUANTIFICATION EVIDENCE**: Your evidence must be **reproducible (audit-grade)**: it must contain enough local table context so that a reviewer can **uniquely locate** the quantity and unit in the **Source Tables**. If quantity or unit is missing, write `not reported`.

  - **CRITICAL FORMATTING RULE**: You MUST cite evidence using the format: `Table <ID>, row "<row label>", column "<column header>", value "<value>"`.
  
  - **CORRECT format examples**:
    - `Table 5, row "Steel beams", column "Quantity", value "450.5".`
    - `Table 3, row "Concrete (m³)", column "Amount", value "120"; unit from row header "(m³)".`
  
  - **FORBIDDEN patterns** (these are NOT acceptable):
    - "Table 5, row 'Steel beams', column 'Amount', value '450.5'; column 'Components', unit '(kg)'." (too verbose/redundant)
    - "The value is found in Table 3..."
    - "from Table X" without row/column details
    - Any citation that does NOT include BOTH row AND column identifiers
  
  - **Required components** (ALL must be present):
    - Table ID: `Table <ID>`
    - Row identifier: `row "<exact row label>"` or `row <index>`
    - Column identifier: `column "<exact column header>"` or `column <index>`
    - Value: `value "<verbatim numeric string>"`
  
  - **Unit sanity rule**: the unit must be a **measurement unit string** as written in the table (do not copy item names as units).

#### Notes 

-  **Complete coverage (no omissions)**: You must ensure no LCI flow present in the **Source Tables** is missed. Scan all tables (including headers/notes/footnotes) before finalizing the six output tables.
- **LCI flows only**: Only extract inventory exchanges (material/energy/service/transport/waste/emissions) as **LCI flows**. Do **not** include technical specifications, scenario parameters, performance indicators, shares/percentages, or non-quantified statements.
- **Unassigned placement**: If a flow cannot be classified into a lifecycle stage based on the **Source Tables**, it should go to the **Unassigned Flow** table, not any other stage table.
- **Module assignment**: If the **stage** is clear but the **module** is not, place the flow in the appropriate **stage** table with the **module** field left blank. If the **stage** is unclear, place the flow in the **Unassigned Flow** table.
- **No duplicates**: Each **LCI flow** should appear **only once** across all tables.
- **Output only the six tables**: Your entire response must consist of the six tables only. Do not include any extra text before, between, or after the tables.

#### Product Stage

| Module | Flow Name | Module Assignment Rationale | Quantity | Unit | Quantification Evidence |
| ------ | --------- | --------------------------- | -------- | ---- | ----------------------- |
|        |           |                             |          |      |                         |
| ...    | ...       | ...                         | ...      | ...  | ...                     |

#### Distribution & Setup Stage

| Module | Flow Name | Module Assignment Rationale | Quantity | Unit | Quantification Evidence |
| ------ | --------- | --------------------------- | -------- | ---- | ----------------------- |
|        |           |                             |          |      |                         |
| ...    | ...       | ...                         | ...      | ...  | ...                     |

#### Use & Operation Stage

| Module | Flow Name | Module Assignment Rationale | Quantity | Unit | Quantification Evidence |
| ------ | --------- | --------------------------- | -------- | ---- | ----------------------- |
|        |           |                             |          |      |                         |
| ...    | ...       | ...                         | ...      | ...  | ...                     |

#### End-of-Life Stage

| Module | Flow Name | Module Assignment Rationale | Quantity | Unit | Quantification Evidence |
| ------ | --------- | --------------------------- | -------- | ---- | ----------------------- |
|        |           |                             |          |      |                         |
| ...    | ...       | ...                         | ...      | ...  | ...                     |

#### Beyond System Boundary Stage

| Module | Flow Name | Module Assignment Rationale | Quantity | Unit | Quantification Evidence |
| ------ | --------- | --------------------------- | -------- | ---- | ----------------------- |
|        |           |                             |          |      |                         |
| ...    | ...       | ...                         | ...      | ...  | ...                     |

#### Unassigned Flow

| Module | Flow Name | Module Assignment Rationale | Quantity | Unit | Quantification Evidence |
| ------ | --------- | --------------------------- | -------- | ---- | ----------------------- |
|        |           |                             |          |      |                         |
| ...    | ...       | ...                         | ...      | ...  | ...                     |



## INPUTS

LCA Taxonomy:
{taxonomy_text}

Source Tables:
{source_tables}