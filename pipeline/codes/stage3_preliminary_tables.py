import os
import logging
import re
from pathlib import Path

from .utils import load_prompt_template, load_images_from_contexts
from .llm_utils import get_llm_response

logger = logging.getLogger(__name__)

def extract_images_with_context(paper_md_path: str) -> list:
    """
    Extract Fig. image references with their captions from paper.md.

    Groups consecutive images under the same caption (sub-figures), and
    tolerates common OCR errors in caption text (e.g. "ig3" for "Fig.3").
    Caption search is bidirectional; the closest match within 800 chars wins,
    with preference for captions that follow the image group.
    """
    with open(paper_md_path, 'r', encoding='utf-8') as f:
        content = f.read()


    pattern_img = r'!\[\]\((parsed_mineru/images/[^)]+)\)'
    # Tolerates missing/mangled prefix: "ig3" (no F), "Fig3" (no dot), "Fg.3"
    pattern_caption = r'((?:Figure|Fig\.?|Fg\.?|ig)\s*\d+[^\n]{0,150}|Figure\s*\d+[^\n]{0,150})'

    img_matches = list(re.finditer(pattern_img, content))

    caption_matches = []
    for match in re.finditer(pattern_caption, content, re.IGNORECASE):
        caption = match.group(1).strip()
        # Exclude genuine table captions; keep Figure captions that mention a table in their text
        if not re.match(r'^\s*(?:Table)\s*\d+', caption, re.IGNORECASE):
            caption_matches.append({
                'caption': caption,
                'start': match.start(),
                'end': match.end()
            })
    image_groups = []
    current_group = []

    for img_match in img_matches:
        if not current_group:
            current_group.append(img_match)
        else:
            prev_img = current_group[-1]
            distance = img_match.start() - prev_img.end()
            intervening = content[prev_img.end():img_match.start()].strip()
            if distance < 100 and len(intervening) < 20:
                current_group.append(img_match)
            else:
                image_groups.append(current_group)
                current_group = [img_match]

    if current_group:
        image_groups.append(current_group)

    image_contexts = []
    paper_dir = Path(paper_md_path).parent

    for group in image_groups:
        first_img = group[0]
        last_img = group[-1]
        
        img_start = first_img.start()
        img_end = last_img.end()
        
        best_caption = None
        min_dist = float('inf')

        # Forward search: caption after the image group (preferred — captions usually follow)
        for cap in caption_matches:
            if cap['start'] > img_end:
                if cap['start'] - img_end > 800:  # hard limit to avoid cross-page matches
                    continue
                clean_text = re.sub(pattern_img, '', content[img_end:cap['start']]).strip()
                if len(clean_text) < 500:
                    best_caption = cap['caption']
                    min_dist = cap['start'] - img_end
                    break

        # Backward search: caption before the image group
        backward_caption = None
        backward_dist = float('inf')
        for cap in reversed(caption_matches):
            if cap['end'] < img_start:
                if img_start - cap['end'] > 800:
                    continue
                clean_text = re.sub(pattern_img, '', content[cap['end']:img_start]).strip()
                if len(clean_text) < 500:
                    backward_caption = cap['caption']
                    backward_dist = img_start - cap['end']
                    break

        # Prefer forward caption; use backward only when it's much closer
        if best_caption and backward_caption:
            if backward_dist < 50 and min_dist > 200:
                best_caption = backward_caption
        elif backward_caption and not best_caption:
            best_caption = backward_caption

        if best_caption:
            for img_match in group:
                img_rel_path = img_match.group(1)
                full_path = paper_dir / img_rel_path
                
                if full_path.exists():
                    image_contexts.append({
                        'path': img_rel_path,
                        'caption': best_caption,
                        'full_path': str(full_path)
                    })
    
    return image_contexts


def extract_preliminary_tables(primary_tables_md_path: str, paper_md_path: str, config: dict, output_dir: str = None) -> str:
    """
    Stage 3: Preliminary Tables Extraction (Augmented LCI Draft)
    Generate Preliminary Tables from Primary Tables and full paper text - enhance base tables with full text, draft pending review
    """
    
    # 1. Verify file existence
    if not os.path.exists(primary_tables_md_path):
        logger.error(f"File not found: {primary_tables_md_path}")
        return ""
    
    if not os.path.exists(paper_md_path):
        logger.error(f"File not found: {paper_md_path}")
        return ""
    
    logger.info(f"[Stage 3] Starting to generate Preliminary Tables")
    logger.info(f"[Stage 3] Primary Tables: {primary_tables_md_path}")
    logger.info(f"[Stage 3] Full paper: {paper_md_path}")

    try:
        # 2. Read Primary Tables content
        with open(primary_tables_md_path, 'r', encoding='utf-8') as f:
            primary_tables_content = f.read()

        # 3. Read full paper content
        with open(paper_md_path, 'r', encoding='utf-8') as f:
            paper_content = f.read()

        # 4. Extract images from paper (only Fig. types)
        logger.info("[Stage 3] Extracting paper images...")
        image_contexts = extract_images_with_context(paper_md_path)
        logger.info(f"[Stage 3] Found {len(image_contexts)} images (excluding table images)")

        # 5. Load extract_preliminary_tables prompt
        logger.info("[Stage 3] Loading prompt template...")
        prompt_template = load_prompt_template("extract_preliminary_tables")
        
        # Load the Module Taxonomy content
        taxonomy_content = load_prompt_template("Universal LCA Taxonomy for LCI Extraction ")
        
        # 6. Prepare image list and captions
        images, image_captions = load_images_from_contexts(image_contexts, "Stage 3")
        
        # Replace placeholders
        prompt_text = prompt_template.replace("{taxonomy_text}", taxonomy_content)
        prompt_text = prompt_text.replace("{primary_tables_content}", primary_tables_content)
        prompt_text = prompt_text.replace("{paper_content}", paper_content)

        # 7. Call LLM API
        logger.info(f"[Stage 3] Multimodal input: Text + {len(images)} images")
        logger.info(f"[Stage 3] Image details: {image_captions if image_captions else 'No images'}")
        logger.info("[Stage 3] Calling LLM API...")
        logger.info("="*70)
        
        full_response = get_llm_response(
            config=config,
            prompt=prompt_text,
            images=images if images else None,
            image_captions=image_captions if image_captions else None,
            task_type="extraction",
        )
        
        if not full_response or not full_response.strip():
            logger.warning("Preliminary Tables not generated")
            return ""

        # 8. Save results
        if output_dir:
            os.makedirs(output_dir, exist_ok=True)
            preliminary_path = os.path.join(output_dir, "preliminary_tables.md")

            with open(preliminary_path, 'w', encoding='utf-8') as f:
                f.write(full_response)

            logger.info(f"[Stage 3] Preliminary Tables saved to: {preliminary_path}")

        return full_response

    except Exception as e:
        logger.error(f"[Stage 3] API call failed: {e}")
        return ""

