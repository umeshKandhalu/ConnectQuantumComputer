from pydantic import BaseModel
from typing import Optional, Dict, Any, List

class JobRequest(BaseModel):
    device_id: str
    window_size: int = 10

class JobResponse(BaseModel):
    job_id: str
    status: str
    message: str = "Job submitted successfully"

class JobStatusResponse(BaseModel):
    job_id: str
    status: str
    quantum_job_id: Optional[str] = None
    created_at: Optional[str] = None

class JobResultResponse(BaseModel):
    job_id: str
    status: str
    similarity_score: Optional[float] = None
    anomaly: Optional[bool] = None
    quantum_metadata: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    data_points: Optional[List[float]] = None
    features: Optional[List[float]] = None
    baseline_features: Optional[List[float]] = None
    feature_delta: Optional[List[float]] = None
    device_name: Optional[str] = None
