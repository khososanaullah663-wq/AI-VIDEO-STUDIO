import asyncio
import mimetypes
import uuid
from pathlib import Path
from fastapi import Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from sqlalchemy import select
from sqlalchemy.orm import Session
from backend.app import models
from backend.app.config import settings
from backend.app.database import Base, engine, get_db
from backend.app.schemas import GenerateIn, ProjectIn, ProjectOut, RenderIn, SceneIn, SceneOut, ScriptIn
from backend.app.services.providers import generate_script, provider_status
from backend.app.services.render import build_command, ensure_ffmpeg

Base.metadata.create_all(bind=engine)
app = FastAPI(title=settings.app_name, version="0.1.0")
app.add_middleware(CORSMiddleware, allow_origins=settings.origins, allow_methods=["*"], allow_headers=["*"])
ALLOWED_MEDIA = {
    ".jpg": {"image/jpeg"}, ".jpeg": {"image/jpeg"}, ".png": {"image/png"}, ".webp": {"image/webp"},
    ".mp4": {"video/mp4", "application/octet-stream"}, ".mov": {"video/quicktime", "video/mp4"},
    ".mp3": {"audio/mpeg"}, ".wav": {"audio/wav", "audio/x-wav", "audio/wave"}, ".m4a": {"audio/mp4", "audio/x-m4a"},
}

@app.get("/api/health")
def health():
    return {"status": "ok", "app": settings.app_name}

@app.get("/api/settings/providers")
def providers():
    return provider_status()

@app.get("/api/projects", response_model=list[ProjectOut])
def list_projects(db: Session = Depends(get_db)):
    return db.scalars(select(models.Project).order_by(models.Project.created_at.desc())).all()

@app.post("/api/projects", response_model=ProjectOut, status_code=201)
def create_project(data: ProjectIn, db: Session = Depends(get_db)):
    project = models.Project(**data.model_dump())
    db.add(project)
    db.commit()
    db.refresh(project)
    return project

@app.get("/api/projects/{project_id}", response_model=ProjectOut)
def get_project(project_id: int, db: Session = Depends(get_db)):
    project = db.get(models.Project, project_id)
    if project is None:
        raise HTTPException(404, "Project not found")
    return project

@app.patch("/api/projects/{project_id}", response_model=ProjectOut)
def update_project(project_id: int, data: ProjectIn, db: Session = Depends(get_db)):
    project = db.get(models.Project, project_id)
    if project is None:
        raise HTTPException(404, "Project not found")
    for key, value in data.model_dump().items():
        setattr(project, key, value)
    db.commit()
    db.refresh(project)
    return project

@app.delete("/api/projects/{project_id}", status_code=204)
def delete_project(project_id: int, db: Session = Depends(get_db)):
    project = db.get(models.Project, project_id)
    if project is None:
        raise HTTPException(404, "Project not found")
    db.delete(project)
    db.commit()

@app.get("/api/projects/{project_id}/scenes", response_model=list[SceneOut])
def list_scenes(project_id: int, db: Session = Depends(get_db)):
    if db.get(models.Project, project_id) is None:
        raise HTTPException(404, "Project not found")
    return db.scalars(select(models.Scene).where(models.Scene.project_id == project_id).order_by(models.Scene.position)).all()

@app.post("/api/projects/{project_id}/scenes", response_model=SceneOut, status_code=201)
def create_scene(project_id: int, data: SceneIn, db: Session = Depends(get_db)):
    if db.get(models.Project, project_id) is None:
        raise HTTPException(404, "Project not found")
    scene = models.Scene(project_id=project_id, **data.model_dump())
    db.add(scene)
    db.commit()
    db.refresh(scene)
    return scene

@app.patch("/api/scenes/{scene_id}", response_model=SceneOut)
def update_scene(scene_id: int, data: SceneIn, db: Session = Depends(get_db)):
    scene = db.get(models.Scene, scene_id)
    if scene is None:
        raise HTTPException(404, "Scene not found")
    for key, value in data.model_dump().items():
        setattr(scene, key, value)
    db.commit()
    db.refresh(scene)
    return scene

@app.delete("/api/scenes/{scene_id}", status_code=204)
def delete_scene(scene_id: int, db: Session = Depends(get_db)):
    scene = db.get(models.Scene, scene_id)
    if scene is None:
        raise HTTPException(404, "Scene not found")
    db.delete(scene)
    db.commit()

@app.get("/api/projects/{project_id}/scripts")
def list_scripts(project_id: int, db: Session = Depends(get_db)):
    if db.get(models.Project, project_id) is None:
        raise HTTPException(404, "Project not found")
    scripts = db.scalars(select(models.Script).where(models.Script.project_id == project_id).order_by(models.Script.created_at.desc())).all()
    return [{"id": script.id, "title": script.title, "content": script.content} for script in scripts]

@app.post("/api/projects/{project_id}/scripts", status_code=201)
def save_script(project_id: int, data: ScriptIn, db: Session = Depends(get_db)):
    if db.get(models.Project, project_id) is None:
        raise HTTPException(404, "Project not found")
    script = models.Script(project_id=project_id, **data.model_dump())
    db.add(script)
    db.commit()
    db.refresh(script)
    return {"id": script.id, "project_id": project_id, "title": script.title, "content": script.content}

@app.post("/api/projects/{project_id}/scripts/generate")
async def create_script(project_id: int, data: GenerateIn, db: Session = Depends(get_db)):
    if db.get(models.Project, project_id) is None:
        raise HTTPException(404, "Project not found")
    try:
        content, provider = await generate_script(data.topic, data.style, data.length_minutes)
    except Exception as exc:
        raise HTTPException(502, f"Script provider failed: {exc}") from exc
    script = models.Script(project_id=project_id, title=f"{data.topic[:140]} - script", content=content)
    db.add(script)
    db.commit()
    db.refresh(script)
    return {"id": script.id, "content": content, "provider": provider, "status": "completed"}

@app.post("/api/projects/{project_id}/generate-video", status_code=503)
def generate_video(project_id: int, db: Session = Depends(get_db)):
    if db.get(models.Project, project_id) is None:
        raise HTTPException(404, "Project not found")
    raise HTTPException(503, "Video generation provider unavailable. Import local media to build an MP4 instead.")

@app.post("/api/media", status_code=201)
async def upload_media(file: UploadFile = File(...), db: Session = Depends(get_db)):
    filename = Path(file.filename or "").name
    suffix = Path(filename).suffix.lower()
    content_type = (file.content_type or mimetypes.guess_type(filename)[0] or "").lower()
    if suffix not in ALLOWED_MEDIA or content_type not in ALLOWED_MEDIA[suffix]:
        raise HTTPException(415, "Unsupported media type")
    upload_dir = settings.storage_path / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)
    target = upload_dir / f"{uuid.uuid4().hex}{suffix}"
    size = 0
    try:
        with target.open("wb") as output:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > settings.max_upload_mb * 1024 * 1024:
                    raise HTTPException(413, "Upload exceeds configured size limit")
                output.write(chunk)
    except Exception:
        target.unlink(missing_ok=True)
        raise
    media_type = "image" if suffix in {".jpg", ".jpeg", ".png", ".webp"} else "video" if suffix in {".mp4", ".mov"} else "audio"
    asset = models.MediaAsset(filename=filename, path=str(target), media_type=media_type, size_bytes=size)
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return {"id": asset.id, "filename": asset.filename, "type": asset.media_type, "size_bytes": size, "url": f"/media/{target.name}"}

@app.get("/api/media")
def list_media(db: Session = Depends(get_db)):
    assets = db.scalars(select(models.MediaAsset).order_by(models.MediaAsset.created_at.desc())).all()
    return [{"id": asset.id, "filename": asset.filename, "type": asset.media_type, "size_bytes": asset.size_bytes, "url": f"/media/{Path(asset.path).name}"} for asset in assets]

@app.get("/media/{filename}")
def serve_media(filename: str):
    if Path(filename).name != filename or filename in {".", ".."}:
        raise HTTPException(400, "Invalid filename")
    for folder_name in ("uploads", "exports"):
        candidate = settings.storage_path / folder_name / filename
        if candidate.is_file():
            return FileResponse(candidate)
    raise HTTPException(404, "Media not found")

@app.post("/api/projects/{project_id}/render", status_code=202)
async def render_project(project_id: int, data: RenderIn, db: Session = Depends(get_db)):
    project = db.get(models.Project, project_id)
    if project is None:
        raise HTTPException(404, "Project not found")
    scenes = db.scalars(select(models.Scene).where(models.Scene.project_id == project_id).order_by(models.Scene.position)).all()
    inputs = []
    for scene in scenes:
        if not scene.media_path:
            continue
        candidate = (settings.storage_path / scene.media_path.lstrip("/")).resolve() if scene.media_path.startswith("/media/") else Path(scene.media_path).resolve()
        if not candidate.is_relative_to(settings.storage_path.resolve()) or not candidate.is_file():
            continue
        if candidate.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}:
            inputs.append((candidate, max(0.5, min(scene.duration, 300))))
    if not inputs:
        raise HTTPException(400, "Add at least one uploaded image to a scene before exporting.")
    try:
        ensure_ffmpeg()
    except RuntimeError as exc:
        raise HTTPException(503, str(exc)) from exc
    export_dir = settings.storage_path / "exports"
    export_dir.mkdir(parents=True, exist_ok=True)
    output = export_dir / f"project-{project_id}-{uuid.uuid4().hex[:8]}.mp4"
    job = models.RenderJob(project_id=project_id, status="running", progress=5)
    db.add(job)
    db.commit()
    db.refresh(job)
    try:
        command = build_command(inputs, output, data.aspect_ratio)
        process = await asyncio.create_subprocess_exec(*command, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
        _, stderr = await process.communicate()
        if process.returncode != 0:
            raise RuntimeError(stderr.decode(errors="replace")[-3000:])
        job.status = "completed"
        job.progress = 100
        job.output_path = str(output)
    except Exception as exc:
        job.status = "failed"
        job.error = str(exc)
        db.commit()
        raise HTTPException(500, f"Render failed: {exc}") from exc
    db.commit()
    return {"id": job.id, "status": job.status, "progress": job.progress, "download_url": f"/media/{output.name}"}

@app.get("/api/projects/{project_id}/renders")
def render_history(project_id: int, db: Session = Depends(get_db)):
    if db.get(models.Project, project_id) is None:
        raise HTTPException(404, "Project not found")
    jobs = db.scalars(select(models.RenderJob).where(models.RenderJob.project_id == project_id).order_by(models.RenderJob.created_at.desc())).all()
    return [{"id": job.id, "status": job.status, "progress": job.progress, "error": job.error, "download_url": f"/media/{Path(job.output_path).name}" if job.output_path else None} for job in jobs]
