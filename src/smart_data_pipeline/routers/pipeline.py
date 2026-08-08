# src/smart_data_pipeline/routers/pipeline.py
from typing import Optional
from fastapi import APIRouter, Depends, UploadFile, File, BackgroundTasks, HTTPException, status, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from smart_data_pipeline.database import get_db
from smart_data_pipeline.dependencies import get_current_user, RoleChecker
from smart_data_pipeline.models.pipeline import UserTable, ProcessingJobTable, ProcessedRecordTable, JobStatus, UserRole
from smart_data_pipeline.schemas.pipeline import JobResponse, ProcessedRecordResponse, ProcessedDataPaginated
from smart_data_pipeline.services.pipeline_worker import process_csv_pipeline_task

router = APIRouter(prefix="/pipeline", tags=["Data Processing Pipeline"])

# Define RBAC dependency enforcing that only DATA_ENGINEER or ADMIN roles can trigger pipelines
pipeline_role_guard = RoleChecker(allowed_roles=[UserRole.DATA_ENGINEER, UserRole.ADMIN])


@router.post("/upload", response_model=JobResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_asset_and_trigger_pipeline(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: UserTable = Depends(pipeline_role_guard)
):
    """
    Ingest CSV file asset, initialize job record, and trigger background worker pipeline.
    Returns HTTP 202 Accepted for non-blocking execution.
    """
    if not file.filename.endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file format. Only CSV files are supported."
        )

    # Read uploaded file content into memory
    file_content = await file.read()

    # 1. Initialize Processing Job in QUEUED status
    job = ProcessingJobTable(
        filename=file.filename,
        status=JobStatus.QUEUED,
        user_id=current_user.id
    )
    db.add(job)
    await db.commit()
    await db.refresh(job)

    # 2. Add non-blocking worker execution to FastAPI BackgroundTasks
    background_tasks.add_task(process_csv_pipeline_task, job_id=job.id, file_content=file_content)

    return job


@router.get("/jobs/{job_id}", response_model=JobResponse)
async def get_job_status(
    job_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: UserTable = Depends(get_current_user)
):
    """Fetch status and audit metrics for a specific pipeline job."""
    query = select(ProcessingJobTable).where(ProcessingJobTable.id == job_id)
    result = await db.execute(query)
    job = result.scalar_one_or_none()

    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    # Ownership check: Ensure users can only view their own jobs (unless Admin)
    if job.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    return job


@router.get("/jobs/{job_id}/data", response_model=ProcessedDataPaginated)
async def get_processed_job_data(
    job_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    current_user: UserTable = Depends(get_current_user)
):
    """Retrieve transformed dataset records associated with a completed pipeline job."""
    # Verify Job
    job_query = select(ProcessingJobTable).where(ProcessingJobTable.id == job_id)
    job_result = await db.execute(job_query)
    job = job_result.scalar_one_or_none()

    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job not found.")

    if job.user_id != current_user.id and current_user.role != UserRole.ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")

    # Count total records for pagination metadata
    count_query = select(func.count(ProcessedRecordTable.id)).where(ProcessedRecordTable.job_id == job_id)
    count_result = await db.execute(count_query)
    total_count = count_result.scalar() or 0

    # Retrieve paginated records
    offset = (page - 1) * size
    records_query = (
        select(ProcessedRecordTable)
        .where(ProcessedRecordTable.job_id == job_id)
        .offset(offset)
        .limit(size)
    )
    records_result = await db.execute(records_query)
    records = records_result.scalars().all()

    return ProcessedDataPaginated(
        total_count=total_count,
        page=page,
        size=size,
        records=records
    )