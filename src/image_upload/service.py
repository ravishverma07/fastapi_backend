import io
import os
import uuid
from datetime import datetime
from typing import Optional
from pathlib import Path

from fastapi import HTTPException, UploadFile
from PIL import Image
import structlog

from easy_rent.config import APPLICATION_SETTINGS

logger = structlog.get_logger(__name__)


class ImageUploadService:
    """Service for handling image uploads with local storage."""
    
    def __init__(self):
        self.config = APPLICATION_SETTINGS
        self.upload_dir = Path(self.config.upload_dir)
        self.max_file_size = self.config.max_file_size
        self.allowed_types = self.config.allowed_image_types
        
        # Ensure upload directory exists
        self.upload_dir.mkdir(parents=True, exist_ok=True)
    
    def _validate_image(self, file: UploadFile) -> None:
        """Validate uploaded image file."""
        # Check file size
        if file.size and file.size > self.max_file_size:
            raise HTTPException(
                status_code=413,
                detail=f"File too large. Maximum size allowed: {self.max_file_size} bytes"
            )
        
        # Check content type
        if file.content_type not in self.allowed_types:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file type. Allowed types: {', '.join(self.allowed_types)}"
            )
    
    def _generate_filename(self, original_filename: str) -> str:
        """Generate unique filename with timestamp and UUID."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_id = str(uuid.uuid4())[:8]
        file_extension = Path(original_filename).suffix
        return f"{timestamp}_{unique_id}{file_extension}"
    
    def _process_image(self, file_content: bytes) -> bytes:
        """Process image (resize, optimize) if needed."""
        try:
            # Open image with PIL
            image = Image.open(io.BytesIO(file_content))
            
            # Convert to RGB if necessary (for JPEG compatibility)
            if image.mode in ('RGBA', 'LA', 'P'):
                image = image.convert('RGB')
            
            # Resize if too large (max 2048x2048)
            max_size = 2048
            if image.width > max_size or image.height > max_size:
                image.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
            
            # Save optimized image
            output = io.BytesIO()
            image.save(output, format='JPEG', quality=85, optimize=True)
            return output.getvalue()
            
        except Exception as e:
            logger.error(f"Image processing failed: {str(e)}")
            # Return original content if processing fails
            return file_content
    
    async def _save_locally(self, file_content: bytes, filename: str) -> str:
        """Save file to local storage."""
        try:
            # Create subdirectories by date
            date_dir = datetime.now().strftime("%Y/%m/%d")
            local_path = self.upload_dir / date_dir
            local_path.mkdir(parents=True, exist_ok=True)
            
            file_path = local_path / filename
            
            with open(file_path, 'wb') as f:
                f.write(file_content)
            
            # Return relative path for URL generation
            return f"{date_dir}/{filename}"
            
        except Exception as e:
            logger.error(f"Failed to save file locally: {str(e)}")
            raise HTTPException(
                status_code=500,
                detail="Failed to save file locally"
            )
    
    async def upload_image(self, file: UploadFile) -> dict:
        """Upload image file to local storage."""
        # Validate file
        self._validate_image(file)
        
        # Read file content
        file_content = await file.read()
        
        # Process image
        processed_content = self._process_image(file_content)
        
        # Generate unique filename
        filename = self._generate_filename(file.filename)
        
        # Save locally
        local_path = await self._save_locally(processed_content, filename)
        
        result = {
            "filename": filename,
            "original_filename": file.filename,
            "size": len(processed_content),
            "content_type": file.content_type,
            "uploaded_at": datetime.now().isoformat(),
            "local_path": local_path,
            "url": f"/static/uploads/{local_path}"
        }
        
        logger.info(f"Image uploaded successfully: {filename}")
        return result
    
    async def delete_image(self, filename: str) -> bool:
        """Delete image from local storage."""
        try:
            # Try to find the file in date subdirectories
            for date_dir in self.upload_dir.iterdir():
                if date_dir.is_dir():
                    file_path = date_dir / filename
                    if file_path.exists():
                        file_path.unlink()
                        logger.info(f"Deleted local file: {filename}")
                        return True
            return False
        except Exception as e:
            logger.error(f"Failed to delete local file: {str(e)}")
            return False


# Global service instance
image_upload_service = ImageUploadService()
