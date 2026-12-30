"""
Supabase Storage service backed by an S3-compatible interface (boto3).

Provides upload, download, presigned-URL generation, and folder deletion.
Used by Stage 0 to host PDFs for MinerU and to retrieve ZIP results.
"""
import logging
from typing import Optional
import boto3
from botocore.client import Config
from botocore.exceptions import ClientError
import requests
from .utils import load_config

logger = logging.getLogger(__name__)

class S3StorageService:
    """Manages Supabase Storage via the S3-compatible API (boto3)."""
    _s3_client = None

    def __init__(self):
        config = load_config()
        supabase_config = config.get('supabase', {})
        
        self.url = supabase_config.get('url')
        self.key = supabase_config.get('key') or supabase_config.get('service_key')
        self.bucket_name = supabase_config.get('bucket_name')
        
        # S3 specific config
        self.s3_endpoint = supabase_config.get('s3_endpoint')
        self.s3_access_key = supabase_config.get('s3_access_key')
        self.s3_secret_key = supabase_config.get('s3_secret_key')
        self.s3_region = supabase_config.get('s3_region')

        if not all([
            self.s3_endpoint,
            self.s3_access_key,
            self.s3_secret_key,
            self.s3_region,
            self.bucket_name
        ]):
            logger.warning("Supabase S3 credentials missing in config.yaml. Storage service disabled.")
            self._s3_client = None
        else:
            self._http_client = requests.Session()
            try:
                self._s3_client = boto3.client(
                    's3',
                    endpoint_url=self.s3_endpoint,
                    aws_access_key_id=self.s3_access_key,
                    aws_secret_access_key=self.s3_secret_key,
                    region_name=self.s3_region,
                    config=Config(s3={'addressing_style': 'path'})
                )
                logger.info(f" S3StorageService initialized for bucket: '{self.bucket_name}'")
            except Exception as e:
                logger.error(f" Failed to initialize Boto3 S3 client: {e}", exc_info=True)
                raise

    def upload(self, supabase_path: str, content: bytes, content_type: str) -> str:
        """Upload *content* to *supabase_path* in the configured bucket."""
        if not self._s3_client:
            raise RuntimeError("Storage service not initialized")
            
        try:
            self._s3_client.put_object(
                Bucket=self.bucket_name,
                Key=supabase_path,
                Body=content,
                ContentType=content_type
            )
            logger.info(f" Uploaded to {supabase_path}")
            return supabase_path
        except ClientError as e:
            logger.error(f" Upload failed for {supabase_path}: {e}", exc_info=True)
            raise

    def download(self, supabase_path: str) -> bytes:
        """Download and return the raw bytes of *supabase_path* from the bucket."""
        if not self._s3_client:
            raise RuntimeError("Storage service not initialized")

        logger.info(f" Downloading from {supabase_path}...")
        try:
            response = self._s3_client.get_object(
                Bucket=self.bucket_name,
                Key=supabase_path
            )
            content = response['Body'].read()
            logger.info(f" Downloaded {len(content)} bytes from {supabase_path}")
            return content
        except ClientError as e:
            logger.error(f" Download failed for {supabase_path}: {e}", exc_info=True)
            raise
    
    def get_public_url(self, supabase_path: str, expires_in: int = 3600) -> str:
        """Generate a presigned URL for a private object.

        Tries the Supabase Python client first; falls back to boto3 presigned URL.
        """
        # Try Supabase client first
        if self.url and self.key:
            try:
                from supabase import create_client
                supabase = create_client(self.url, self.key)
                # supabase_path might have bucket prefix, strip before passing
                _path = supabase_path
                if _path.startswith(self.bucket_name + "/"):
                    _path = _path[len(self.bucket_name) + 1:]
                res = supabase.storage.from_(self.bucket_name).create_signed_url(
                    path=_path,
                    expires_in=expires_in,
                )
                logger.info(f" Generated presigned URL (expires in {expires_in}s) via Supabase Client")
                return res['signedURL']
            except Exception as e:
                logger.warning(f" Failed to generate presigned URL via Supabase Client: {e}")
                # fall through to S3 method

        # Fall back to boto3 presigned URL
        if self._s3_client:
            try:
                url = self._s3_client.generate_presigned_url(
                    ClientMethod='get_object',
                    Params={
                        'Bucket': self.bucket_name,
                        'Key': supabase_path
                    },
                    ExpiresIn=expires_in
                )
                logger.info(f" Generated presigned URL (expires in {expires_in}s) via S3 Client")
                return url
            except Exception as e:
                logger.error(f" Failed to generate presigned URL via S3 Client: {e}", exc_info=True)
                raise RuntimeError(f"Failed to generate presigned URL: {e}")

        raise RuntimeError("Supabase URL/Key not configured and S3 Client not available")

    def download_from_url(self, url: str) -> bytes:
        """Download raw bytes from an arbitrary URL (e.g. MinerU result ZIP)."""
        if not hasattr(self, '_http_client'):
            self._http_client = requests.Session()

        try:
            response = self._http_client.get(
                url,
                timeout=30.0,
                proxies={'http': None, 'https': None}
            )
            response.raise_for_status()
            logger.info(f" Downloaded {len(response.content)} bytes from URL")
            return response.content
        except requests.RequestException as e:
            logger.error(f" Failed to download from URL: {e}", exc_info=True)
            raise

    def delete_folder(self, folder_prefix: str):
        """Delete all objects under *folder_prefix* in the bucket."""
        if not self._s3_client:
            return
        if not folder_prefix or len(folder_prefix) < 5:
            logger.warning(f" Deletion aborted: prefix '{folder_prefix}' is too short or empty")
            return

        logger.info(f" Deleting all objects with prefix: {folder_prefix}")
        try:
            paginator = self._s3_client.get_paginator('list_objects_v2')
            pages = paginator.paginate(Bucket=self.bucket_name, Prefix=folder_prefix)

            objects_to_delete = []
            for page in pages:
                if 'Contents' in page:
                    for obj in page['Contents']:
                        objects_to_delete.append({'Key': obj['Key']})

            if not objects_to_delete:
                logger.info(f" No objects found with prefix '{folder_prefix}'")
                return

            logger.info(f" Found {len(objects_to_delete)} objects to delete")
            response = self._s3_client.delete_objects(
                Bucket=self.bucket_name,
                Delete={'Objects': objects_to_delete}
            )

            deleted_count = len(response.get('Deleted', []))
            logger.info(f" Successfully deleted {deleted_count} objects")

            if 'Errors' in response and response['Errors']:
                for error in response['Errors']:
                    logger.error(f" Error deleting {error['Key']}: {error['Message']}")

        except ClientError as e:
            logger.error(f" Failed to delete folder '{folder_prefix}': {e}", exc_info=True)
            raise


_storage_service_singleton: Optional[S3StorageService] = None


def get_storage_service() -> S3StorageService:
    """Return the lazily-initialized storage service singleton."""
    global _storage_service_singleton
    if _storage_service_singleton is None:
        _storage_service_singleton = S3StorageService()
    return _storage_service_singleton


def __getattr__(name: str):
    """PEP 562: expose a lazy `storage_service` attribute for legacy imports."""
    if name == "storage_service":
        return get_storage_service()
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")
