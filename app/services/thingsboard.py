import os
import requests
import statistics
import math
from typing import List, Dict, Any, Optional

class ThingsBoardClient:
    def __init__(self, base_url: str, token: str = None, username: str = None, password: str = None):
        self.base_url = base_url.rstrip('/')
        self.token = token
        self.username = username
        self.password = password
        self.feature_keys = ["temperature"] # We focus on temperature for this anomaly detection

    def login(self) -> bool:
        """
        Authenticates with ThingsBoard using username and password to get a JWT token.
        """
        if not self.username or not self.password:
            print("Username or password not provided for ThingsBoard login.")
            return False

        url = f"{self.base_url}/api/auth/login"
        payload = {
            "username": self.username,
            "password": self.password
        }
        
        try:
            print(f"Attempting to login to ThingsBoard at {self.base_url}...")
            response = requests.post(url, json=payload, timeout=10)
            response.raise_for_status()
            data = response.json()
            self.token = data.get("token")
            if self.token:
                print("Successfully authenticated with ThingsBoard.")
                return True
            else:
                print("Login successful but no token found in response.")
                return False
        except Exception as e:
            print(f"Error authenticating with ThingsBoard: {e}")
            return False

    def get_device_name(self, device_id: str) -> str:
        """
        Fetches the device name from ThingsBoard.
        """
        # Mock Mode
        if self.token == "mock_token":
            return f"Quantum Sensor (Mock {device_id[:4]})"
            
        url = f"{self.base_url}/api/device/{device_id}"
        headers = {"X-Authorization": f"Bearer {self.token}"}
        
        try:
            response = requests.get(url, headers=headers, timeout=5)
            response.raise_for_status()
            data = response.json()
            return data.get("name", device_id)
        except Exception as e:
            print(f"Error fetching device name: {e}")
            return f"Device {device_id[:8]}..."

    def fetch_telemetry(self, device_id: str, window_size: int = 10) -> Optional[List[float]]:
        """
        Fetches the last N temperature readings for a device.
        Values are returned as a list of floats.
        """
        url = f"{self.base_url}/api/plugins/telemetry/DEVICE/{device_id}/values/timeseries"
        
        # We need to fetch 'limit' points. ThingsBoard API requires start/end time or limit.
        # However, the standard /values/timeseries endpoint often needs keys.
        # A simpler approach for the specific 'latest' values might be different, 
        # but let's assume we use the standard timeseries API with a limit if available,
        # or calculate a rough start time.
        
        # Actually, for simplicity and standard TB API usage without complex time calc:
        # GET /api/plugins/telemetry/{entityType}/{entityId}/values/timeseries?keys=temperature&startTs={startTs}&endTs={endTs}
        # But to receive the *last* N, it's easier to ask for a wide window and slice, or use the 'limit' param if supported by the specific TB version.
        # Many TB versions support 'limit' directly in websocket or some API calls, but strict REST usually needs time.
        # Let's use a simulated "last 24 hours" window to ensure we get data, then take the last N.
        
        import time
        end_ts = int(time.time() * 1000)
        start_ts = end_ts - (24 * 60 * 60 * 1000) # last 24h
        
        params = {
            "keys": "temperature",
            "startTs": start_ts,
            "endTs": end_ts,
            "limit": window_size,
            "orderBy": "DESC" # Ensure we get the latest
        }
        
        headers = {"X-Authorization": f"Bearer {self.token}"}
        
        try:
            # Check for mock token to avoid unnecessary network calls
            if self.token == "mock_token":
                print(f"Using mock data for device {device_id}")
                return self._generate_mock_data(window_size)

            response = requests.get(url, params=params, headers=headers, timeout=5)
            response.raise_for_status()
            data = response.json()
            
            if "temperature" not in data:
                print(f"No temperature data found for {device_id}, using mock.")
                return self._generate_mock_data(window_size)
                
            # Re-process to be sure of order
            points = sorted(data["temperature"], key=lambda x: x["ts"])
            values = [float(pt["value"]) for pt in points]
            
            # Take last window_size
            return values[-window_size:]
            
        except Exception as e:
            print(f"Error fetching data from ThingsBoard: {e}. Using mock data.")
            return self._generate_mock_data(window_size)

    def fetch_historical_data(self, device_id: str, days: int = 10, window_size: int = 10) -> List[List[float]]:
        """
        Fetches data for the same time window for the past 'days'.
        Returns a list of lists: [ [day1_data], [day2_data], ... ]
        """
        history_data = []
        import time
        
        # If mock mode, generate standard normal data
        if self.token == "mock_token":
            for _ in range(days):
                history_data.append(self._generate_mock_data(window_size, base_temp=22.0, noise=0.5))
            return history_data

        now_ms = int(time.time() * 1000)
        day_ms = 24 * 60 * 60 * 1000
        # Assume window duration is small (e.g. 1 min per point * 10 points = 10 mins = 600000ms)
        # But we request by limit, so endTs is enough.
        
        for d in range(1, days + 1):
            target_end_ts = now_ms - (d * day_ms)
            # 1 hour window to find 10 points
            target_start_ts = target_end_ts - (60 * 60 * 1000) 
            
            url = f"{self.base_url}/api/plugins/telemetry/DEVICE/{device_id}/values/timeseries"
            params = {
                "keys": "temperature",
                "startTs": target_start_ts,
                "endTs": target_end_ts,
                "limit": window_size,
                "orderBy": "DESC"
            }
            headers = {"X-Authorization": f"Bearer {self.token}"}
            
            try:
                response = requests.get(url, params=params, headers=headers, timeout=5)
                # If fail, use mock or empty? Better to use mock to avoid crashing alg
                if response.status_code != 200:
                    print(f"Failed to fetch history for day {d}: {response.status_code}")
                    history_data.append(self._generate_mock_data(window_size, base_temp=22.0, noise=0.5))
                    continue
                    
                data = response.json()
                if "temperature" not in data:
                    history_data.append(self._generate_mock_data(window_size, base_temp=22.0, noise=0.5))
                    continue
                    
                points = sorted(data["temperature"], key=lambda x: x["ts"])
                values = [float(pt["value"]) for pt in points]
                
                # Ensure we have enough points
                if len(values) < window_size:
                     # Pad if needed or just take what we have
                     pass
                     
                history_data.append(values[-window_size:])
                
            except Exception as e:
                print(f"Error fetching history day {d}: {e}")
                history_data.append(self._generate_mock_data(window_size, base_temp=22.0, noise=0.5))
                
        return history_data

    def _generate_mock_data(self, size: int, base_temp: float = 22.0, noise: float = 2.0) -> List[float]:
        """Generate random temperature data for testing/demo."""
        import random
        import time
        return [base_temp + random.uniform(-noise, noise) for _ in range(size)]

    def extract_features(self, data: List[float]) -> List[float]:
        """
        Extracts [mean, variance, slope] from the time series snippet.
        """
        if not data or len(data) < 2:
            return [0.0, 0.0, 0.0]
            
        mean_val = statistics.mean(data)
        try:
            variance_val = statistics.variance(data)
        except:
            variance_val = 0.0
            
        # Simple slope: (last - first) / length (basic linear trend approx)
        slope_val = (data[-1] - data[0]) / len(data)
        
        return [mean_val, variance_val, slope_val]

    def normalize_features(self, features: List[float]) -> List[float]:
        """
        Normalize features to [0, PI] for quantum rotation encoding.
        This is a heuristic normalization. 
        Temperature usually 15-30C. Variance 0-5. Slope -1 to 1.
        We map them to valid rotation angles.
        """
        # Feature 0: Mean Temp. Map 0-40C to 0-PI
        norm_mean = (max(0, min(features[0], 40)) / 40) * math.pi
        
        # Feature 1: Variance. Map 0-10 to 0-PI
        norm_var = (max(0, min(features[1], 10)) / 10) * math.pi
        
        # Feature 2: Slope. Map -2 to +2 to 0-PI
        # Shift -2 -> 0, +2 -> 4. scale to PI.
        slope_shifted = features[2] + 2
        norm_slope = (max(0, min(slope_shifted, 4)) / 4) * math.pi
        
        return [norm_mean, norm_var, norm_slope]
