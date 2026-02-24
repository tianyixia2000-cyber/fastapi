import pytest
from fastapi.testclient import TestClient

# Import the FastAPI app and the mock hardware instance from our main file
from main import app, hardware_sim

client = TestClient(app)

# --- Fixtures ---
@pytest.fixture(autouse=True)
def reset_hardware_state():
    """
    Ensure each test starts with a clean hardware state.
    This prevents tests from interfering with each other (Test Isolation).
    """
    hardware_sim.is_powered_on = False
    hardware_sim.resolution = "1080p"
    hardware_sim.framerate = 30
    yield # Run the test

# --- Happy Path Tests ---
def test_full_hardware_lifecycle():
    """Test the expected sequence: Power On -> Configure -> Capture"""
    
    # 1. Power On
    response = client.post("/hardware/power", json={"power_on": True})
    assert response.status_code == 200
    assert "changed to: True" in response.json()["status"]

    # 2. Configure Sensor
    response = client.post("/hardware/configure", json={"resolution": "4K", "framerate": 60})
    assert response.status_code == 200
    assert response.json()["current_config"]["res"] == "4K"
    assert response.json()["current_config"]["fps"] == 60

    # 3. Capture Frame
    response = client.get("/hardware/capture")
    assert response.status_code == 200
    data = response.json()["data"]
    assert data["resolution"] == "4K"
    assert data["fps_target"] == 60
    assert data["status"] == "FRAME_CAPTURED"
    assert "payload_bytes" in data

# --- Negative & Boundary Tests ---
def test_configure_while_powered_off():
    """Verify the API rejects configuration commands when hardware is off."""
    response = client.post("/hardware/configure", json={"resolution": "1080p", "framerate": 30})
    
    # Expecting a 400 Bad Request because hardware is off
    assert response.status_code == 400
    assert "Hardware is powered off" in response.json()["detail"]

def test_capture_while_powered_off():
    """Verify the API rejects capture commands when hardware is off."""
    response = client.get("/hardware/capture")
    
    assert response.status_code == 400
    assert "Hardware is powered off" in response.json()["detail"]

def test_invalid_resolution_input():
    """Verify Pydantic/API validation catches unsupported hardware configurations."""
    # First, power it on so it doesn't fail the power check
    client.post("/hardware/power", json={"power_on": True})
    
    # Attempt to set an unsupported resolution
    response = client.post("/hardware/configure", json={"resolution": "8K", "framerate": 60})
    
    assert response.status_code == 400
    assert "Invalid resolution" in response.json()["detail"]

def test_invalid_framerate_boundary():
    """Verify API rejects out-of-bounds framerates."""
    client.post("/hardware/power", json={"power_on": True})
    
    # Attempt to set a framerate > 120
    response = client.post("/hardware/configure", json={"resolution": "1080p", "framerate": 144})
    
    assert response.status_code == 400
    assert "Framerate must be between 1 and 120" in response.json()["detail"]