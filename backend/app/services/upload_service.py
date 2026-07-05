from typing import Optional, List
import logging
import os
import uuid
from datetime import datetime

from app.core.config import settings

logger = logging.getLogger(__name__)


class UploadService:
    def __init__(self):
        self.client = None
        self.bucket = settings.S3_BUCKET

    async def _get_client(self):
        if self.client is None:
            try:
                import boto3
                self.client = boto3.client(
                    "s3",
                    endpoint_url=settings.S3_ENDPOINT,
                    aws_access_key_id=settings.S3_ACCESS_KEY,
                    aws_secret_access_key=settings.S3_SECRET_KEY,
                    region_name=settings.S3_REGION,
                )
                self._ensure_bucket()
            except Exception as e:
                logger.error(f"Failed to initialize S3 client: {e}")
                raise ValueError("Storage service unavailable")
        return self.client

    def _ensure_bucket(self):
        try:
            self.client.head_bucket(Bucket=self.bucket)
        except Exception:
            try:
                self.client.create_bucket(Bucket=self.bucket)
            except Exception as e:
                logger.error(f"Failed to create bucket: {e}")

    async def upload_file(self, file_data: bytes, filename: str,
                          content_type: str, folder: str = "uploads") -> str:
        client = await self._get_client()
        ext = os.path.splitext(filename)[1]
        key = f"{folder}/{uuid.uuid4().hex}{ext}"

        try:
            client.put_object(
                Bucket=self.bucket,
                Key=key,
                Body=file_data,
                ContentType=content_type,
            )
            url = f"{settings.S3_ENDPOINT}/{self.bucket}/{key}"
            logger.info(f"File uploaded: {key}")
            return url
        except Exception as e:
            logger.error(f"File upload failed: {e}")
            raise ValueError("File upload failed")

    async def upload_multiple(self, files: List[dict], folder: str = "uploads") -> List[str]:
        urls = []
        for file in files:
            url = await self.upload_file(
                file["data"], file["filename"],
                file["content_type"], folder,
            )
            urls.append(url)
        return urls

    async def delete_file(self, file_url: str) -> bool:
        client = await self._get_client()
        try:
            key = file_url.split(f"{self.bucket}/")[-1]
            client.delete_object(Bucket=self.bucket, Key=key)
            logger.info(f"File deleted: {key}")
            return True
        except Exception as e:
            logger.error(f"File delete failed: {e}")
            return False
