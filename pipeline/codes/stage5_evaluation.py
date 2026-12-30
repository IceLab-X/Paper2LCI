"""
Stage 5: LCA Table Quality Evaluation

Generates a frozen paper flow list (used as a silver-standard reference for
Coverage scoring) then scores the LCI tables across 5 dimensions.
"""
import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional

from .utils import load_prompt_template, load_images_from_contexts, extract_json_from_text
from .llm_utils import get_llm_response
from .stage3_preliminary_tables import extract_images_with_context

logger = logging.getLogger(__name__)


# ==============================================================================
# Paper Flow List (used internally as Coverage reference)
# ==============================================================================

def _validate_flow_list(result: Dict) -> bool:
    """Validate that the flow list has the required structure."""
    if 'flows' not in result or not isinstance(result['flows'], list):
        logger.error("[Flow List] Missing or invalid 'flows' field")
        return False
    for idx, flow in enumerate(result['flows']):
        if not isinstance(flow, dict) or 'flow_name' not in flow or 'locator' not in flow:
            logger.error(f"[Flow List] flows[{idx}] missing required fields")
            return False
    logger.info(f"[Flow List] Validated: {len(result['flows'])} flows")
    return True


def _build_paper_flow_list(paper_md_path: str, config: dict, provider: str, model: str) -> Optional[Dict]:
    """Call the LLM to build a paper flow list from scratch."""
    try:
        with open(paper_md_path, 'r', encoding='utf-8') as f:
            paper_content = f.read()

        image_contexts = extract_images_with_context(paper_md_path)
        images, image_captions = load_images_from_contexts(image_contexts, "Flow List")

        prompt_text = load_prompt_template("build_paper_flow_list").replace('{paper_content}', paper_content)

        flow_list_config = config.get('flow_list', {})
        config_with_flow_list = dict(config)
        config_with_flow_list['flow_list'] = {
            'provider': provider,
            'model': model,
            'temperature': flow_list_config['temperature'],
            'top_p': flow_list_config['top_p'],
            'gemini_api_key': flow_list_config.get('gemini_api_key', ''),
            'openai_api_key': flow_list_config.get('openai_api_key', ''),
            'max_output_tokens': flow_list_config.get('max_output_tokens', 16384),
        }

        logger.info("[Flow List] Calling LLM...")
        output_text = get_llm_response(
            config=config_with_flow_list,
            prompt=prompt_text,
            images=images,
            image_captions=image_captions,
            task_type="flow_list",
        )

        if not output_text:
            logger.error("[Flow List] LLM returned no result")
            return None

        result = extract_json_from_text(output_text)
        if not result or not _validate_flow_list(result):
            logger.error("[Flow List] Invalid response structure")
            return None

        return result

    except Exception as e:
        logger.error(f"[Flow List] Generation failed: {e}", exc_info=True)
        return None


def _get_or_build_paper_flow_list(paper_md_path: str, output_dir: str, config: dict) -> Optional[Dict]:
    """Return the cached flow list for a paper, generating it via LLM if not present."""
    output_path = Path(output_dir)
    flow_list_config = config.get('flow_list', {})
    eval_config = config.get('evaluation', {})

    provider = flow_list_config.get('provider') or eval_config.get('provider', 'gemini')
    if provider == 'openai':
        model = flow_list_config.get('model') or eval_config.get('model') or config.get('openai', {}).get('model', 'gpt-4o')
    else:
        model = flow_list_config.get('model') or eval_config.get('model') or config.get('gemini', {}).get('model', 'gemini-2.5-pro')

    safe_model = model.replace('/', '_').replace(':', '_')
    cache_path = output_path / f"paper_flow_list_{provider}_{safe_model}.json"

    if cache_path.exists():
        logger.info(f"[Flow List] Loading cache: {cache_path}")
        try:
            with open(cache_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"[Flow List] Cache read failed: {e}, regenerating")

    logger.info(f"[Flow List] Generating (provider={provider}, model={model})")
    result = _build_paper_flow_list(paper_md_path, config, provider, model)

    if result:
        actual_count = len(result.get('flows', []))
        if result.get('total_flows') != actual_count:
            result['total_flows'] = actual_count
        result['metadata'] = {
            'provider': provider,
            'model': model,
            'paper_md_path': paper_md_path,
            'generated_at': datetime.now().isoformat(),
            'cache_path': str(cache_path),
        }
        output_path.mkdir(parents=True, exist_ok=True)
        try:
            with open(cache_path, 'w', encoding='utf-8') as f:
                json.dump(result, f, indent=2, ensure_ascii=False)
            logger.info(f"[Flow List] Saved: {cache_path}")
        except Exception as e:
            logger.error(f"[Flow List] Save failed: {e}")

    return result


# ==============================================================================
# Scoring helpers
# ==============================================================================

def compute_total_score(scores: Dict[str, float]) -> float:
    """Calculate total score (20-100): 4 × sum of five 1-5 dimension scores."""
    return float(4 * sum(float(scores.get(d, 0)) for d in
                         ('accuracy', 'coverage', 'consistency', 'traceability', 'groundedness')))


def validate_evaluation_result(result: Dict) -> bool:
    """Validate result structural integrity."""
    for key in ('scores', 'total', 'critique_list'):
        if key not in result:
            logger.error(f"Missing required field: {key}")
            return False

    scores = result['scores']
    for dim in ('groundedness', 'coverage', 'consistency', 'accuracy', 'traceability'):
        score = scores.get(dim)
        if score is None or not isinstance(score, (int, float)) or not (1 <= score <= 5):
            logger.error(f"Invalid score for dimension '{dim}': {score}")
            return False

    total = result['total']
    if not isinstance(total, (int, float)) or not (0 <= total <= 100):
        logger.error(f"Invalid total score: {total}")
        return False

    computed = compute_total_score(scores)
    if abs(float(total) - computed) > 0.6:
        result['total'] = computed
        logger.warning(f"Total score corrected: {float(total):.1f} → {computed:.1f}")

    if not isinstance(result['critique_list'], list):
        logger.error("critique_list must be an array")
        return False

    valid_dims = {'groundedness', 'coverage', 'consistency', 'accuracy', 'traceability'}
    for idx, critique in enumerate(result['critique_list']):
        for key in ('dimension', 'table_row_identifier', 'issue', 'paper_locator', 'suggested_fix'):
            if key not in critique:
                logger.error(f"critique_list[{idx}] missing field: {key}")
                return False
        if critique['dimension'] not in valid_dims:
            logger.error(f"critique_list[{idx}] invalid dimension: {critique['dimension']}")
            return False

    return True


def print_evaluation_summary(result: Dict):
    """Print evaluation summary to console."""
    print("\n" + "=" * 70)
    print("LCA Tables Evaluation Summary")
    print("=" * 70)

    scores = result['scores']
    total = float(result.get('total', compute_total_score(scores)))
    print(f"\nTotal Score: {total:.1f} / 100")
    print(f"\nDimension Scores:")

    for key, name in [
        ('groundedness', 'Groundedness'),
        ('coverage',     'Coverage'),
        ('consistency',  'Consistency'),
        ('accuracy',     'Accuracy'),
        ('traceability', 'Traceability'),
    ]:
        score = scores.get(key, 0)
        bar = "█" * int(score) + "░" * (5 - int(score))
        print(f"   {name:20s} [{bar}] {score}/5 → {score * 4:.1f}/20")

    print(f"\nCritiques Found: {len(result['critique_list'])} total")
    print("\n" + "=" * 70)


# ==============================================================================
# Main evaluation function
# ==============================================================================

def evaluate_lca_tables(
    tables_path: str,
    paper_md_path: str,
    config: dict,
    output_dir: str,
    tables_type: str = "refined"
) -> Optional[Dict]:
    """Evaluate LCA table quality (multimodal, 5-dimension scoring).

    Args:
        tables_path: Path to the tables .md file.
        paper_md_path: Path to paper.md.
        config: Global config dict.
        output_dir: Directory for writing evaluation JSON output.
        tables_type: Label for the table set ('refined', 'preliminary', 'primary').

    Returns:
        Evaluation result dict, or None on failure.
    """
    try:
        with open(tables_path, 'r', encoding='utf-8') as f:
            tables_content = f.read()
        with open(paper_md_path, 'r', encoding='utf-8') as f:
            paper_content = f.read()

        universal_standard_path = Path(__file__).parent.parent / "data" / "prompts" / "Universal LCA Taxonomy for LCI Extraction .md"
        with open(universal_standard_path, 'r', encoding='utf-8') as f:
            universal_standard = f.read()

        logger.info(f"[Stage 5] Evaluating {tables_type} tables ({len(tables_content)} chars)")

        image_contexts = extract_images_with_context(paper_md_path)
        images, image_captions = load_images_from_contexts(image_contexts, "Stage 5")

        # Build frozen flow list for Coverage scoring
        eval_config = config.get('evaluation', {})
        use_frozen_flow_list = eval_config.get('use_frozen_flow_list', True)
        paper_flow_list = None
        paper_flow_list_json = "null"

        if use_frozen_flow_list:
            logger.info("[Stage 5] Getting frozen paper flow list...")
            paper_flow_list = _get_or_build_paper_flow_list(paper_md_path, output_dir, config)
            if paper_flow_list:
                paper_flow_list_json = json.dumps(paper_flow_list, ensure_ascii=False, indent=2)
                logger.info(f"[Stage 5] Flow list: {len(paper_flow_list.get('flows', []))} flows")
            else:
                logger.warning("[Stage 5] Flow list unavailable, using null")

        prompt_text = (load_prompt_template("evaluate_lca_tables")
                       .replace('{taxonomy_text}', universal_standard)
                       .replace('{paper_content}', paper_content)
                       .replace('{candidate_tables_md}', tables_content)
                       .replace('{audit_output_mode}', eval_config.get('audit_output_mode', 'compact'))
                       .replace('{paper_flow_list_json}', paper_flow_list_json))

        logger.info(f"[Stage 5] Calling LLM ({len(images)} images)...")
        output_text = get_llm_response(
            config=config,
            prompt=prompt_text,
            images=images,
            image_captions=image_captions,
            task_type="evaluation",
        )

        if not output_text:
            logger.error("[Stage 5] LLM returned no result")
            return None

        result = extract_json_from_text(output_text)
        if not result:
            logger.error("[Stage 5] Cannot parse JSON response")
            debug_file = Path(output_dir) / f"debug_raw_response_{tables_type}.txt"
            try:
                debug_file.write_text(output_text, encoding='utf-8')
                logger.error(f"Raw response saved: {debug_file}")
            except Exception:
                pass
            return None

        if not validate_evaluation_result(result):
            logger.error("[Stage 5] Invalid evaluation result structure")
            return None

        # Strip internal severity fields
        for critique in result.get('critique_list', []):
            if isinstance(critique, dict):
                critique.pop('severity_level', None)
                critique.pop('severity', None)

        # Determine model name for filename
        provider = eval_config.get('provider', 'gemini')
        model_name = (eval_config.get('model') or
                      (config.get('openai', {}).get('model') if provider == 'openai'
                       else config.get('gemini', {}).get('model', 'gemini')))
        safe_model = model_name.replace('/', '_').replace(':', '_')

        result['metadata'] = {
            'paper_name': Path(output_dir).name,
            'tables_type': tables_type,
            'tables_path': tables_path,
            'paper_md_path': paper_md_path,
            'model': model_name,
            'prompt_length': len(prompt_text),
            'response_length': len(output_text),
            'images_count': len(image_contexts),
            'use_frozen_flow_list': use_frozen_flow_list,
            'paper_flow_list_count': len(paper_flow_list.get('flows', [])) if paper_flow_list else 0,
        }

        output_file = Path(output_dir) / f"evaluation_{tables_type}_{safe_model}.json"
        with open(output_file, 'w', encoding='utf-8') as f:
            json.dump(result, f, indent=2, ensure_ascii=False)
        logger.info(f"[Stage 5] Result saved: {output_file}")

        try:
            print_evaluation_summary(result)
        except Exception as e:
            logger.warning(f"[Stage 5] Print summary failed: {e}")

        return result

    except Exception as e:
        logger.error(f"[Stage 5] Evaluation failed: {e}", exc_info=True)
        return None
