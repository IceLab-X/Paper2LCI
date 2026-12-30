import os
import logging
from .utils import load_prompt_template, load_text
from .llm_utils import get_llm_response

logger = logging.getLogger(__name__)

def extract_source_tables(paper_md_path: str, config: dict, output_dir: str = None) -> str:
    """Stage 1: extract all raw source tables from the paper markdown (HTML format)."""
    
    if not os.path.exists(paper_md_path):
        logger.error(f"File not found: {paper_md_path}")
        raise FileNotFoundError(f"Paper markdown file not found: {paper_md_path}")

    paper_content = load_text(paper_md_path)
    prompt_template = load_prompt_template("extract_source_tables")
    full_prompt = prompt_template.replace("{paper_content}", paper_content)

    logger.info("[Stage 1] Extracting source tables...")
    
    try:
        full_response = get_llm_response(
            config=config,
            prompt=full_prompt,
            task_type="extraction",
        )
        
        if not full_response or not full_response.strip():
            logger.warning("Source tables not found")
            return ""
        
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
            tables_path = os.path.join(output_dir, "source_tables.md")
            
            with open(tables_path, 'w', encoding='utf-8') as f:
                f.write(full_response)
            
            logger.info(f"[Stage 1] Source tables saved to: {tables_path}")
        
        return full_response
        
    except Exception as e:
        logger.error(f"[Stage 1] API call failed: {e}")
        return ""
