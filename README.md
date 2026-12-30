<div align="center">

# ♻️ Paper2LCI

**Automated Life Cycle Inventory (LCI) Table Extraction from Scientific Papers**

[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://www.python.org/)
[![Gemini](https://img.shields.io/badge/Gemini-2.5_Pro-4285F4?logo=google&logoColor=white)](https://aistudio.google.com/)
[![OpenAI](https://img.shields.io/badge/OpenAI-GPT--5.1-412991?logo=openai&logoColor=white)](https://platform.openai.com/)
[![MinerU](https://img.shields.io/badge/PDF_Parsing-MinerU-orange)](https://mineru.net)

</div>

---

## 📖 Overview

**Paper2LCI** is an automated pipeline that extracts structured Life Cycle Inventory (LCI) tables from scientific LCA papers using large language models. It takes a raw PDF as input and produces hierarchical, evaluation-ready LCI tables through a series of staged extractions and multi-agent refinements — eliminating the need for manual data extraction from literature.

---

## ✨ Key Features

- 📄 **PDF Parsing** — Converts research papers to structured Markdown via MinerU
- 📊 **Multi-stage LCI Extraction** — Progressive extraction from raw tables to refined LCI data
- 🤖 **Multi-agent Refinement** — Three-agent iterative refinement (Coverage Scout, Consistency Auditor, Integrator)
- 🌲 **Hierarchical Organization** — Automatically reorganizes flow names into parent-child component trees (e.g., Battery pack → Battery Cell, BMS, Cooling system)
- 📐 **Automated Evaluation** — Quality scoring across 5 dimensions
- 🔌 **Multi-provider Support** — Compatible with Gemini, OpenAI, and OpenRouter

---

## ⚙️ Pipeline

Paper2LCI runs end-to-end automatically across 6 stages:

| Stage | Name | Description | Output |
|-------|------|-------------|--------|
| **0** | 📄 PDF → Markdown | Parses PDF using MinerU (tables, figures, text) | `paper.md` |
| **1** | 🗂️ Source Tables | Transcribes raw tables directly from the paper | `source_tables.md` |
| **2** | 🔍 Primary Tables | First-pass LCI extraction and structuring | `primary_tables.md` |
| **3** | 🔬 Preliminary Tables | Augmented extraction using full text + figures | `preliminary_tables.md` |
| **4** | ✨ Refined Tables | Multi-agent iterative refinement (3 iterations) + parent-child flow name organization | `refined_tables.md` |
| **5** | 📐 Evaluation | Automated quality scoring (5 dimensions) | `evaluation_*.json` |

---

## 🛠️ Installation

**Requirements:** Python 3.9+

```bash
git clone https://github.com/IceLab-X/Paper2LCI.git
cd Paper2LCI/pipeline
pip install -r requirements.txt
```

---

## 🔑 Configuration

Copy the example config and fill in your API keys:

```bash
cp config.example.yaml config.yaml
```

Then edit `config.yaml`:

```yaml
extraction:
  provider: "openrouter"  # "gemini", "openai", or "openrouter"

openrouter:
  api_key: "YOUR_OPENROUTER_API_KEY"

evaluation:
  provider: "openai"

openai:
  api_key: "YOUR_OPENAI_API_KEY"

mineru:
  api_key: "YOUR_MINERU_API_KEY"

supabase:
  url: "YOUR_SUPABASE_URL"
  service_key: "YOUR_SUPABASE_SERVICE_KEY"
  bucket_name: "YOUR_BUCKET_NAME"
  s3_endpoint: "YOUR_SUPABASE_S3_ENDPOINT"
  s3_access_key: "YOUR_S3_ACCESS_KEY"
  s3_secret_key: "YOUR_S3_SECRET_KEY"
  s3_region: "us-east-2"
```

**Get your API keys here:**

| Service | Link | Used for |
|---------|------|---------|
| OpenRouter | [openrouter.ai/keys](https://openrouter.ai/keys) | Stage 1–4 extraction |
| Gemini | [aistudio.google.com](https://aistudio.google.com/apikey) | Stage 1–4 extraction (alternative) |
| OpenAI | [platform.openai.com](https://platform.openai.com/api-keys) | Stage 5 evaluation (gpt-5.1) |
| MinerU | [mineru.net](https://mineru.net) | Stage 0 PDF parsing |
| Supabase | [supabase.com](https://supabase.com) | Stage 0 PDF hosting (required for MinerU) |

---

## 🚀 Quick Start

All commands below are run from inside the `pipeline/` directory (where you already are after installation). Source PDFs are not included because of publisher copyright. Create a folder called `examples/` and put your own LCA paper in it, for example `examples/my_paper.pdf`.

**Process a single paper:**

```bash
python main.py --pdf examples/my_paper.pdf
```

**Process all papers in the `examples/` directory:**

```bash
python main.py --batch
```

**Specify a custom output folder name:**

```bash
python main.py --pdf examples/my_paper.pdf --name my_run
```

**Output structure:**

```
outputs/
└── my_paper/
    ├── paper.md                          ← Stage 0: PDF → Markdown
    ├── source_tables.md                  ← Stage 1: Source Tables
    ├── primary_tables.md                 ← Stage 2: Primary Tables
    ├── preliminary_tables.md             ← Stage 3: Preliminary Tables
    ├── refined_tables_iter1.md           ← Stage 4: Iteration 1
    ├── change_requests_iter1.md          ←          Iteration 1 change requests
    ├── missing_flow_candidates_iter1.md  ←          Iteration 1 missing flows
    ├── refined_tables_iter2.md           ←          Iteration 2
    ├── refined_tables_iter3.md           ←          Iteration 3
    ├── refined_tables.md                 ←          Final refined + hierarchical tables
    ├── paper_flow_list_*.json            ←          Paper flow list
    └── evaluation_refined_*.json         ← Stage 5: Quality Evaluation
```

---

## 📚 Benchmark Corpus

We provide a benchmark corpus of **110 LCA papers** covering diverse product systems and system boundaries, used to evaluate Paper2LCI's extraction performance.

The corpus metadata (paper titles, DOIs, categories) is available in [`Paper2LCI_benchmark_corpus.xlsx`](Paper2LCI_benchmark_corpus.xlsx). The source PDFs are referenced by DOI or URL and are not redistributed.

---

## 📊 Reconstruction Results

[`result_package/`](result_package) contains one folder per benchmark paper with the primary, preliminary, and refined tables, the change requests and missing-flow candidates from each refinement round, and the LCI-EVAL scores. The verbatim source-table transcriptions (`source_tables.md`) are not included because they reproduce publisher content. The frozen paper flow list (`paper_flow_list_*.json`) is available for 105 of the 110 papers (not for papers 55, 79, 80, 83, and 101).

Recompute the benchmark scores from the released files (no API key or extra packages needed):

```bash
python summarize_benchmark_scores.py
```

Recompute the life cycle module coverage of the 41 cradle-to-grave papers (needs `pip install openpyxl`):

```bash
python summarize_module_coverage.py
```

Browse the reconstructed inventories online: [Paper2LCI web interface](https://paper2lci.agentnetzero.com).

---

## 🧾 Prompts

All prompts are in [`pipeline/data/prompts/`](pipeline/data/prompts), including those for the Coverage Scout (`refine_agent_1_coverage_scout.md`), Consistency Auditor (`refine_agent_2_consistency_auditor.md`), Integrator (`refine_agent_3_integrator.md`), and LCI-EVAL (`evaluate_lca_tables.md`).

---

## 📝 Citation

Bohao Liu, Bin Chen, Xin Wang, and Wei W. Xing. *Paper2LCI: Automated Life Cycle Inventory Reconstruction from Published Studies with Open Evaluation Infrastructure*. Manuscript under review, 2026.

---

## 📄 License

The code is licensed under the MIT License — see [LICENSE](LICENSE) for details. Copyright in the source papers remains with their publishers and authors.
