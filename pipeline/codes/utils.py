import json
import re
import logging
import yaml
from pathlib import Path
from typing import Dict, List, Optional, Tuple

try:
    from PIL import Image
except ImportError:
    Image = None

logger = logging.getLogger(__name__)

_FIG_SEARCH = re.compile(r'(?:Figure|Fig\.?|Fg\.?|ig)\s*(\d+)', re.IGNORECASE)
_FIG_SUB = re.compile(r'^\s*(?:Figure|Fig\.?|Fg\.?|ig)\s*\d+[:\.\s]*', re.IGNORECASE)


def load_config(config_path: str = None) -> dict:
    """Load config.yaml. Defaults to PROJECT_ROOT/config.yaml when path is omitted."""
    if config_path is None:
        project_root = Path(__file__).parent.parent
        config_path = project_root / "config.yaml"
    with open(config_path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f)


def load_prompt_template(prompt_name: str) -> str:
    """Load a prompt template from data/prompts/. Tries .md then .txt extension."""
    project_root = Path(__file__).parent.parent
    prompt_path_md = project_root / "data" / "prompts" / f"{prompt_name}.md"
    if prompt_path_md.exists():
        with open(prompt_path_md, 'r', encoding='utf-8') as f:
            return f.read()
    prompt_path_txt = project_root / "data" / "prompts" / f"{prompt_name}.txt"
    if prompt_path_txt.exists():
        with open(prompt_path_txt, 'r', encoding='utf-8') as f:
            return f.read()
    raise FileNotFoundError(f"Prompt template not found: {prompt_name}.md or {prompt_name}.txt in data/prompts/")


def load_text(file_path: str) -> str:
    with open(file_path, 'r', encoding='utf-8') as f:
        return f.read()


def load_images_from_contexts(image_contexts: list, stage_label: str = "") -> Tuple[List, List[str]]:
    """Load PIL images from the context list returned by extract_images_with_context.

    Returns:
        Tuple of (images, image_captions).
    """
    images = []
    image_captions = []
    prefix = f"[{stage_label}] " if stage_label else ""
    for idx, img_ctx in enumerate(image_contexts, 1):
        try:
            img = Image.open(img_ctx['full_path'])
            images.append(img)
            raw_caption = img_ctx['caption']
            m = _FIG_SEARCH.search(raw_caption)
            if m:
                fig_num = m.group(1)
                clean = _FIG_SUB.sub('', raw_caption).strip()
                image_captions.append(f"Figure {fig_num}: {clean}")
                logger.info(f"{prefix}[OK] Loaded image (Fig. {fig_num}): {clean[:50]}...")
            else:
                image_captions.append(f"Figure {idx}: {raw_caption}".strip())
                logger.info(f"{prefix}[OK] Loaded image {idx}: {raw_caption[:50]}...")
        except Exception as e:
            logger.warning(f"{prefix}[WARN] Failed to load image {idx}: {e}")
    return images, image_captions


def _preprocess_json_text(json_text: str) -> str:
    """Repair common JSON formatting issues produced by LLMs."""
    def eval_total(match):
        try:
            expr = match.group(1).strip().rstrip(',')
            if all(c in '0123456789+-*/ ()' for c in expr):
                result = eval(expr)
                return f'"total": {result}'
        except:
            pass
        return match.group(0)

    json_text = re.sub(r'"total"\s*:\s*([0-9+\-*/ ()]+),?', eval_total, json_text)

    scores_matches = list(re.finditer(r'"scores"\s*:\s*\{[^}]*\}', json_text))
    total_matches = list(re.finditer(r'"total"\s*:\s*\d+\.?\d*', json_text))

    if len(scores_matches) > 1:
        for match in reversed(scores_matches[1:]):
            json_text = json_text[:match.start()] + json_text[match.end():]
    if len(total_matches) > 1:
        for match in reversed(total_matches[1:]):
            start = match.start()
            while start > 0 and json_text[start-1] in ', \n\t':
                start -= 1
            json_text = json_text[:start] + json_text[match.end():]

    result = []
    in_string = False
    escape_next = False
    i = 0
    while i < len(json_text):
        char = json_text[i]
        if escape_next:
            result.append(char)
            escape_next = False
            i += 1
            continue
        if char == '\\':
            result.append(char)
            escape_next = True
            i += 1
            continue
        if char == '"':
            result.append(char)
            in_string = not in_string
            i += 1
            continue
        if in_string:
            if char == '\n':
                result.append('\\n')
            elif char == '\r':
                result.append('\\r')
            elif char == '\t':
                result.append('\\t')
            else:
                result.append(char)
        else:
            result.append(char)
        i += 1

    processed = ''.join(result)
    processed = re.sub(r',(\s*[}\]])', r'\1', processed)
    processed = re.sub(r':\s*,', r': "",', processed)
    processed = re.sub(r':\s*null\s*,', r': "",', processed)
    return processed


def extract_json_from_text(text: str) -> Optional[Dict]:
    """Extract a JSON object from raw LLM output, including truncated responses.

    Attempts extraction in order: ```json block, plain ``` block, first-to-last
    brace, direct parse, then truncation repair.
    """
    first_brace = text.find('{')

    # 1. ```json ... ```
    match = re.search(r'```json\s*\n(.*?)\n```', text, re.DOTALL)
    if match:
        json_text = match.group(1)
        try:
            return json.loads(json_text)
        except json.JSONDecodeError:
            try:
                return json.loads(_preprocess_json_text(json_text))
            except json.JSONDecodeError:
                pass

    # 2. ``` { ... } ```
    match = re.search(r'```\s*\n(\{.*?\})\n```', text, re.DOTALL)
    if match:
        json_text = match.group(1)
        try:
            return json.loads(json_text)
        except json.JSONDecodeError:
            try:
                return json.loads(_preprocess_json_text(json_text))
            except json.JSONDecodeError:
                pass

    # 3. From first { to last }
    last_brace = text.rfind('}')
    if first_brace != -1 and last_brace != -1 and first_brace < last_brace:
        json_text = text[first_brace:last_brace+1]
        try:
            return json.loads(json_text)
        except json.JSONDecodeError:
            try:
                return json.loads(_preprocess_json_text(json_text))
            except json.JSONDecodeError:
                pass

    # 4. Direct parse
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        try:
            return json.loads(_preprocess_json_text(text))
        except json.JSONDecodeError:
            pass

    # 5. Fix truncated JSON
    if first_brace != -1:
        preprocessed = _preprocess_json_text(text[first_brace:])
        for suffix in ['}', ']}', '"]}', '"}]}', '"}]}']:
            try:
                return json.loads(preprocessed + suffix)
            except json.JSONDecodeError:
                pass
        try:
            if '"critique_list"' in preprocessed:
                pattern = r'"critique_list"\s*:\s*\[.*?\}(?=\s*[,\]])'
                last_complete = None
                for m in re.finditer(pattern, preprocessed, re.DOTALL):
                    last_complete = m.end()
                if last_complete:
                    return json.loads(preprocessed[:last_complete] + ']}')
        except (json.JSONDecodeError, Exception):
            pass

    return None


