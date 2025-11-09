"""
MinIO storage service for file management
"""
import uuid
from datetime import timedelta
from minio import Minio
from minio.error import S3Error
from fastapi import UploadFile
from app.core.config import settings
from loguru import logger


class StorageService:
    """MinIO storage service"""
    
    def __init__(self):
        try:
            self.client = Minio(
                settings.MINIO_ENDPOINT,
                access_key=settings.MINIO_ACCESS_KEY,
                secret_key=settings.MINIO_SECRET_KEY,
                secure=settings.MINIO_SECURE
            )
            self.bucket_name = settings.MINIO_BUCKET_NAME
            self._ensure_bucket_exists()
        except Exception as e:
            logger.error(f"Error initializing MinIO client: {e}")
            self.client = None
            self.bucket_name = settings.MINIO_BUCKET_NAME
    
    def _ensure_bucket_exists(self):
        """Ensure the bucket exists"""
        if not self.client:
            return
        try:
            if not self.client.bucket_exists(self.bucket_name):
                self.client.make_bucket(self.bucket_name)
                logger.info(f"Created bucket: {self.bucket_name}")
        except S3Error as e:
            logger.error(f"Error creating bucket: {e}")
        except Exception as e:
            logger.warning(f"Could not ensure bucket exists: {e}")
    
    async def upload_file(self, file: UploadFile, prefix: str = "") -> str:
        """Upload a file to MinIO"""
        if not self.client:
            raise Exception("MinIO client is not initialized")
        
        try:
            # Generate unique filename
            file_extension = file.filename.split(".")[-1] if "." in file.filename else ""
            unique_filename = f"{prefix}{uuid.uuid4()}.{file_extension}" if file_extension else f"{prefix}{uuid.uuid4()}"
            
            # Read file content
            file_content = await file.read()
            file_size = len(file_content)
            
            # Create file-like object from bytes
            from io import BytesIO
            file_obj = BytesIO(file_content)
            
            # Upload to MinIO
            self.client.put_object(
                self.bucket_name,
                unique_filename,
                file_obj,
                length=file_size,
                content_type=file.content_type
            )
            
            logger.info(f"Uploaded file: {unique_filename}")
            return unique_filename
        
        except S3Error as e:
            logger.error(f"Error uploading file to MinIO: {e}")
            raise
        except Exception as e:
            logger.error(f"Error uploading file: {e}")
            raise
    
    def delete_file(self, file_path: str):
        """Delete a file from MinIO"""
        if not self.client:
            logger.warning("MinIO client is not initialized, skipping file deletion")
            return
        
        try:
            self.client.remove_object(self.bucket_name, file_path)
            logger.info(f"Deleted file: {file_path}")
        except S3Error as e:
            logger.error(f"Error deleting file from MinIO: {e}")
        except Exception as e:
            logger.error(f"Error deleting file: {e}")
    
    def get_file_url(self, file_path: str, expires: timedelta = timedelta(hours=1)) -> str:
        """Get a presigned URL for a file"""
        if not self.client:
            raise Exception("MinIO client is not initialized")
        
        try:
            url = self.client.presigned_get_object(
                self.bucket_name,
                file_path,
                expires=expires
            )
            return url
        except S3Error as e:
            logger.error(f"Error generating file URL: {e}")
            raise
    
    def get_file(self, file_path: str) -> bytes:
        """Download a file from MinIO"""
        if not self.client:
            raise Exception("MinIO client is not initialized")
        
        try:
            response = self.client.get_object(self.bucket_name, file_path)
            data = response.read()
            response.close()
            response.release_conn()
            return data
        except S3Error as e:
            logger.error(f"Error getting file from MinIO: {e}")
            raise
        except Exception as e:
            logger.error(f"Error getting file: {e}")
            raise

