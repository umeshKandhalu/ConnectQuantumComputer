import os
from typing import List, Dict, Any
import random
import uuid

# Global imports are minimized to avoid startup hang
# Qiskit is loaded lazily inside methods

class QuantumService:
    def __init__(self):
        self.service = None
        self.backend = None
        self.connected = False
        self.mock_mode = False

    def connect(self):
        """
        Authenticates with IBM Quantum using the API token from env vars.
        Falls back to Mock Mode if connection fails or times out.
        """
        if self.mock_mode or self.connected:
            return

        try:
            import os
            import concurrent.futures
            from qiskit_ibm_runtime import QiskitRuntimeService
            
            token = os.getenv("IBM_QUANTUM_TOKEN")
            channel = os.getenv("IBM_QUANTUM_CHANNEL", "ibm_quantum")
            
            if not token:
                print("Warning: IBM_QUANTUM_TOKEN not set. Using Mock Mode.")
                self.mock_mode = True
                self.connected = True
                return

            print(f"Connecting to IBM Quantum (Channel: {channel})... with 15s timeout")
            
            def _init_service():
                # Internal function to run in thread
                try:
                    from qiskit_ibm_runtime import QiskitRuntimeService
                    return QiskitRuntimeService(channel=channel, token=token)
                except Exception as e:
                    print(f"Direct connection failed: {e}. Trying default channel...")
                    try:
                        from qiskit_ibm_runtime import QiskitRuntimeService
                        return QiskitRuntimeService(channel="ibm_quantum", token=token)
                    except:
                        return None

            # Use an executor but DON'T wait on context exit if it hangs
            # We use a one-off executor and don't join it if it times out
            executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
            future = executor.submit(_init_service)
            try:
                self.service = future.result(timeout=15)
                if self.service is None:
                    raise Exception("Failed to initialize service")
            except concurrent.futures.TimeoutError:
                print("IBM Quantum connection timed out (15s). Falling back to Mock Mode.")
                self.mock_mode = True
                self.connected = True
                # We don't shutdown(wait=True) here to avoid the hang
                executor.shutdown(wait=False)
                return
            except Exception as e:
                print(f"IBM Quantum connection failed: {e}. Falling back to Mock Mode.")
                self.mock_mode = True
                self.connected = True
                executor.shutdown(wait=False)
                return
            
            executor.shutdown(wait=False)

            backend_name = os.getenv("IBM_BACKEND_NAME", "ibmq_qasm_simulator")
            print(f"Searching for backend: {backend_name}")
            
            try:
                self.backend = self.service.backend(backend_name)
            except:
                print(f"Backend {backend_name} not found.")
                if "simulator" in backend_name:
                     print("Searching for available simulator...")
                     sims = self.service.backends(simulator=True)
                     if sims:
                         self.backend = sims[0]
                         print(f"Found simulator: {self.backend.name}")
                     else:
                         raise Exception("No simulator backend available")
                else:
                    self.backend = self.service.least_busy(simulator=False, operational=True)
                
            print(f"Connected to IBM Quantum backend: {self.backend.name}")
            self.connected = True
            self.mock_mode = False
            
        except Exception as e:
            print(f"Quantum initialization error: {e}. Switching to Mock Mode.")
            self.mock_mode = True
            self.connected = True

    def build_circuit(self, features: List[float]):
        """
        Constructs the deviation analysis circuit.
        """
        try:
            from qiskit import QuantumCircuit
        except ImportError:
            return None

        if self.mock_mode:
            return None
            
        num_qubits = len(features)
        circuit = QuantumCircuit(num_qubits)
        
        # Encoding: RY rotation by the delta value
        for i in range(num_qubits):
            # Scale if needed, but we assumed normalization to [0, PI] in main.py
            circuit.ry(features[i], i)
            
        circuit.measure_all()
        return circuit

    def submit_job(self, features: List[float]) -> str:
        if not self.connected:
            self.connect()
            
        if self.mock_mode:
            mock_id = f"mock_{uuid.uuid4()}"
            print(f"Submitted MOCK job {mock_id}")
            return mock_id

        try:
            import concurrent.futures
            from qiskit_ibm_runtime import Sampler, Options
            circuit = self.build_circuit(features)
            
            options = Options()
            options.resilience_level = 1 
            options.optimization_level = 1
            
            sampler = Sampler(backend=self.backend, options=options)
            
            def _run_job():
                return sampler.run(circuits=[circuit])

            # Run with timeout to prevent hang
            executor = concurrent.futures.ThreadPoolExecutor(max_workers=1)
            future = executor.submit(_run_job)
            
            try:
                job = future.result(timeout=15)
                print(f"Submitted job {job.job_id()} to {self.backend.name}")
                executor.shutdown(wait=False)
                return job.job_id()
            except concurrent.futures.TimeoutError:
                print("Job submission timed out (15s). Switching to mock.")
                self.mock_mode = True
                executor.shutdown(wait=False) # Don't wait for stuck thread
                return self.submit_job(features)
                
        except ImportError:
            print("Qiskit libraries missing for real submission. Switching to mock.")
            self.mock_mode = True
            return self.submit_job(features)
        except Exception as e:
            print(f"Real submission failed: {e}. Switching to mock.")
            self.mock_mode = True
            return self.submit_job(features)

    def get_job_status(self, job_id: str) -> str:
        if not self.connected: 
            self.connect()
            
        if self.mock_mode or job_id.startswith("mock_"):
            return "COMPLETED"
            
        try:
            job = self.service.job(job_id)
            return job.status().name
        except Exception as e:
            print(f"Error fetching job {job_id}: {e}")
            return "UNKNOWN"

    def get_job_result(self, job_id: str) -> Dict[str, Any]:
        if not self.connected:
            self.connect()
            
        if self.mock_mode or job_id.startswith("mock_"):
            # Return random score mostly "Normal" (high probability)
            # Anomaly < 0.8
            # In new logic: Small delta -> High Score (Normal)
            # Large delta -> Low Score (Anomaly)
            # Let's simulate based on "feature_delta" if we had it, but we don't here.
            # Just random for mock is fine.
            score = random.uniform(0.85, 0.99)
            if random.random() < 0.3: # 30% chance of anomaly
                score = random.uniform(0.1, 0.7)
                
            return {
                "similarity_score": score,
                "quantum_metadata": {"backend_name": "Mock Simulator"},
                "mock": True
            }
            
        try:
            job = self.service.job(job_id)
            result = job.result()
            quasi_dist = result.quasi_dists[0]
            score = quasi_dist.get(0, 0.0) 
            return {
                "similarity_score": score,
                "raw_dist": quasi_dist
            }
        except Exception as e:
            print(f"Error getting result for {job_id}: {e}")
            return {}
