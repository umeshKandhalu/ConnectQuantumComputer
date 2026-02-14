#!/bin/bash
# Environment Variables for Quantum IoT Anomaly Detection

# ThingsBoard Configuration
export THINGSBOARD_URL="https://tb.piltismart.com"  # Replace with your ThingsBoard URL
export THINGSBOARD_TOKEN=""                         # Optional: Manually provided JWT token
export THINGSBOARD_USERNAME="umesh@piltismart.com"                      # New: Your ThingsBoard Email/Username
export THINGSBOARD_PASSWORD="123456"                      # New: Your ThingsBoard Password

# IBM Quantum Configuration
export IBM_QUANTUM_TOKEN="0yFtcjes5kG2jHPK9bEHjtNgG4eievvfxdyHkP1QUMCD"
export IBM_QUANTUM_CHANNEL="ibm_quantum_platform"      # Updated per library error message
export IBM_BACKEND_NAME="ibmq_qasm_simulator"         # Use Simulator API
