from typing import Dict, Any, Optional
import uuid
from datetime import datetime

class JobManager:
    def __init__(self):
        # Dictionary to store job metadata
        # Key: internal_job_id
        # Value: { 
        #   "status": "SUBMITTED" | "QUEUED" | "RUNNING" | "COMPLETED" | "FAILED",
        #   "quantum_job_id": str,
        #   "device_id": str,
        #   "created_at": datetime,
        #   "result": dict,
        #   "error": str
        # }
        self.jobs: Dict[str, Dict[str, Any]] = {}

    def create_job(self, device_id: str) -> str:
        """Creates a new job entry and returns the internal ID."""
        job_id = str(uuid.uuid4())
        self.jobs[job_id] = {
            "status": "SUBMITTED",
            "device_id": device_id,
            "created_at": datetime.now().isoformat(),
            "quantum_job_id": None,
            "result": None,
            "error": None
        }
        return job_id

    def update_status(self, job_id: str, status: str, quantum_job_id: Optional[str] = None):
        if job_id in self.jobs:
            self.jobs[job_id]["status"] = status
            if quantum_job_id:
                self.jobs[job_id]["quantum_job_id"] = quantum_job_id

    def set_result(self, job_id: str, result: Dict[str, Any]):
        if job_id in self.jobs:
            self.jobs[job_id]["status"] = "COMPLETED"
            self.jobs[job_id]["result"] = result

    def set_error(self, job_id: str, error: str):
        if job_id in self.jobs:
            self.jobs[job_id]["status"] = "FAILED"
            self.jobs[job_id]["error"] = error

    def get_job(self, job_id: str) -> Optional[Dict[str, Any]]:
        return self.jobs.get(job_id)
