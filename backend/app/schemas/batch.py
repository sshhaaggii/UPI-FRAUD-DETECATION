from typing import Optional, List
from pydantic import BaseModel


class BatchJobResponse(BaseModel):
    job_id: str
    filename: str
    status: str
    message: str


class BatchJobStatusResponse(BaseModel):
    job_id: str
    filename: str
    status: str  # PENDING, PROCESSING, COMPLETED, FAILED
    total_rows: int
    processed_rows: int
    valid_rows: int
    error_rows: int
    flagged_fraud_count: int
    errors: List[str]
    created_at: str
    completed_at: Optional[str] = None
