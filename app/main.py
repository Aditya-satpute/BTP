"""FastAPI service for BubbleScope."""

from __future__ import annotations

import json
import shutil
import threading
import uuid
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.tube_analyzer import analyze_video


ROOT = Path(__file__).resolve().parents[1]
VIDEO_DIR = ROOT / "Videos"
RESULTS_DIR = ROOT / "artifacts" / "results"
FRONTEND_DIR = ROOT / "frontend"
ALLOWED_VIDEO_EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".webm"}

VIDEO_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="BubbleScope", version="0.1.0")
jobs: dict[str, dict] = {}
jobs_lock = threading.Lock()


def _video_record(path: Path) -> dict:
    return {
        "id": path.name,
        "name": path.name,
        "size_mb": round(path.stat().st_size / (1024 * 1024), 2),
        "video_url": f"/api/videos/{path.name}",
    }


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok", "engine": "opencv-hybrid-baseline"}


@app.get("/api/videos")
def list_videos() -> list[dict]:
    paths = [path for path in VIDEO_DIR.iterdir() if path.suffix.lower() in ALLOWED_VIDEO_EXTENSIONS]
    return [_video_record(path) for path in sorted(paths)]


@app.get("/api/videos/{video_name}")
def serve_video(video_name: str) -> FileResponse:
    path = VIDEO_DIR / Path(video_name).name
    if not path.exists():
        raise HTTPException(404, "Video not found")
    return FileResponse(path)


@app.post("/api/upload")
async def upload_video(file: UploadFile = File(...)) -> dict:
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_VIDEO_EXTENSIONS:
        raise HTTPException(400, "Please upload an MP4, MOV, AVI, MKV, or WebM video.")
    safe_name = f"{uuid.uuid4().hex[:8]}-{Path(file.filename or 'video.mp4').name}"
    destination = VIDEO_DIR / safe_name
    with destination.open("wb") as handle:
        shutil.copyfileobj(file.file, handle)
    return _video_record(destination)


def _run_analysis(job_id: str, video_path: Path, mm_per_pixel: float | None) -> None:
    output_dir = RESULTS_DIR / job_id

    def report(progress: float, message: str) -> None:
        with jobs_lock:
            jobs[job_id].update(progress=round(progress, 3), message=message)

    try:
        result = analyze_video(video_path, output_dir, mm_per_pixel, report)
        with jobs_lock:
            jobs[job_id].update(
                status="complete",
                progress=1.0,
                message="Analysis complete",
                summary=result["summary"],
                result_url=f"/api/results/{job_id}",
                video_url=f"/api/results/{job_id}/annotated.mp4",
                csv_url=f"/api/results/{job_id}/metrics.csv",
                json_url=f"/api/results/{job_id}/analysis.json",
            )
    except Exception as exc:  # Surface a useful failure to the research UI.
        with jobs_lock:
            jobs[job_id].update(status="failed", message=str(exc), progress=1.0)


@app.post("/api/analyze")
def start_analysis(
    background_tasks: BackgroundTasks,
    video_name: str = Form(...),
    mm_per_pixel: float | None = Form(default=None),
) -> JSONResponse:
    path = VIDEO_DIR / Path(video_name).name
    if not path.exists():
        raise HTTPException(404, "Video not found")
    if mm_per_pixel is not None and mm_per_pixel <= 0:
        raise HTTPException(400, "Calibration must be greater than zero.")
    job_id = uuid.uuid4().hex[:12]
    with jobs_lock:
        jobs[job_id] = {
            "id": job_id,
            "status": "queued",
            "progress": 0.0,
            "message": "Queued for analysis",
            "video_name": path.name,
        }
    background_tasks.add_task(_run_analysis, job_id, path, mm_per_pixel)
    return JSONResponse(jobs[job_id], status_code=202)


@app.get("/api/jobs/{job_id}")
def job_status(job_id: str) -> dict:
    with jobs_lock:
        job = jobs.get(job_id)
    if not job:
        result_path = RESULTS_DIR / job_id / "analysis.json"
        if result_path.exists():
            result = json.loads(result_path.read_text(encoding="utf-8"))
            return {
                "id": job_id,
                "status": "complete",
                "progress": 1.0,
                "message": "Analysis complete",
                "summary": result["summary"],
                "result_url": f"/api/results/{job_id}",
                "video_url": f"/api/results/{job_id}/annotated.mp4",
                "csv_url": f"/api/results/{job_id}/metrics.csv",
                "json_url": f"/api/results/{job_id}/analysis.json",
            }
        raise HTTPException(404, "Job not found")
    return job


@app.get("/api/results/{job_id}")
def get_result(job_id: str) -> dict:
    path = RESULTS_DIR / Path(job_id).name / "analysis.json"
    if not path.exists():
        raise HTTPException(404, "Analysis result not found")
    return json.loads(path.read_text(encoding="utf-8"))


@app.get("/api/results/{job_id}/{filename}")
def result_file(job_id: str, filename: str) -> FileResponse:
    safe_filename = Path(filename).name
    is_annotation_frame = (
        safe_filename.startswith("annotation_frame_")
        and safe_filename.endswith(".jpg")
        and safe_filename[17:-4].isdigit()
    )
    is_processing_stage = safe_filename.startswith("stage_") and safe_filename.endswith(".jpg")
    if safe_filename not in {"annotated.mp4", "metrics.csv", "analysis.json"} and not is_annotation_frame and not is_processing_stage:
        raise HTTPException(404, "Result file not found")
    path = RESULTS_DIR / Path(job_id).name / safe_filename
    if not path.exists():
        raise HTTPException(404, "Result file not found")
    media_type = "video/mp4" if path.suffix == ".mp4" else None
    return FileResponse(path, media_type=media_type, filename=safe_filename if path.suffix != ".mp4" else None)


app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")

