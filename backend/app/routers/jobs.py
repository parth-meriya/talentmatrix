from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.auth.auth_handler import get_current_user
from app.models.user import User
from app.models.job import Job
from app.schemas.job import JobOut, JobStatusResponse

router = APIRouter(prefix="/jobs", tags=["Background Tasks Queue"])

@router.get("/status/{job_id}", response_model=JobStatusResponse)
def get_job_status(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Retrieves the status, intermediate progress, results, or error details of a job.
    """
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job task not found."
        )

    # Calculate simulated progress based on current status
    progress = 0.0
    if job.status == "queued":
        progress = 10.0
    elif job.status == "running":
        progress = 50.0
    elif job.status == "completed":
        progress = 100.0
    elif job.status == "failed":
        progress = 100.0

    return {
        "id": job.id,
        "status": job.status,
        "progress": progress,
        "result": job.result,
        "error": job.error
    }

@router.post("/retry/{job_id}", response_model=JobOut)
def retry_job(
    job_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Resets a failed job status to queued to execute it again.
    """
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Job task not found."
        )

    if job.status != "failed":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only failed jobs can be retried."
        )

    job.status = "queued"
    job.retries = 0
    job.error = None
    
    db.commit()
    db.refresh(job)
    return job
