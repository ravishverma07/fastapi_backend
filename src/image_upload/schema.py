from pydantic import BaseModel, Field


class ImageUploadResponse(BaseModel):
    """Response schema for image upload."""
    filename: str = Field(..., description="Generated unique filename")
    original_filename: str = Field(..., description="Original filename from upload")
    size: int = Field(..., description="File size in bytes")
    content_type: str = Field(..., description="MIME type of the file")
    uploaded_at: str = Field(..., description="Upload timestamp in ISO format")
    local_path: str = Field(..., description="Relative path to local file")
    url: str = Field(..., description="URL to access the image")
