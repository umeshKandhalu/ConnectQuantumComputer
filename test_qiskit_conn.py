import os
from qiskit_ibm_runtime import QiskitRuntimeService

token = "0yFtcjes5kG2jHPK9bEHjtNgG4eievvfxdyHkP1QUMCD"
print("Attempting to connect to IBM Quantum...")
try:
    service = QiskitRuntimeService(channel="ibm_quantum", token=token)
    print("Successfully connected!")
    print("Available backends:", [b.name for b in service.backends()])
except Exception as e:
    print(f"Failed to connect: {e}")
