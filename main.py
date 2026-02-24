import threading
import time
import random
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(
    title="Apple VE Mock: Video Hardware Simulator",
    description="REST API wrapper controlling a mocked C++ camera sensor and video encoder."
)

# --- Mocked Hardware Backend ---
class MockCameraHardware:
    def __init__(self):
        self.is_powered_on = False
        self.resolution = "1080p"
        self.framerate = 30
        self.lock = threading.Lock() # Prevents race conditions during hardware state changes

    def toggle_power(self, state: bool):
        with self.lock:
            if self.is_powered_on == state:
                return f"Hardware power state is already {state}."
            
            # Simulate hardware boot-up/spin-down latency
            time.sleep(0.5) 
            self.is_powered_on = state
            return f"Hardware power state changed to: {state}."

    def configure_sensor(self, resolution: str, framerate: int):
        with self.lock:
            if not self.is_powered_on:
                raise Exception("Cannot configure sensor: Hardware is powered off.")
            
            valid_resolutions = ["720p", "1080p", "4K"]
            if resolution not in valid_resolutions:
                raise ValueError(f"Invalid resolution. Supported: {valid_resolutions}")
            
            if framerate <= 0 or framerate > 120:
                raise ValueError("Framerate must be between 1 and 120.")

            self.resolution = resolution
            self.framerate = framerate
            # Simulate I2C/SPI configuration time to the hardware
            time.sleep(0.2) 
            return "Sensor configured successfully."

    def capture_frame(self):
        with self.lock:
            if not self.is_powered_on:
                raise Exception("Cannot capture: Hardware is powered off.")
            
            # Simulate grabbing a frame buffer from the hardware
            time.sleep(1.0 / self.framerate) 
            
            # Generate a mock "frame" payload
            mock_payload_size = random.randint(1000, 5000) if self.resolution != "4K" else random.randint(8000, 15000)
            return {
                "timestamp": time.time(),
                "resolution": self.resolution,
                "fps_target": self.framerate,
                "payload_bytes": mock_payload_size,
                "status": "FRAME_CAPTURED"
            }

# Instantiate the mocked hardware
hardware_sim = MockCameraHardware()

# --- Pydantic Models for API Validation ---
class PowerRequest(BaseModel):
    power_on: bool = Field(..., description="Set to true to power on, false to power off.")

class ConfigRequest(BaseModel):
    resolution: str = Field(..., example="1080p", description="Target resolution (720p, 1080p, 4K)")
    framerate: int = Field(..., example=60, description="Target frames per second (1-120)")

# --- API Endpoints ---
@app.post("/hardware/power", tags=["Lifecycle"])
def set_power_state(req: PowerRequest):
    return {"status": hardware_sim.toggle_power(req.power_on)}

@app.post("/hardware/configure", tags=["Configuration"])
def configure_hardware(req: ConfigRequest):
    try:
        status = hardware_sim.configure_sensor(req.resolution, req.framerate)
        return {"status": status, "current_config": {"res": req.resolution, "fps": req.framerate}}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/hardware/capture", tags=["Data Pipeline"])
def get_video_frame():
    try:
        frame_data = hardware_sim.capture_frame()
        return {"data": frame_data}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))