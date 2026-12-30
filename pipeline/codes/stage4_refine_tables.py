"""
Stage 4: Multi-agent Refinement + Hierarchical Organization

Runs FIXED_ITERATIONS (3) rounds of three-agent refinement, then reorganizes
the Flow Name column into a parent-child tree hierarchy. The final output
refined_tables.md is already organized.
"""
import os
import re
import logging
from typing import Optional
from .utils import load_prompt_template, load_images_from_contexts
from .llm_utils import get_llm_response
from .stage3_preliminary_tables import extract_images_with_context

logger = logging.getLogger(__name__)

FIXED_ITERATIONS = 3


# ==============================================================================
# Organize: parse and rewrite Flow Name hierarchy
# ==============================================================================

def _parse_md(text: str) -> list:
    """Split markdown text into alternating 'text' / 'table' block dicts."""
    blocks = []
    lines = text.splitlines(keepends=True)
    current_kind = None
    buf = []

    def flush():
        if buf:
            blocks.append({"kind": current_kind, "lines": list(buf)})
            buf.clear()

    for line in lines:
        kind = "table" if line.strip().startswith("|") else "text"
        if kind != current_kind:
            flush()
            current_kind = kind
        buf.append(line)

    flush()
    return blocks


def _is_alignment_row(line: str) -> bool:
    stripped = line.strip()
    if not stripped.startswith("|"):
        return False
    inner = stripped.strip("|").strip()
    cells = [c.strip() for c in inner.split("|") if c.strip()]
    return bool(cells) and all(re.match(r"^:?-+:?$", c) for c in cells)


def _find_header_and_align(lines: list):
    header_idx = -1
    for i, line in enumerate(lines):
        if line.strip().startswith("|") and not _is_alignment_row(line):
            header_idx = i
            break
    if header_idx < 0:
        return -1, -1
    for i in range(header_idx + 1, len(lines)):
        if _is_alignment_row(lines[i]):
            return header_idx, i
    return -1, -1


def _has_flow_name_column(header_line: str) -> bool:
    parts = [p.strip() for p in header_line.split("|")]
    return "Flow Name" in parts


def _table_has_content(data_rows: list) -> bool:
    return any(
        any(c.strip() for c in row.split("|")[1:-1])
        for row in data_rows
    )


def _collect_section_labels(blocks: list) -> list:
    labels = []
    current_label = "(unknown section)"
    for block in blocks:
        if block["kind"] == "text":
            for line in reversed(block["lines"]):
                m = re.search(r"^#{1,6}\s+(.+)", line.strip())
                if m:
                    current_label = m.group(1).strip()
                    break
        else:
            labels.append(current_label)
    return labels


def _organize_table_block(config: dict, block: dict, section_label: str) -> dict:
    """Send one table block to the LLM for hierarchy reorganization."""
    lines = block["lines"]
    header_idx, align_idx = _find_header_and_align(lines)
    if header_idx < 0 or align_idx < 0:
        return block

    if not _table_has_content(lines[align_idx + 1:]):
        return block

    if not _has_flow_name_column(lines[header_idx]):
        logger.warning(f"  [{section_label}] No 'Flow Name' column, skipping.")
        return block

    template = load_prompt_template("organize_tables")
    prompt = template.replace("{table_text}", "".join(lines))

    logger.info(f"  [{section_label}] Organizing hierarchy...")
    response = get_llm_response(
        config=config,
        prompt=prompt,
        task_type="organize",
    )

    if not response or not response.strip():
        return block

    table_lines = [l for l in response.splitlines(keepends=True) if l.strip().startswith("|")]
    if not table_lines:
        return block

    if table_lines and not table_lines[-1].endswith("\n"):
        table_lines[-1] += "\n"

    return {"kind": "table", "lines": table_lines}


def _organize_tables_text(text: str, config: dict) -> str:
    """Reorganize all Flow Name columns in a markdown string into tree hierarchy."""
    blocks = _parse_md(text)
    section_labels = _collect_section_labels(blocks)
    label_i = 0
    new_blocks = []
    for block in blocks:
        if block["kind"] == "table":
            label = section_labels[label_i] if label_i < len(section_labels) else f"Table {label_i + 1}"
            new_blocks.append(_organize_table_block(config, block, label))
            label_i += 1
        else:
            new_blocks.append(block)
    return "".join("".join(b["lines"]) for b in new_blocks)


# ==============================================================================
# Stage 4 main function
# ==============================================================================

def extract_refined_tables(
    primary_tables_md_path: str,
    preliminary_tables_md_path: str,
    paper_md_path: str,
    config: dict,
    output_dir: str = None,
    max_iterations: Optional[int] = None
) -> str:
    """Stage 4: iterative multi-agent refinement then Flow Name hierarchy organization.

    Runs FIXED_ITERATIONS (3) rounds. Each round calls three agents in sequence:
      - Agent 1 (Coverage Scout): identify missing flows.
      - Agent 2 (Consistency Auditor): audit for errors and produce change requests.
      - Agent 3 (Integrator): apply change requests and output the revised tables.

    After refinement the Flow Name column is reorganized into a parent-child tree
    and the result overwrites refined_tables.md.

    Args:
        max_iterations: Deprecated — kept for API compatibility but ignored.

    Returns:
        Final organized refined tables as a markdown string.
    """
    for path in (primary_tables_md_path, preliminary_tables_md_path, paper_md_path):
        if not os.path.exists(path):
            logger.error(f"File not found: {path}")
            return ""

    logger.info("[Stage 4] Starting multi-agent refinement")

    try:
        with open(primary_tables_md_path, 'r', encoding='utf-8') as f:
            primary_tables_content = f.read()
        with open(preliminary_tables_md_path, 'r', encoding='utf-8') as f:
            preliminary_tables_content = f.read()
        with open(paper_md_path, 'r', encoding='utf-8') as f:
            paper_content = f.read()

        logger.info("[Stage 4] Loading LCA Taxonomy...")
        taxonomy_text = load_prompt_template("Universal LCA Taxonomy for LCI Extraction ")

        logger.info("[Stage 4] Extracting paper images...")
        image_contexts = extract_images_with_context(paper_md_path)
        images, image_captions = load_images_from_contexts(image_contexts, "Stage 4")

        if output_dir:
            os.makedirs(output_dir, exist_ok=True)

        current_tables = preliminary_tables_content

        for iteration in range(1, FIXED_ITERATIONS + 1):
            logger.info("=" * 80)
            logger.info(f"[Stage 4] Iteration {iteration}/{FIXED_ITERATIONS}")
            logger.info("=" * 80)

            # Agent 1: Coverage Scout
            logger.info(f"[Stage 4] [{iteration}] Agent 1: Coverage Scout")
            prompt_1 = (load_prompt_template("refine_agent_1_coverage_scout")
                        .replace("{taxonomy_text}", taxonomy_text)
                        .replace("{primary_tables_content}", primary_tables_content)
                        .replace("{preliminary_tables_content}", current_tables)
                        .replace("{paper_content}", paper_content))

            missing_flow_candidates = get_llm_response(
                config=config,
                prompt=prompt_1,
                images=images if images else None,
                image_captions=image_captions if image_captions else None,
                task_type="extraction",
            ) or ""

            if output_dir:
                with open(os.path.join(output_dir, f"missing_flow_candidates_iter{iteration}.md"), 'w', encoding='utf-8') as f:
                    f.write(missing_flow_candidates)

            # Agent 2: Consistency Auditor
            logger.info(f"[Stage 4] [{iteration}] Agent 2: Consistency Auditor")
            prompt_2 = (load_prompt_template("refine_agent_2_consistency_auditor")
                        .replace("{taxonomy_text}", taxonomy_text)
                        .replace("{preliminary_tables_content}", current_tables)
                        .replace("{paper_content}", paper_content)
                        .replace("{missing_flow_candidates}", missing_flow_candidates))

            change_requests = get_llm_response(
                config=config,
                prompt=prompt_2,
                images=images if images else None,
                image_captions=image_captions if image_captions else None,
                task_type="extraction",
            ) or ""

            if output_dir:
                with open(os.path.join(output_dir, f"change_requests_iter{iteration}.md"), 'w', encoding='utf-8') as f:
                    f.write(change_requests)

            # Agent 3: Integrator
            logger.info(f"[Stage 4] [{iteration}] Agent 3: Integrator")
            prompt_3 = (load_prompt_template("refine_agent_3_integrator")
                        .replace("{taxonomy_text}", taxonomy_text)
                        .replace("{preliminary_tables_content}", current_tables)
                        .replace("{change_requests_content}", change_requests))

            refined = get_llm_response(
                config=config,
                prompt=prompt_3,
                task_type="extraction",
            )

            if refined and refined.strip():
                current_tables = refined
            else:
                logger.warning(f"[Stage 4] [{iteration}] Agent 3 returned empty, keeping current tables")

            if output_dir:
                with open(os.path.join(output_dir, f"refined_tables_iter{iteration}.md"), 'w', encoding='utf-8') as f:
                    f.write(current_tables)

        logger.info("[Stage 4] Refinement complete, organizing Flow Name hierarchy...")

        # Organize Flow Name column into parent-child tree
        organized_tables = _organize_tables_text(current_tables, config)

        if output_dir:
            refined_tables_path = os.path.join(output_dir, "refined_tables.md")
            with open(refined_tables_path, 'w', encoding='utf-8') as f:
                f.write(organized_tables)
            logger.info(f"[Stage 4] Final organized tables saved: {refined_tables_path}")

        return organized_tables

    except Exception as e:
        logger.error(f"[Stage 4] Failed: {e}", exc_info=True)
        return ""
