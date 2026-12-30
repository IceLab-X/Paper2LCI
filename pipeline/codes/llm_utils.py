import os
import base64
import io
import logging
import time
import httpx
from typing import List, Optional, Dict, Any
from PIL import Image

# Support both the new google-genai SDK (Vertex AI) and the legacy google-generativeai SDK
try:
    from google import genai
    HAS_NEW_GENAI = True
except ImportError:
    HAS_NEW_GENAI = False
try:
    import google.generativeai as genai_legacy
    HAS_LEGACY_GENAI = True
except ImportError:
    genai_legacy = None
    HAS_LEGACY_GENAI = False

# Optional import — avoid requiring openai when only Gemini is used
try:
    from openai import OpenAI
    HAS_OPENAI = True
except ImportError:
    OpenAI = None
    HAS_OPENAI = False

logger = logging.getLogger(__name__)

def encode_image_to_base64(image: Image.Image) -> str:
    """Convert a PIL Image to a base64-encoded JPEG string."""
    buffered = io.BytesIO()
    if image.mode != 'RGB':
        image = image.convert('RGB')
    image.save(buffered, format="JPEG") # Use JPEG to reduce file size
    return base64.b64encode(buffered.getvalue()).decode('utf-8')

def get_llm_response(
    config: Dict[str, Any],
    prompt: str,
    images: Optional[List[Image.Image]] = None,
    image_captions: Optional[List[str]] = None,
    task_type: str = "evaluation",
    stage_name: Optional[str] = None,
) -> Optional[str]:
    """Unified LLM call interface — dispatches to Gemini, OpenAI, or OpenRouter.

    Args:
        config: Global config dict (loaded from config.yaml).
        prompt: Text prompt.
        images: Optional list of PIL Images for multimodal input.
        image_captions: Captions paired with each image.
        task_type: Key used to look up task-specific settings in config (e.g. 'evaluation').

    Returns:
        Generated text, or None on failure.
    """
    task_config = config.get(task_type, {})
    provider = task_config.get('provider', 'gemini')

    logger.info(f"LLM Request: Provider={provider}, Task={task_type}")

    if provider == 'gemini':
        return _call_gemini(config, task_config, prompt, images, image_captions, stage_name or task_type)
    elif provider == 'openai':
        return _call_openai(config, task_config, prompt, images, image_captions, stage_name=stage_name or task_type)
    elif provider == 'openrouter':
        return _call_openrouter(config, task_config, prompt, images, image_captions, stage_name or task_type)
    else:
        logger.error(f"Unsupported provider: {provider}")
        return None

def _call_gemini(config, task_config, prompt, images, image_captions, stage_name="extraction") -> Optional[str]:
    try:
        # 0. Determine authentication mode
        gemini_config = config.get('gemini', {})
        auth_mode = gemini_config.get('auth_mode', 'api_key')

        logger.info(f"[Gemini] Auth mode: {auth_mode}")

        if auth_mode == 'vertex_ai':
            return _call_gemini_vertex_ai(config, task_config, prompt, images, image_captions, stage_name)
        else:
            return _call_gemini_api_key(config, task_config, prompt, images, image_captions, stage_name)
            
    except Exception as e:
        logger.error(f"Gemini API call failed: {e}", exc_info=True)
        return None


def _call_gemini_api_key(config, task_config, prompt, images, image_captions, **_) -> Optional[str]:
    """Call Gemini using API Key mode (google-generativeai)"""
    try:
        if not HAS_LEGACY_GENAI or genai_legacy is None:
            logger.error("API Key mode requires google-generativeai: pip install google-generativeai")
            return None

        api_key = task_config.get('gemini_api_key') or config.get('gemini', {}).get('api_key') or os.environ.get("GEMINI_API_KEY")
        if not api_key:
            logger.error("GEMINI_API_KEY not found")
            return None

        genai_legacy.configure(api_key=api_key)
        model_name = task_config.get('model') or config.get('gemini', {}).get('model', 'gemini-3-pro-preview')
        content_parts = [prompt]
        
        if images:
            logger.info(f"[Gemini] Adding {len(images)} images to request")
            for idx, img in enumerate(images):
                caption = image_captions[idx] if image_captions and idx < len(image_captions) else f"Figure {idx+1}"
                content_parts.append(f"\n\n--- {caption} ---\n")
                content_parts.append(img)
                logger.info(f"[Gemini]   {caption}")
        else:
            logger.info("[Gemini] No images provided in request")
        
        generation_config = {
            'temperature': task_config['temperature'],
            'top_p': task_config['top_p'],
            'top_k': task_config.get('top_k', 40),
            'max_output_tokens': task_config.get('max_output_tokens', 8192),
        }
        
        timeout_seconds = task_config.get('timeout', config.get('mineru', {}).get('timeout', 120))
        logger.info(f"Calling Gemini model: {model_name}")
        model = genai_legacy.GenerativeModel(model_name)
        
        def _stream_once(m: Any) -> str:
            full_text_local = ""
            print("Gemini Response: ", end="", flush=True)
            response_local = m.generate_content(
                content_parts,
                generation_config=generation_config,
                stream=True,
                request_options={"timeout": timeout_seconds}
            )
            for chunk in response_local:
                try:
                    if getattr(chunk, "text", None):
                        print(chunk.text, end="", flush=True)
                        full_text_local += chunk.text
                except Exception:
                    pass
            print()
            return full_text_local.strip()

        full_text = _stream_once(model)

        # No automatic model fallback; return None on empty response
        if not full_text:
            logger.warning(f"Gemini Model {model_name} returned no text")
            return None
        
        return full_text
        
    except Exception as e:
        logger.error(f"Gemini API Key call failed: {e}", exc_info=True)
        return None


def _call_gemini_vertex_ai(config, task_config, prompt, images, image_captions, **_) -> Optional[str]:
    """Call Gemini using Vertex AI mode (google-genai)"""
    try:
        if not HAS_NEW_GENAI:
            logger.error("Vertex AI mode requires google-genai: pip install google-genai")
            return None
        
        vertex_ai_config = config.get('gemini', {}).get('vertex_ai', {})
        project_id = vertex_ai_config.get('project_id') or os.environ.get('GOOGLE_CLOUD_PROJECT')
        location = vertex_ai_config.get('location') or os.environ.get('GOOGLE_CLOUD_LOCATION')
        
        os.environ['GOOGLE_GENAI_USE_VERTEXAI'] = 'True'
        if project_id:
            os.environ['GOOGLE_CLOUD_PROJECT'] = project_id
        if location:
            os.environ['GOOGLE_CLOUD_LOCATION'] = location
        
        if not os.environ.get('GOOGLE_CLOUD_PROJECT'):
            logger.error("Vertex AI mode requires GOOGLE_CLOUD_PROJECT environment variable")
            return None
        if not os.environ.get('GOOGLE_CLOUD_LOCATION'):
            logger.error("Vertex AI mode requires GOOGLE_CLOUD_LOCATION environment variable")
            return None
        
        logger.info(f"[Gemini Vertex AI] Project: {os.environ['GOOGLE_CLOUD_PROJECT']}, Location: {os.environ['GOOGLE_CLOUD_LOCATION']}")
        
        model_name = task_config.get('model') or config.get('gemini', {}).get('model', 'gemini-2.5-pro')

        # Fallback list comes only from explicit config — no hardcoded defaults
        fallback_models = (
            task_config.get('fallback_models')
            or config.get('gemini', {}).get('vertex_ai', {}).get('fallback_models')
            or config.get('gemini', {}).get('fallback_models')
            or []
        )
        if isinstance(fallback_models, str):
            fallback_models = [fallback_models]

        models_to_try = [model_name] + [m for m in fallback_models if m and m != model_name]
        
        content_parts = [prompt]

        if images:
            logger.info(f"[Gemini Vertex AI] Adding {len(images)} images to request")
            for idx, img in enumerate(images):
                caption = image_captions[idx] if image_captions and idx < len(image_captions) else f"Figure {idx+1}"
                content_parts.append(f"\n\n--- {caption} ---\n")
                content_parts.append(img)  # PIL Image objects can be passed directly
                logger.info(f"[Gemini Vertex AI]   {caption}")
        else:
            logger.info("[Gemini Vertex AI] No images provided in request")
        
        generation_config = genai.types.GenerateContentConfig(
            temperature=task_config['temperature'],
            top_p=task_config['top_p'],
            top_k=task_config.get('top_k', 40),
            max_output_tokens=task_config.get('max_output_tokens', 8192),
        )
        
        client = genai.Client()
        full_text = ""
        print("Gemini Response: ", end="", flush=True)

        max_retries = 3
        retry_delay = 5

        last_error: Optional[Exception] = None
        for candidate_model in models_to_try:
            logger.info(f"Calling Gemini Vertex AI model: {candidate_model}")

            for attempt in range(max_retries):
                try:
                    response = client.models.generate_content(
                        model=candidate_model,
                        contents=content_parts,
                        config=generation_config,
                    )

                    if hasattr(response, 'text') and response.text:
                        full_text = response.text
                        print(full_text[:200] + ("..." if len(full_text) > 200 else ""))
                        print()

                        return full_text.strip()

                    logger.warning(f"Model {candidate_model} returned empty content")
                    break

                except Exception as api_error:
                    last_error = api_error
                    error_str = str(api_error)

                    # 404: model not available on this project/region
                    if '404' in error_str or 'NOT_FOUND' in error_str or 'was not found' in error_str:
                        logger.warning(f"Vertex AI model unavailable: {candidate_model}")
                        break

                    # 429: rate-limited — exponential back-off
                    if '429' in error_str or 'RESOURCE_EXHAUSTED' in error_str:
                        if attempt < max_retries - 1:
                            wait_time = retry_delay * (2 ** attempt)
                            logger.warning(f"Rate limited (429), retrying in {wait_time}s")
                            time.sleep(wait_time)
                            continue
                        logger.error(f"Max retries reached for: {candidate_model}")
                        break

                    # Network error: retry with back-off
                    network_errors = ['disconnected', 'timeout', 'connection', 'RemoteProtocolError', 'ConnectionError', 'reset']
                    is_network_error = any(err.lower() in error_str.lower() for err in network_errors)
                    if is_network_error:
                        if attempt < max_retries - 1:
                            wait_time = retry_delay * (2 ** attempt)
                            logger.warning(f"Network error, retrying in {wait_time}s")
                            time.sleep(wait_time)
                            continue
                        logger.error(f"Network error max retries reached: {candidate_model}")
                        break

                    raise

        if last_error is not None:
            logger.error("Gemini Vertex AI call failed after fallbacks", exc_info=True)
        else:
            logger.error("Gemini Vertex AI call failed: unknown error")
        return None
        
    except Exception as e:
        logger.error(f"Gemini Vertex AI call failed: {e}", exc_info=True)
        return None


def _call_openrouter(config, task_config, prompt, images, image_captions, stage_name="extraction") -> Optional[str]:
    """Call a model via OpenRouter (OpenAI-compatible API), used as a Vertex AI fallback."""
    try:
        if not HAS_OPENAI:
            logger.error("OpenRouter requires openai: pip install openai")
            return None

        or_config = config.get('openrouter', {})
        api_key = (
            task_config.get('openrouter_api_key')
            or or_config.get('api_key')
            or os.environ.get("OPENROUTER_API_KEY", "")
        ).strip()
        if not api_key:
            logger.error("OpenRouter API Key not configured, please fill in config.yaml under openrouter.api_key")
            return None

        base_url = or_config.get('base_url', 'https://openrouter.ai/api/v1')
        model_name = or_config.get('model', 'google/gemini-2.5-pro')
        temperature = task_config.get('temperature', or_config.get('temperature', 0))
        top_p = task_config.get('top_p', or_config.get('top_p', 1.0))
        max_tokens = task_config.get('max_output_tokens', or_config.get('max_output_tokens', 65536))

        client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=httpx.Timeout(900.0, connect=60.0),
            max_retries=0,  # manual retry loop below
        )

        # Build messages (multimodal: text + image)
        user_content: List[Dict[str, Any]] = [{"type": "text", "text": prompt}]
        if images:
            logger.info(f"[OpenRouter] Adding {len(images)} images to request")
            for idx, img in enumerate(images):
                caption = image_captions[idx] if image_captions and idx < len(image_captions) else f"Figure {idx+1}"
                user_content.append({"type": "text", "text": f"\n\n--- {caption} ---\n"})
                b64 = encode_image_to_base64(img)
                user_content.append({
                    "type": "image_url",
                    "image_url": {"url": f"data:image/jpeg;base64,{b64}"}
                })
                logger.info(f"[OpenRouter]   {caption}")
        else:
            logger.info("[OpenRouter] No images provided in request")

        messages = [{"role": "user", "content": user_content}]
        api_params: Dict[str, Any] = {
            "model": model_name,
            "messages": messages,
            "temperature": temperature,
            "top_p": top_p,
            "max_tokens": max_tokens,
            "extra_body": {"include_reasoning": False},
        }

        logger.info(f"Calling OpenRouter model: {model_name}")

        max_retries = 8
        for attempt in range(max_retries):
            try:
                resp = client.chat.completions.create(**api_params)

                # HTTP 200 but choices empty (safety filter/model internal error)
                if not resp.choices:
                    err_detail = getattr(resp, 'error', None) or getattr(resp, 'message', None) or str(resp)
                    logger.warning(
                        f"[OpenRouter] returned choices=None, possibly triggered safety filter or model error "
                        f"(attempt={attempt+1}/{max_retries}): {err_detail}"
                    )
                    if attempt < max_retries - 1:
                        time.sleep(5)
                        continue
                    return None

                msg = resp.choices[0].message
                text = msg.content

                # content can be None when thinking is separated into the reasoning field
                if not text:
                    reasoning = getattr(msg, 'reasoning', None) or getattr(msg, 'reasoning_content', None)
                    finish_reason = resp.choices[0].finish_reason
                    logger.warning(
                        f"[OpenRouter] Model {model_name} returned empty content "
                        f"(finish_reason={finish_reason}, "
                        f"has_reasoning={'yes' if reasoning else 'no'}, "
                        f"attempt={attempt+1}/{max_retries})"
                    )
                    if attempt < max_retries - 1:
                        time.sleep(5)
                        continue
                    return None

                return text.strip()

            except Exception as e:
                err = str(e)
                if '429' in err or 'rate' in err.lower() or 'RESOURCE_EXHAUSTED' in err:
                    wait = min(30 * (2 ** attempt), 120)
                    logger.warning(f"[OpenRouter] 429 Rate limit, retrying in {wait}s (attempt {attempt+1}/{max_retries})")
                    time.sleep(wait)
                elif 'Expecting value' in err or 'JSONDecodeError' in type(e).__name__ or 'json' in err.lower():
                    # OpenRouter returned a malformed/non-JSON response body — transient, retry
                    wait = min(10 * (2 ** attempt), 60)
                    logger.warning(f"[OpenRouter] Malformed response (JSON parse error), retrying in {wait}s (attempt {attempt+1}/{max_retries})")
                    time.sleep(wait)
                elif any(kw in err.lower() for kw in ('connection', 'remoteprotocol', 'incomplete', 'peer closed', 'timeout')):
                    wait = min(15 * (2 ** attempt), 120)
                    logger.warning(f"[OpenRouter] Connection error, retrying in {wait}s (attempt {attempt+1}/{max_retries}): {e}")
                    time.sleep(wait)
                else:
                    logger.error(f"[OpenRouter] Call failed: {e}", exc_info=True)
                    return None

        logger.error(f"[OpenRouter] Max retries reached: {model_name}")
        return None

    except Exception as e:
        logger.error(f"OpenRouter call failed: {e}", exc_info=True)
        return None


def _call_openai(config, task_config, prompt, images, image_captions, stage_name="evaluation") -> Optional[str]:
    try:
        openai_config = config.get('openai', {})
        api_key = task_config.get('openai_api_key') or openai_config.get('api_key') or os.environ.get("OPENAI_API_KEY")
        base_url = openai_config.get('base_url', "https://api.openai.com/v1")
        
        if not api_key:
            logger.error("OPENAI_API_KEY not found")
            return None
            
        client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=httpx.Timeout(600.0, connect=60.0),  # Read timeout 600s, connect timeout 60s
            max_retries=2,  # SDK internal retries (3 attempts total)
        )
        
        model_name = task_config.get('model')
        if not model_name or 'gemini' in model_name.lower():
            model_name = openai_config.get('model', 'gpt-4o')

        supported_stages = ["evaluation", "flow_list"]
        supported_models = ['gpt-4o', 'gpt-4o-2024-08-06', 'gpt-4o-mini', 'gpt-5.1', 'gpt-5.2', 'gpt-5-2.1', 'gpt-4.5', 'gpt-5.0']
        use_structured_output = (
            stage_name in supported_stages and
            task_config.get('use_structured_output', False) and
            model_name in supported_models
        )

        if use_structured_output:
            logger.info("[OpenAI] Using Structured Outputs for guaranteed JSON format")
        
        messages = []
        user_content = [{"type": "text", "text": prompt}]
        
        if images:
            logger.info(f"[OpenAI] Adding {len(images)} images to request")
            for idx, img in enumerate(images):
                caption = image_captions[idx] if image_captions and idx < len(image_captions) else f"Figure {idx+1}"
                base64_image = encode_image_to_base64(img)
                
                user_content.append({
                    "type": "text", 
                    "text": f"\n\n--- {caption} ---\n"
                })
                user_content.append({
                    "type": "image_url",
                    "image_url": {
                        "url": f"data:image/jpeg;base64,{base64_image}"
                    }
                })
                logger.info(f"[OpenAI]   {caption} ({len(base64_image)} bytes base64)")
        else:
            logger.info("[OpenAI] No images provided in request")
        
        messages.append({"role": "user", "content": user_content})

        logger.info(f"Calling OpenAI model: {model_name}")
        max_tokens = task_config.get('max_output_tokens', openai_config.get('max_tokens', 4096))
        
        if "gpt-4o" in model_name and max_tokens > 16384:
            logger.warning(f"Max tokens {max_tokens} is too large for {model_name}. Capping at 16384.")
            max_tokens = 16384
        
        # Newer models require max_completion_tokens instead of max_tokens
        new_models = ['o1', 'o3', 'gpt-4.1', 'gpt-4.5', 'gpt-5']
        use_new_param = any(model_name.lower().startswith(new_model) for new_model in new_models)
        
        temperature = task_config.get('temperature') or openai_config['temperature']
        top_p = task_config.get('top_p') or openai_config['top_p']
        
        # Prepare API call parameters
        api_params = {
            "model": model_name,
            "messages": messages,
            "temperature": temperature,
            "top_p": top_p
        }
        
        if use_structured_output:
            from .evaluation_schema import EVALUATION_SCHEMA, FLOW_LIST_SCHEMA
            
            if stage_name == "flow_list":
                api_params["response_format"] = FLOW_LIST_SCHEMA
                logger.info("[OpenAI] Structured Outputs enabled (flow list schema)")
            else:
                api_params["response_format"] = EVALUATION_SCHEMA
                logger.info("[OpenAI] Structured Outputs enabled (evaluation schema)")
        
        if use_new_param:
            api_params["max_completion_tokens"] = max_tokens
            response = client.chat.completions.create(**api_params)
        else:
            api_params["max_tokens"] = max_tokens
            response = client.chat.completions.create(**api_params)
        
        # Check finish_reason
        finish_reason = response.choices[0].finish_reason
        if finish_reason != 'stop':
            logger.warning(f"[OpenAI] Response finish_reason: {finish_reason} (output may be truncated)")
        
        
        return response.choices[0].message.content.strip()
        
    except Exception as e:
        logger.error(f"OpenAI API call failed: {e}", exc_info=True)
        return None
