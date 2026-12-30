import os
import logging
from .utils import load_prompt_template, load_text
from .llm_utils import get_llm_response

logger = logging.getLogger(__name__)

def extract_primary_tables(source_tables_md_path: str, config: dict, output_dir: str = None) -> str:
    """Stage 2: generate primary LCI tables from source tables only (no full-text context)."""

    if not os.path.exists(source_tables_md_path):
        logger.error(f"File not found: {source_tables_md_path}")
        raise FileNotFoundError(f"Source tables file not found: {source_tables_md_path}")

    source_tables_content = load_text(source_tables_md_path)
    taxonomy_content = load_prompt_template("Universal LCA Taxonomy for LCI Extraction ")
    prompt_template = load_prompt_template("extract_primary_tables")
    full_prompt = prompt_template.replace("{taxonomy_text}", taxonomy_content)
    full_prompt = full_prompt.replace("{source_tables}", source_tables_content)

    logger.info("[Stage 2] Generating Primary Tables...")

    try:
        full_response = get_llm_response(
            config=config,
            prompt=full_prompt,
            task_type="extraction",
        )

        if not full_response or not full_response.strip():
            logger.warning("Primary Tables not generated")
            return ""

        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
            primary_path = os.path.join(output_dir, "primary_tables.md")

            with open(primary_path, 'w', encoding='utf-8') as f:
                f.write(full_response)

            logger.info(f"[Stage 2] Primary Tables saved to: {primary_path}")

        return full_response

    except Exception as e:
        logger.error(f"[Stage 2] API call failed: {e}")
        return ""
