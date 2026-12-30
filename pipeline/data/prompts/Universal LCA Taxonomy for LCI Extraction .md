# Universal LCA Taxonomy for LCI Extraction

##  Universal Stage Structure
This taxonomy organizes the lifecycle modules into **5 Universal Stages for LCI extraction and traceability. Classification and reporting should align with this structure when sufficient evidence is provided; otherwise assign to an aggregated module** (e.g., **A1–A3**, **A4–A5**, **B2–B5**, **C3/C4**) rather than inferring a split.

| Stage Name                              | Modules Included               |
| :-------------------------------------- | :----------------------------- |
| **1. Product Stage**                    | **A1, A2, A3,A1-A3**           |
| **2. Distribution & Setup Stage**       | **A4, A5,A4-A5**               |
| **3. Use & Operation Stage**            | **B1,B2,B3,B4,B5,B6,B7,B2-B5** |
| **4. End-of-Life Stage**               | **C1, C2, C3, C4,C1-C4,C3/C4** |
| **5. Beyond the System Boundary Stage** | **D**                          |

---

## Product Stage

### Module A1:Raw Material Supply

#### 1. Core Definition
**Extraction and processing of raw materials, biomass production, and processing of secondary material inputs.** 

#### 2. Scope of Inclusions

* **Primary Extraction:** Extraction and processing of raw materials (e.g. mining processes) and biomass production and processing.
* **Secondary Inputs:** Processing of recycled materials (secondary materials) and reuse of products or materials from a previous system.
* **Upstream Energy:** Generation of electricity, steam and heat from primary energy resources, also including their extraction, refining and transport.
* **Secondary Fuels:** Energy recovery and other recovery processes from secondary fuels .

#### 3. Critical Boundary Logic
* **A1 vs. Previous System:** A1 only starts **after** the material has reached the "End-of-Waste" state. Sorting or processing waste *before* this state belongs to the previous product system.
* **A3 vs. A1 (Make vs. Buy):**
    * **A3 (Internal):** If a pre-product is manufactured **on-site** (within the reporting facility), its production impacts are **A3**.
    * **A1 (External):** If a pre-product is purchased from an external supplier, its entire production burden is **A1**.
*  **Energy Scope:** Attribute the upstream burdens of an energy carrier to the module where the energy is **consumed** (e.g.A3/B6), and count it **once**. Use A1 for upstream energy only when it is embedded in upstream material supply chains explicitly modelled in A1 datasets.

### Module A2:Transport to Manufacturer

#### 1. Core Definition
**Transport to the manufacturer.** 

#### 2. Scope of Inclusions
* **supplier → factory gate:** Transportation of raw materials and pre-products **up to the factory gate**. 
*   **gate → receiving/warehouse (before manufacturing):** classify as A2 when the activity occurs after the factory gate but before manufacturing starts. 
* **Transport Losses:** Environmental impacts related to material wastage or losses that are **explicitly reported** to occur during this transport phase.

#### 3. Critical Boundary Logic
* **A2 vs. A4 (Direction):**
    * **A2** is strictly **Inbound** (Supplier $\to$ Factory Gate). 
    * **A4** is **Outbound** (Factory Gate $\to$ User/Site). 
* **A2 vs. A3 :**
    *  A2 ends before manufacturing starts;
    *  A3 covers transport/handling within manufacturing steps.

### Module A3:Manufacturing & Assembly

#### 1. Core Definition
**Manufacturing.**

#### 2. Scope of Inclusions
* **Manufacturing of Products & Co-products:** Main assembly, synthesis, or fabrication steps to produce the declared product and co-products.
* **Production of Ancillary Materials or Pre-products:** Manufacturing of intermediate components (internal pre-products) and materials used *during* the process(e.g.lubricant/catalyst/solvent).
* **Packaging Production:** Manufacturing of the packaging that leaves the factory gate with the product.
* **Process energy & utilities:** Electricity/steam/heat/fuels consumed on-site during manufacturing (incl. auxiliary equipment).

#### 3. Critical Boundary Logic
* **A3 vs. A5 (Packaging):**
    * **A3:** Includes the *manufacturing* of the packaging box.
    * **A5:** Includes the *disposal* of that box after the user unpacks it.

### Product Stage Notes

#### 1.Aggregated assignment (A1–A3)

**Rule:** If a paper reports an undifferentiated total for the product stage (e.g., “Production phase”, “Cradle-to-gate”, “Manufacturing/production”, “A1–A3”) **without separating A1, A2, and A3**, **do not guess**. Assign it to **A1–A3**.

#### 2. Waste processing in the product stage (A1–A3)

**Rule:** Waste processing reported as part of the product stage shall be assigned to **A1–A3** unless the data source explicitly allocates it to A1, A2, or A3. In particular:

- **Factory waste:** Assign to **A3** only when explicitly reported as **on-site manufacturing** waste treatment; otherwise assign to **A1–A3**.
- **Packaging not leaving the factory gate:** Assign to **A1–A3** unless explicitly separated.

---

## Distribution & Setup Stage

### Module A4:Distribution & Transport to Deployment/Installation site

#### 1. Core Definition
**Transport of the product from the production gate to the site of deployment or installation.**

#### 2. Scope of Inclusions
* **Transport (multi-leg allowed):** production gate → deployment/installation site
* **Exclude:** on-site installation/deployment operations (A5).

### Module A5:Installation & Commissioning

#### 1. Core Definition
**On-site deployment/installation of the product at the deployment site (including commissioning/setup).**

#### 2. Scope of Inclusions
* **Installation Resources:** Energy and water consumed specifically for the assembly, mounting, or setup of the product at the deployment site.
*  **Ancillary Materials:** Manufacture and transportation of additional materials required for installation but not supplied with the product.
* **Commissioning & On-site Operations:** Initial startup, calibration, or configuration activities required to bring the product to an operational state.

#### 3. Critical Boundary Logic
* **A3 vs A5 (Packaging burden vs installation-stage packaging waste):**
    * **A3:** Covers the *manufacturing* of the packaging (production burden).
    * **A5:** Covers the *packaging waste processing* of that packaging immediately after unpacking.

### Distribution & Setup Stage Notes

#### A4–A5 combined items (do not force a split)

**Rule:** When a paper reports any of the following for the Distribution & Setup Stage **without explicitly allocating them to A4 or A5**, assign them to the combined label **A4–A5**:

- **Storage of products:** including provision of heating, cooling, humidity control, etc. 
- **Wastage of products:** including additional production processes to compensate for losses. 
- **Waste processing during A4–A5 activities:** waste from product packaging and product wastage during the distribution/setup processes, up to the end-of-waste state or disposal of final residues. 

**Optional split (only if explicitly separated in the source):**
 If the paper explicitly distinguishes location/timing, you may allocate these items to **A4** (logistics chain) or **A5** (on-site setup). Otherwise keep **A4–A5** as reported in the standard.

---

## Use & Operation Stage

### Module B1:Use (Product Emissions)

#### 1. Core Definition
**Use of the installed product in terms of any emissions to the environment (not covered by B2-B7).**

#### 2. Scope of Inclusions
* **Substance Release:** Emissions of substances from the product itself into the environment (e.g., off-gassing of VOCs from plastics, leaching of heavy metals into soil).
* **Wear Emissions:** Release of particulate matter generated by friction or mechanical wear during use (e.g., tire wear particles, brake dust, microplastics from textiles).
* **Rule:** Exclude emissions driven by operational energy/water use → B6/B7.

#### 3. Critical Boundary Logic
* **B1 vs. B2 (Source of Emission):**
    * **B1:** Emissions come **from the product material** itself (e.g. chalking particles / material degradation particles).
    * **B2:** Emissions come **from maintenance activities** applied to the product (e.g., cleaning water runoff).

### Module B2:Maintenance (Planned Servicing)

#### 1. Core Definition
**Planned technical and administrative actions during the service life to maintain the product in a state where it can perform its required function, including cleaning, servicing, and the replacement or mending of worn parts.**

#### 2. Scope of Inclusions
* **Preventative Maintenance:** Scheduled activities such as regular inspection, cleaning, calibration, and repainting to preserve functional or aesthetic qualities.
* **Consumables & Worn Parts:** Planned replacement of minor components or consumables that wear out regularly.
* **Maintenance Resources:** Energy and water used **specifically for cleaning or maintenance processes**.
* **Supply Chain of Maintenance Goods:** Production and transportation of ancillary materials and spare parts used for maintenance,including cleaning.
* **Maintenance Waste:** End-of-life processing of waste generated during maintenance.(incl. transport of maintenance waste).

#### 3. Critical Boundary Logic
* **B2 vs. B3 (Planned vs. Unplanned):**
    * **B2:** Scheduled/Preventative actions.
    * **B3 :** Corrective/Reactive actions due to failure.
* **B2 vs. B4 (Worn parts vs whole element):**
    * **B2:** Replacement of **worn parts** or consumables (e.g., changing a filter).
    * **B4:** Replacement of a **whole functional element** (e.g., changing the entire motor).
* **B2 vs. B6/B7 (Purpose):**
    * **B2:** Water/Energy used to **clean/maintain** the product.
    * **B6/B7:** Water/Energy used to **operate** the product.

* **B2 vs. B5 (Scale of Intervention):**
    * **B2 (Isolated):** Maintenance of specific components as routine events (e.g., repainting a single scratch).
    * **B5 (Concerted):** Maintenance, repair, or replacement of a **whole section** or system as part of a **concerted programme** (e.g., repainting the entire factory line, a complete fleet overhaul).

### Module B3:Repair

#### 1. Core Definition
**Corrective, responsive or reactive actions during the service life to return a failed or damaged product to an acceptable condition (incl. restoring functional/technical performance and aesthetic qualities).**

#### 2. Scope of Inclusions
* **Corrective Actions:** Unscheduled repairs triggered by failure, breakdown, or accidental damage.
* **Spare Parts & Logistics:**
    * **Supply:** Production and transportation of replacement parts and ancillary materials.
    * **Transport Wastage:** Includes the environmental impacts of any materials wasted or damaged **during the repair-related transportation**.
* **Repair Resources:** Energy and water consumed by repair tools or processes.
* **Repair Waste & Removed Parts:**
    * **Removed Components:** End-of-life processing of the **broken part or component that was removed**.
    * **Process Waste:** Disposal of waste from the repair process itself (e.g., used packaging of spare parts) and waste from repair-related transportation.

### Module B4: Replacement

#### 1. Core Definition
**All technical and associated administrative actions during the service life to restore the product to a condition where it can fulfil its required function, by replacing the whole product unit (whole element), including production of the replacement unit, the replacement process, and end-of-life of the removed unit.**

#### 2. Scope of Inclusions
* **Production of Components:** The production of the components and of ancillary materials used for replacement.
* **Replacement Process:** The replacement process itself, including related water and energy use and the production aspects and impacts of any waste of materials used during the replacement process.
* **Transportation & Transport Losses:** The transportation of the component and ancillary materials used for replacement,including the production aspects and impacts of any losses of material damaged during transportation.
* **End-of-Life of Wastes & Removed Parts:** The end-of-life processes of

    any losses suffered during transportation and the replacement process and the components and ancillary materials removed.

### Module B5: Refurbishment

#### 1. Core Definition
**Combination of all technical and associated administrative actions during the service life of a product associated with the return of the product or its parts to a condition in which it can perform its required functions.**

#### 2. Scope of Inclusions
* **Concerted Programme:** Activities covering a **concerted programme of maintenance, repair and/or replacement activity**, across a significant part or whole section of the product.
* **Restoration:** Restoration activities should be included within refurbishment.
* **Production of Inputs:** The production of the components and ancillary materials used for refurbishment.
* **Refurbishment Process:**
    * The refurbishment process and related **water and energy use**.
    * Includes **production aspects and impacts of any waste of materials used** during the refurbishment process.
* **Transportation & Transport Losses:** The transportation of the component and ancillary materials used for refurbishment, including **production aspects and impacts of any losses during transportation**.
* **End-of-Life of Wastes & Removed Parts:** The end-of-life processes of:
    * Any losses suffered during transportation.
    * Any losses suffered during the refurbishment process.
    * The **components and ancillary materials removed** during the refurbishment.

### Module B6: Operational Energy Use

#### 1. Core Definition
**Energy use to operate the product or technical system during its normal operation, covering the period from handover to the end of life.**

#### 2. Scope of Inclusions
* **Operational Energy Consumption:** Energy use during the operation of the product, together with its associated environmental aspects and impacts.
* **Operational equipment/systems :** Any equipment or subsystems that consume energy to deliver the declared function during use (e.g., motors, pumps, compressors, electronics/controls, ICT equipment, charging infrastructure, auxiliary heating/cooling if applicable).
* **Energy Waste Processing:** Processing and transportation of **any waste arising on site from the use of energy** (e.g., nuclear waste allocated from grid electricity usage).
* **Energy provision (upstream impacts):** Include the upstream processes required to supply the energy consumed during operation (e.g., electricity generation mix; fuel production and delivery) as part of the **associated environmental aspects and impacts** of operational energy use. 
* **Exclude energy-supply equipment life cycle:**Production/transport/installation of equipment required to supply energy belong to A1–A5; its maintenance energy belongs to B2–B5; its end-of-life belongs to C1–C4.

### 3. Critical Boundary Logic
* **B6 vs. B2-B5 (Maintenance Energy):**
    * **B6:** Energy used for **normal operation**.
    * **B2-B5:** Energy use during **maintenance, repair, replacement or refurbishment** activities (e.g., electricity for a vacuum cleaner during cleaning).

### Module B7: Operational Water Use

#### 1. Core Definition
**Water use required for normal operation, covering the period from handover/start of use to end of service life, as applicable.**

#### 2. Scope of Inclusions
* **Operational Water Use:** Water used during normal operation to deliver the declared function, together with its associated environmental aspects and impacts considering the life cycle of water including production and transportation and waste water treatment.
* **Life cycle of water:** Include water provision (production & transport) and wastewater treatment.

#### 3. Critical Boundary Logic
* **B7 vs. B2 (The "Cleaning" Rule):**
    * **Strict rule:** Water used for cleaning as maintenance → B2 (never B7).

### Use & Operation Stage Notes

#### B2–B5 aggregated (do not force a split)

**Rule (default):** If a paper reports servicing/maintenance/repair/replacement/refurbishment impacts **without explicitly distinguishing** planned vs unplanned actions, part vs whole-element replacement, or a concerted programme, assign them to the combined label **B2–B5** .

**Optional split (only if explicit evidence is provided):**
- **B2:** explicitly scheduled/preventative maintenance (routine servicing/cleaning/calibration; worn parts/consumables).
- **B3:** explicitly unplanned corrective repair due to failure/damage.
- **B4:** explicitly replacement of the **whole functional element / whole product unit**.
- **B5:** explicitly a **concerted programme** affecting a significant part/whole section.

#### B3 / B4 / B5 disambiguation (Repair vs Replacement vs Refurbishment)

**Rule 1 — Repair vs Replacement (part vs whole element):**

- **B3 (Repair):** Replacement of a **broken component or part** due to damage/failure is classified as **repair**.
- **B4 (Replacement):** Replacement of a **whole functional element / whole product unit** due to damage/failure is classified as **replacement**.

**Rule 2 — Replacement vs Refurbishment (isolated vs concerted programme):**

- **B4 (Replacement):** A **standalone/isolated** replacement of a whole element (one unit, one event) remains **B4**. 
- **B5 (Refurbishment):** Replacement of a whole element performed as part of a **concerted programme** of replacement/renewal (multiple coordinated actions, large scope) is classified as **refurbishment**.

---

## End-of-Life Stage

### Module C1: Deconstruction & Dismantling

#### 1. Core Definition

**Deconstruction of the product from the site of use, including dismantling (and demolition where relevant) and initial on-site sorting of the materials.** 

#### 2. Scope of Inclusions

- **Deconstruction / dismantling (and demolition where relevant):** Physical removal of the product from its location of use. 
- **Initial on-site sorting:** Initial separation of materials/waste fractions at the deconstruction site. 
- **Associated on-site resources (if reported):** Energy/water/fuels used for deconstruction activities. 

#### 3. Critical Boundary Logic

- **C1 vs. C3 (On-site vs. off-site):**
  - **C1:** Initial **on-site** sorting. 
  - **C3:** Waste processing after collection/transport (off-site treatment).

### Module C2: Transport to Waste Processing

#### 1. Core Definition

**Transport of the discarded product as part of waste processing (e.g., to a recycling site and to final disposal).**

#### 2. Scope of Inclusions

- **Collection and transport of waste:** From the site of use (or C1 site) to waste processing/recycling/disposal facilities. 
- **All transport before end-of-waste :** Collection/transport while outputs have **not yet reached the end-of-waste state**.

#### 3. Critical Boundary Logic

- **C2 vs. Module D:**
  - **C2:** Transport **before** outputs reach the end-of-waste state. 
  - **Module D:** Transport **after** end-of-waste is reached (beyond the end-of-life system boundary).

### Module C3: Waste Processing (Recovery Operations)

#### 1. Core Definition

**Waste processing, including collection of waste fractions, intended for reuse, recycling and/or energy recovery.** 

#### 2. Scope of Inclusions

- **Collection of waste fractions:** Collection/separation of waste fractions directed to reuse/recycling/energy recovery. 
- **Recovery processing operations:** Processing steps intended for reuse/recycling/energy recovery (burdens of the operations). 
- **Thermal treatment / incineration (when not clearly specified):** If the source does not explicitly state whether the operation is **recovery (C3)** or **final disposal (C4)**, classify it as **C3/C4**. 

#### 3. Critical Boundary Logic

- **C3 vs. C4 (Recovery vs. disposal):**
  - **C3:** Intended for reuse/recycling/energy recovery. 
  - **C4:** Final disposal/elimination. 
  - **If not explicit:** use the combined label **C3/C4** .
- **C3 vs. Module D (End-of-waste boundary):**
  - **C3:** Activities before end-of-waste (within the end-of-life system boundary). 
  - **Module D:** After end-of-waste (beyond the system boundary). 

### Module C4: Disposal (Final Elimination)

#### 1. Core Definition

**Waste disposal including physical pre-treatment and management of the disposal site.**

#### 2. Scope of Inclusions

- **Final disposal operations:** Disposal/elimination of waste (e.g., landfilling; incineration when treated as disposal).
- **Physical pre-treatment (for disposal):** Pre-treatment required to make waste suitable/safe for final disposal.
- **Loads stay in the product system:** Loads/emissions from disposal are attributed to the product system under study.

#### 3. Critical Boundary Logic

- **C4 vs. Module D (exported energy benefit):**
  - **C4:** Burdens/loads of the disposal process.
  - **Module D:** Potential benefits from utilisation of energy generated by disposal (if reported).

### End-of-Life Stage Notes

#### 1. Aggregated assignment (C1–C4)

**Rule:** If a paper reports an undifferentiated total for the end-of-life stage (e.g., “EoL”, “End-of-life”, “Disposal phase”, “Waste management”, “C-stage”) **without separating C1, C2, C3, and C4**, **do not guess**. Assign it to **C1–C4**.

---

## Beyond the System Boundary Stage

### Module D: Benefits and Loads Beyond the System Boundary

#### 1. Core Definition

**Potential loads and benefits of secondary material, secondary fuel, or recovered energy leaving the product system beyond the end-of-waste boundary, reflecting substitution of primary production in a subsequent system.**

#### 2. Scope of Inclusions

- **Exports covered:** Secondary materials, secondary fuels, and recovered/exported energy leaving the product system after reaching the end-of-waste state.
- **Beyond-boundary loads:** Loads of recycling/recovery processes occurring **after** the end-of-waste state, up to the point of functional equivalence where substitution takes place.
- **Substitution (avoided loads):** Avoided impacts from substituted primary material production or substituted primary energy generation in the subsequent system, consistent with the source’s stated scenario/method.

#### 3. Critical Calculation Logic

- **Net output flow only:** Calculate substitution effects **only for the resulting net output flow** of secondary material/fuel/energy from the whole product system.
- **Net flow principle:** Net output is the system’s total outputs minus total inputs of the same secondary material/fuel/energy.
- **Functional equivalence / value correction:** If functional equivalence is not met, apply a justified value-correction factor.

#### 4. Critical Boundary Logic

- **D vs. C1–C4 (end-of-waste boundary):**
  - **C1–C4:** Burdens of end-of-life processing **up to** the end-of-waste state (within the product system boundary).
  - **Module D:** Loads and benefits **after** the end-of-waste state, including substitution effects beyond the system boundary.

- **Closed-loop rule (no double counting):**
  - Secondary material output that replaces the same material input one-to-one in a closed loop is allocated to the product system under study, **not** to Module D.

- **Co-products exclusion:**
  - Avoided impacts from flows allocated as co-products shall **not** be included in Module D.

- **Exported energy from disposal:**
  - Potential benefits from utilisation of energy generated by waste disposal processes (e.g., in C4) may be reported in Module D, if applicable.