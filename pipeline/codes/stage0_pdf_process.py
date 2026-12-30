"""
Stage 0: PDF parsing via MinerU API.

Uploads the PDF to Supabase storage to obtain a public URL, submits it to
MinerU for high-accuracy OCR/layout parsing, and writes the result as
paper.md alongside extracted images in parsed_mineru/.
"""

import logging
import time
import httpx
import asyncio
import io
import zipfile
import os
import re
from typing import Tuple
from .utils import load_config

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def _get_storage_service():
    from .utils_storage import get_storage_service
    return get_storage_service()


# Exception class definitions
class PaperAnalyzerError(Exception):
    """Base class for all project-specific exceptions."""
    def __init__(self, message="A generic Paper Analyzer error occurred."):
        self.message = message
        super().__init__(self.message)

    def __str__(self):
        return self.message


class ParsingServiceError(PaperAnalyzerError):
    """Raised when an external parsing service call fails."""
    def __init__(self, message="Parsing service call failed."):
        super().__init__(message)


class ParsingService:
    """PDF parsing via MinerU only — no PyMuPDF fallback."""

    def __init__(self, mineru_api_key: str = None):
        """
        Args:
            mineru_api_key: MinerU API key. Reads from config.yaml when omitted.
        """
        if mineru_api_key is None:
            config = load_config()
            mineru_api_key = config.get('mineru', {}).get('api_key')
        
        self.mineru_api_key = mineru_api_key
        self.mineru_base_url = "https://mineru.net/api/v4/extract"
        self.mineru_headers = {
            'Authorization': f'Bearer {self.mineru_api_key}',
            'Content-Type': 'application/json',
        }
        # Do not create global AsyncClient here to avoid cross event loop reuse

    async def _parse_with_mineru(
        self,
        pdf_public_url: str,
        local_output_dir: str
    ) -> str:
        """Submit a PDF URL to MinerU, poll until done, and extract the result ZIP.

        Returns:
            Path to the extracted full.md file.
        """
        # Use short-lived AsyncClient within the event loop to avoid cross-loop reuse
        async with httpx.AsyncClient(headers=self.mineru_headers, timeout=30.0) as client:
            # 1. Submit task to MinerU
            submit_url = f"{self.mineru_base_url}/task"
            submit_data = {
                'url': pdf_public_url,
                'is_ocr': True,
                'enable_formula': True,
                'enable_table': True,
                'language': 'auto',
                'extra_formats': ["latex"]
            }

            try:
                res = await client.post(submit_url, json=submit_data)
                res.raise_for_status()

                response_json = res.json()
                logger.info(f"MinerU API Response: {response_json}")

                if "data" not in response_json:
                    logger.error(f"Unexpected API response format: {response_json}")
                    raise ParsingServiceError(f"MinerU API returned unexpected format: {response_json}")

                task_id = response_json["data"]["task_id"]
                logger.info(f"MinerU task submitted, task_id: {task_id}")

            except KeyError as e:
                logger.error(f"Missing key in MinerU response: {e}")
                logger.error(f"Full response: {res.text}")
                raise ParsingServiceError(f"MinerU API response missing key: {e}") from e
            except (httpx.HTTPStatusError, httpx.ConnectError, httpx.TimeoutException) as e:
                response = getattr(e, "response", None)
                status_code = response.status_code if response else 'NoResponse'
                text = response.text if response else str(e)
                logger.error(f"MinerU API error: {status_code} {text}")
                raise ParsingServiceError(f"MinerU API error: {status_code}: {text}") from e

            # 2. Poll for results
            poll_url = f"{self.mineru_base_url}/task/{task_id}"
            start_time = time.time()
            timeout = 180

            while time.time() - start_time < timeout:
                try:
                    res = await client.get(poll_url)
                    res.raise_for_status()

                    response_json = res.json()

                    if "data" not in response_json:
                        logger.warning(f"Poll response missing 'data': {response_json}")
                        await asyncio.sleep(5)
                        continue

                    data = response_json["data"]

                    if data["state"] == "done":
                        logger.info(f"MinerU task {task_id} succeeded.")

                        # 3. Download ZIP results
                        zip_url = data["full_zip_url"]
                        logger.info(f"Downloading ZIP from: {zip_url}")
                        storage_service = _get_storage_service()
                        zip_content_bytes = storage_service.download_from_url(zip_url)

                        # 4. Extract ZIP to local directory
                        parsed_dir = os.path.join(local_output_dir, "parsed_mineru")
                        os.makedirs(parsed_dir, exist_ok=True)

                        with zipfile.ZipFile(io.BytesIO(zip_content_bytes)) as z:
                            # Extract all files
                            z.extractall(parsed_dir)
                            logger.info(f"MinerU ZIP extracted to: {parsed_dir}")

                            # Check if full.md exists
                            if "full.md" not in z.namelist():
                                raise ParsingServiceError("MinerU result ZIP does not contain 'full.md'.")

                        # 5. Return path of full.md
                        md_path = os.path.join(parsed_dir, "full.md")
                        return md_path

                    elif data["state"] == "failed":
                        raise ParsingServiceError(f"MinerU parsing failed: {data['err_msg']}")

                    await asyncio.sleep(5)

                except httpx.RequestError as e:
                    logger.warning(f"Polling MinerU task failed, retrying... Reason: {e}")
                    await asyncio.sleep(5)

            raise TimeoutError(f"MinerU task did not complete within {timeout} seconds.")

    async def parse_pdf(
        self,
        pdf_path: str,
        output_dir: str,
        paper_name: str
    ) -> Tuple[str, str]:
        """Parse a PDF and write paper.md to outputs/<paper_name>/.

        Args:
            pdf_path: Local path to the PDF.
            output_dir: Base output directory (a sub-folder per paper is created here).
            paper_name: Used for the Supabase storage path and the output sub-folder name.

        Returns:
            (markdown_path, quality) where quality is "HIGH" or "FAILED".
        """
        # 1. Prepare output directory
        paper_output_dir = os.path.join(output_dir, paper_name)
        os.makedirs(paper_output_dir, exist_ok=True)
        pdf_backup_dir = os.path.join(paper_output_dir, "pdf")
        os.makedirs(pdf_backup_dir, exist_ok=True)
        
        final_md_path = os.path.join(paper_output_dir, "paper.md")
        parsed_mineru_dir = os.path.join(paper_output_dir, "parsed_mineru")
        if os.path.exists(final_md_path):
            # Presence of parsed_mineru/ indicates a successful MinerU run
            quality = "HIGH" if os.path.exists(parsed_mineru_dir) else "FAILED"
            logger.info(f"[INFO] Extraction result already exists, skipping re-parsing")
            logger.info(f"   Using existing file: {final_md_path}")
            logger.info(f"   Parse quality: {quality}")
            return (final_md_path, quality)
        
        # 2. Back up PDF (skip if already present to avoid permission errors on re-runs)
        pdf_backup_path = os.path.join(pdf_backup_dir, "original.pdf")
        import shutil
        if not os.path.exists(pdf_backup_path):
            shutil.copy2(pdf_path, pdf_backup_path)
            logger.info(f"PDF backed up to: {pdf_backup_path}")
        else:
            logger.info(f"PDF backup already exists: {pdf_backup_path}")
        
        # 3. Parse with MinerU
        if self.mineru_api_key:
            try:
                logger.info(f"Attempting HIGH quality parsing with MinerU...")
                
                # Upload PDF to Supabase
                storage_service = _get_storage_service()
                supabase_path = f"paper2lca/{paper_name}/original.pdf"
                with open(pdf_path, "rb") as f:
                    content = f.read()
                storage_service.upload(supabase_path, content, "application/pdf")
                logger.info(f"PDF uploaded to Supabase: {supabase_path}")
                
                # Generate public URL
                pdf_public_url = storage_service.get_public_url(supabase_path)
                logger.info(f"Public URL generated (valid for 1 hour)")
                
                # Call MinerU
                md_path = await self._parse_with_mineru(pdf_public_url, paper_output_dir)
                
                # Copy full.md to paper.md, rewriting image paths to include the parsed_mineru/ prefix
                final_md_path = os.path.join(paper_output_dir, "paper.md")
                with open(md_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                content = re.sub(r'!\[(.*?)\]\(images/', r'![\1](parsed_mineru/images/', content)
                with open(final_md_path, 'w', encoding='utf-8') as f:
                    f.write(content)
                logger.info(f"Markdown ready at: {final_md_path}")
                
                return (final_md_path, "HIGH")
                
            except (ParsingServiceError, TimeoutError, httpx.RequestError, httpx.HTTPStatusError) as e:
                logger.warning(f"MinerU parsing failed: {e}")
                return ("", "FAILED")
        else:
            logger.error("MinerU API Key not found in config. MinerU-only mode: aborting.")
            return ("", "FAILED")


parsing_service = ParsingService()
