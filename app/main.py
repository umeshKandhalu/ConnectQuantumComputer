import os
import asyncio
from fastapi import FastAPI, BackgroundTasks, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

from app.models import JobRequest, JobResponse, JobStatusResponse, JobResultResponse
from app.services.thingsboard import ThingsBoardClient
from app.services.quantum import QuantumService
from app.services.jobs import JobManager

# Load environment variables
load_dotenv()

import logging
logging.basicConfig(
    filename='backend.log',
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Hybrid IoT Quantum Anomaly Detection")

# Add CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Services
# In a real app we might use Dependency Injection
tb_client = ThingsBoardClient(
    base_url=os.getenv("THINGSBOARD_URL", "http://demo.thingsboard.io"),
    token=os.getenv("THINGSBOARD_TOKEN"),
    username=os.getenv("THINGSBOARD_USERNAME"),
    password=os.getenv("THINGSBOARD_PASSWORD")
)

# Attempt login if token is not provided
if not tb_client.token and tb_client.username:
    if not tb_client.login():
        print("ThingsBoard login failed. Some features may be restricted or use mock data.")
    else:
        # Update token if login succeeded
        pass
elif not tb_client.token:
    print("Warning: No ThingsBoard token or credentials provided. Using mock mode.")
    tb_client.token = "mock_token"

quantum_service = QuantumService()
job_manager = JobManager()

async def process_job(job_id: str, device_id: str, window_size: int):
    """
    Background worker process:
    1. Fetch data from ThingsBoard
    2. Preprocess features
    3. Submit to Quantum Backend
    4. Poll/Wait for result (simulated or real wait)
    """
    logger.info(f"[{job_id}] processing started for device {device_id}")
    try:
        job_manager.update_status(job_id, "FETCHING_DATA")
        
        # 1. Fetch Data (Today)
        data = tb_client.fetch_telemetry(device_id, window_size)
        if not data:
            logger.error(f"[{job_id}] Failed to fetch telemetry data")
            job_manager.set_error(job_id, "Failed to fetch telemetry data")
            return

        # 2. Fetch History (Last 10 Days) to compare "Today" vs "Normal"
        job_manager.update_status(job_id, "FETCHING_HISTORY")
        history_data = tb_client.fetch_historical_data(device_id, days=10, window_size=window_size)
        
        # Calculate features for today
        job_manager.update_status(job_id, "CALCULATING_FEATURES")
        features_today = tb_client.extract_features(data)
        norm_features_today = tb_client.normalize_features(features_today)
        
        # Calculate features for history
        history_features = []
        history_raw_features = []
        for day_data in history_data:
            feat = tb_client.extract_features(day_data)
            history_raw_features.append(feat)
            norm_feat = tb_client.normalize_features(feat)
            history_features.append(norm_feat)
            
        # Compute Baseline (Average of Normalized Features) for Quantum
        if history_features:
            avg_features = [sum(x)/len(history_features) for x in zip(*history_features)]
            # Compute Raw Baseline for UI Display
            avg_raw_features = [sum(x)/len(history_raw_features) for x in zip(*history_raw_features)]
        else:
            avg_features = norm_features_today # Fallback
            avg_raw_features = features_today
            
        # Compute Delta (Absolute Difference)
        # This represents the DEVIATION from Normal Behavior (Normalized for Quantum)
        feature_delta = [abs(t - a) for t, a in zip(norm_features_today, avg_features)]
        
        logger.info(f"[{job_id}] Today (Norm): {norm_features_today}")
        logger.info(f"[{job_id}] Baseline (Norm): {avg_features}")
        logger.info(f"[{job_id}] Delta: {feature_delta}")
        
        job_manager.update_status(job_id, "PREPARING_QUANTUM")
        
        try:
            # 2. Submit to Quantum (Submit the DELTA)
            # We use to_thread because these are blocking synchronous calls
            q_job_id = await asyncio.to_thread(quantum_service.submit_job, feature_delta)
            
            job_manager.update_status(job_id, "SUBMITTING_QUANTUM", quantum_job_id=q_job_id)
            logger.info(f"[{job_id}] Quantum job submitted: {q_job_id}")
            
            # 3. Handle Completion
            max_retries = 30 # 30 * 10s = 5 mins
            for _ in range(max_retries):
                # Update status to Executing while waiting
                job_manager.update_status(job_id, "EXECUTING_QUANTUM", quantum_job_id=q_job_id)
                status = await asyncio.to_thread(quantum_service.get_job_status, q_job_id)
                logger.info(f"[{job_id}] Q-Status: {status}")
                
                if status in ["DONE", "COMPLETED"]:
                    result_data = await asyncio.to_thread(quantum_service.get_job_result, q_job_id)
                    score = result_data.get("similarity_score", 0.0)
                    
                    is_anomaly = score < 0.8
                    
                    # Fetch device name (can do this earlier, but doing here to keep flow)
                    dev_name = tb_client.get_device_name(device_id)
                    
                    final_result = {
                        "similarity_score": score,
                        "anomaly": is_anomaly,
                        "quantum_metadata": result_data,
                        "data_points": data,
                        "features": features_today, # Return raw features for UI
                        "device_name": dev_name,
                        "baseline_features": avg_raw_features, # RAW baseline for UI comparison
                        "feature_delta": feature_delta # Quantum Deviation
                    }
                    final_result = {
                        "similarity_score": score,
                        "anomaly": is_anomaly,
                        "quantum_metadata": result_data,
                        "data_points": data,
                        "features": features_today, # Return raw features for UI
                        "device_name": dev_name,
                        "baseline_features": avg_raw_features, # RAW baseline for UI comparison
                        "feature_delta": feature_delta # Quantum Deviation
                    }
                    job_manager.update_status(job_id, "ANALYZING_RESULTS")
                    await asyncio.sleep(1) # Brief pause for UI to show "Analyzing"
                    job_manager.set_result(job_id, final_result)
                    logger.info(f"[{job_id}] Completed. Score: {score}")
                    return
                    
                elif status in ["ERROR", "FAILED", "CANCELLED"]:
                    job_manager.set_error(job_id, f"Quantum job failed with status: {status}")
                    logger.error(f"[{job_id}] Quantum job failed: {status}")
                    return
                
                await asyncio.sleep(10)
            
            logger.warning(f"[{job_id}] Timed out waiting for quantum result.")
            
        except Exception as e:
            logger.error(f"[{job_id}] Quantum submission/execution failed: {str(e)}")
            job_manager.set_error(job_id, f"Quantum submission/execution failed: {str(e)}")

    except Exception as e:
        logger.error(f"Error processing job {job_id}: {e}")
        job_manager.set_error(job_id, f"Internal error: {str(e)}")


@app.post("/jobs/submit", response_model=JobResponse)
async def submit_job(request: JobRequest, background_tasks: BackgroundTasks):
    """
    Submits an anomaly detection job.
    """
    job_id = job_manager.create_job(request.device_id)
    
    # Hand off to background worker
    background_tasks.add_task(process_job, job_id, request.device_id, request.window_size)
    
    return JobResponse(job_id=job_id, status="QUEUED")

@app.get("/jobs/status/{job_id}", response_model=JobStatusResponse)
async def get_job_status(job_id: str):
    job = job_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
        
    return JobStatusResponse(
        job_id=job_id,
        status=job["status"],
        quantum_job_id=job.get("quantum_job_id"),
        created_at=job.get("created_at")
    )

@app.get("/jobs/result/{job_id}", response_model=JobResultResponse)
async def get_job_result(job_id: str):
    job = job_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
        
    if job["status"] == "FAILED":
        return JobResultResponse(
            job_id=job_id,
            status="FAILED",
            error=job.get("error")
        )
        
    if job["status"] != "COMPLETED":
         # Return partial status if requested, or just indicate not ready
         # The model allows optionals
         return JobResultResponse(job_id=job_id, status=job["status"])
         
    result = job.get("result", {})
    return JobResultResponse(
        job_id=job_id,
        status="COMPLETED",
        similarity_score=result.get("similarity_score"),
        anomaly=result.get("anomaly"),
        quantum_metadata=result.get("quantum_metadata"),
        data_points=result.get("data_points"),
        features=result.get("features"),
        baseline_features=result.get("baseline_features"),
        feature_delta=result.get("feature_delta"),
        device_name=result.get("device_name")
    )

@app.get("/")
def read_root():
    return {"message": "Quantum IoT Anomaly Detection API is running"}
