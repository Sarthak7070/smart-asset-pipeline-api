# src/app/schemas/pipeline.py
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel
from smart_data_pipeline.models.pipeline import JobStatus


# Response Schema: Processing Job Summary
class JobResponse(BaseModel):
    id: int
    filename: str
    status: JobStatus
    total_records: int
    processed_records: int
    failed_records: int
    error_log: Optional[str]
    user_id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


# Response Schema: Individual Transformed Output Record
class ProcessedRecordResponse(BaseModel):
    id: int
    job_id: int
    entity_name: str
    metric_value: float
    category: str
    processed_at: datetime

    class Config:
        from_attributes = True


# Response Schema: Paginated Query Results for Processed Records
class ProcessedDataPaginated(BaseModel):
    total_count: int
    page: int
    size: int
    records: List[ProcessedRecordResponse]