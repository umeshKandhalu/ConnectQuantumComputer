# Hybrid IoT Quantum Anomaly Detection

This project implements a microservice that fetches IoT temperature data from ThingsBoard, processes it, and uses a **Real IBM Quantum Computer** to score anomalies based on a variational quantum circuit.

## Features
- **FastAPI Backend**: Async job submission and status polling.
- **ThingsBoard Integration**: Fetches real telemetry data.
- **Qiskit Runtime**: Submits circuits to IBM Quantum hardware (Sampler primitive).
- **Hybrid Workflow**: Classical preprocessing -> Quantum Encoding -> Quantum Measurement.

## Prerequisites
- Python 3.9+
- IBM Quantum Account (API Token)
- ThingsBoard Account (URL + Token)

## Setup

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure Environment**:
   Edit `setup_env.sh` and add your credentials:
   ```bash
   export THINGSBOARD_URL="http://demo.thingsboard.io"
   export THINGSBOARD_TOKEN="YOUR_TOKEN"
   export IBM_QUANTUM_TOKEN="YOUR_IBM_TOKEN"
   export IBM_BACKEND_NAME="ibm_brisbane" # or leave default
   ```

3. **Run the Server**:
   ```bash
   source setup_env.sh
   uvicorn app.main:app --reload
   ```

### 3. Run the Flutter UI
   Open a new terminal:
   ```bash
   cd ui
   flutter run -d chrome  # For Web
   # or
   flutter run -d macos   # For macOS Desktop
   ```

## API Usage

### 1. Submit a Job

```bash
curl -X POST http://localhost:8000/jobs/submit \
  -H "Content-Type: application/json" \
  -d '{"device_id": "Device A", "window_size": 10}'
```
Response:
```json
{"job_id": "uuid...", "status": "QUEUED"}
```

### 2. Check Status
```bash
curl http://localhost:8000/jobs/status/{job_id}
```
Response:
```json
{"job_id": "...", "status": "RUNNING_QUANTUM", "quantum_job_id": "..."}
```

### 3. Get Result
```bash
curl http://localhost:8000/jobs/result/{job_id}
```
Response:
```json
{
  "job_id": "...",
  "status": "COMPLETED",
  "similarity_score": 0.95,
  "anomaly": false,
  "quantum_metadata": {...}
}
```

## Architecture
- `app/services/thingsboard.py`: Data ingestion & normalization.
- `app/services/quantum.py`: Qiskit Runtime integration.
- `app/services/jobs.py`: In-memory job state management.
- `app/main.py`: FastAPI routes and background worker.

## Limitations
- **Queue Time**: Real quantum hardware has queues. Jobs may take minutes or hours.
- **Noise**: NISQ devices are noisy. The anomaly score is probabilistic.
