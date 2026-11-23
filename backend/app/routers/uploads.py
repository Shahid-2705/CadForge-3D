import shutil
import uuid
from pathlib import Path
from fastapi import APIRouter, File, HTTPException, UploadFile

from app.agents.vision_agent import vision_agent
from app.config import settings
from app.schemas import SketchAnalysis

router = APIRouter(prefix="/api/uploads", tags=["uploads"])


@router.post("/sketch", response_model=SketchAnalysis)
async def upload_engineering_sketch(file: UploadFile = File(...)) -> SketchAnalysis:
    """
    Accepts reference sketch images (PNG, JPG, JPEG) or PDF engineering drawings.
    Extracts explicit dimensions, estimates geometric proportions, and returns a
    proposed DesignSpecification requiring user confirmation before CAD generation.
    """
    allowed_exts = {".png", ".jpg", ".jpeg", ".pdf"}
    orig_name = file.filename or "sketch.png"
    ext = Path(orig_name).suffix.lower()

    if ext not in allowed_exts:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file extension '{ext}'. Supported formats: PNG, JPG, JPEG, PDF.",
        )

    # Save to uploads directory
    saved_filename = f"upload_{uuid.uuid4().hex[:8]}{ext}"
    dest_path = settings.uploads_dir / saved_filename
    with open(dest_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # Analyze via VisionAgent
    analysis = vision_agent.analyze_sketch_file(dest_path, orig_name)
    return analysis
