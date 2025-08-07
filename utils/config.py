"""
Configuration management for Smart Glass system
"""
import os
from pathlib import Path

# Base paths
BASE_DIR = Path(__file__).parent.parent
MODEL_DIR = BASE_DIR / "models"
LOG_DIR = BASE_DIR / "logs"

# Ensure directories exist
MODEL_DIR.mkdir(exist_ok=True)
LOG_DIR.mkdir(exist_ok=True)

# Vision Configuration
VISION_CONFIG = {
    "model_path": BASE_DIR / "models" / "yolov8n.pt",
    "camera_index": 0,
    "frame_width": 640,
    "frame_height": 480,
    "confidence_threshold": 0.5,
    "capture_timeout": 5.0  # seconds
}

# Audio Configuration
AUDIO_CONFIG = {
    "speech_rate": 150,
    "volume": 1.0,
    "voice_id": None  # Use default voice
}

# Hardware Configuration (GPIO pins for Raspberry Pi)
HARDWARE_CONFIG = {
    "ultrasonic": {
        "trig_pin": 23,
        "echo_pin": 24,
        "max_distance": 400,  # cm
        "measurement_timeout": 1.0  # seconds
    },
    "button": {
        "pin": 18,
        "debounce_delay": 0.2  # seconds
    },
    "buzzer": {
        "pin": 23,
        "beep_duration": 0.5  # seconds
    }
}

# Logging Configuration
LOGGING_CONFIG = {
    "log_file": LOG_DIR / "smart_glass.log",
    "level": "INFO",
    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    "max_bytes": 10 * 1024 * 1024,  # 10MB
    "backup_count": 5
}

# System Configuration
SYSTEM_CONFIG = {
    "mock_hardware": True,  # Set to False when running on Raspberry Pi
    "main_loop_delay": 1.0,  # seconds between cycles
    "startup_delay": 2.0,  # seconds to wait on startup
    "shutdown_timeout": 5.0  # seconds to wait for graceful shutdown
}

def get_model_path():
    """Get the path to the YOLO model file"""
    model_path = VISION_CONFIG["model_path"]
    if not model_path.exists():
        # Try alternative locations
        alternatives = [
            BASE_DIR / "vision" / "yolov8n.pt",
            # BASE_DIR / "illustration" / "yolov8n.pt",
            # BASE_DIR / "yolov8n.pt"
        ]
        for alt_path in alternatives:
            if alt_path.exists():
                return str(alt_path)
        raise FileNotFoundError(f"YOLO model not found. Searched: {model_path}, {alternatives}")
    return str(model_path)

def is_raspberry_pi():
    """Check if running on Raspberry Pi"""
    try:
        with open('/proc/device-tree/model', 'r') as f:
            return 'raspberry pi' in f.read().lower()
    except:
        return False

# Auto-detect hardware environment
if is_raspberry_pi():
    SYSTEM_CONFIG["mock_hardware"] = False
