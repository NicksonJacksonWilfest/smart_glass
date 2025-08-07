"""
Improved object detection module with error handling and resource management
"""
import cv2
import torch
import numpy as np
from ultralytics import YOLO
import time
from contextlib import contextmanager
try:
    from ..utils.config import VISION_CONFIG, get_model_path
    from ..utils.logger import setup_logger
except ImportError:
    # Fallback for direct execution
    import sys
    from pathlib import Path
    sys.path.append(str(Path(__file__).parent.parent))
    from utils.config import VISION_CONFIG, get_model_path
    from utils.logger import setup_logger

logger = setup_logger(__name__)

# Global model instance (loaded once)
_model = None

def load_model():
    """Load YOLO model with error handling"""
    global _model
    if _model is None:
        try:
            model_path = get_model_path()
            logger.info(f"Loading YOLO model from: {model_path}")
            
            # Force NumPy availability check before loading model
            import numpy as np
            test_array = np.array([1, 2, 3])  # Ensure NumPy is working
            
            _model = YOLO(model_path)
            
            # Warm up the model with a dummy inference to prevent runtime issues
            dummy_frame = np.zeros((640, 640, 3), dtype=np.uint8)
            _ = _model(dummy_frame, verbose=False)
            
            logger.info("YOLO model loaded and warmed up successfully")
        except Exception as e:
            logger.error(f"Failed to load YOLO model: {e}")
            raise
    return _model

@contextmanager
def camera_context(camera_index=None, timeout=None):
    """Context manager for camera operations"""
    camera_index = camera_index or VISION_CONFIG["camera_index"]
    timeout = timeout or VISION_CONFIG["capture_timeout"]
    
    cap = None
    try:
        logger.debug(f"Opening camera {camera_index}")
        cap = cv2.VideoCapture(camera_index)
        
        if not cap.isOpened():
            raise RuntimeError(f"Failed to open camera {camera_index}")
        
        # Set camera properties
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, VISION_CONFIG["frame_width"])
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, VISION_CONFIG["frame_height"])
        
        # Set timeout for capture operations
        cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        yield cap
        
    except Exception as e:
        logger.error(f"Camera error: {e}")
        raise
    finally:
        if cap is not None:
            cap.release()
            logger.debug("Camera released")

def capture_frame(cap, max_retries=3):
    """Capture a single frame with retries"""
    for attempt in range(max_retries):
        ret, frame = cap.read()
        if ret and frame is not None:
            return frame
        logger.warning(f"Frame capture attempt {attempt + 1} failed")
        time.sleep(0.1)
    
    raise RuntimeError("Failed to capture frame after all retries")

def detect_objects(confidence_threshold=None, return_details=False):
    """
    Detect objects in a single camera frame
    
    Args:
        confidence_threshold: Minimum confidence for detections
        return_details: If True, return detailed detection info
        
    Returns:
        List of detected object labels or detailed detection info
    """
    confidence_threshold = confidence_threshold or VISION_CONFIG["confidence_threshold"]
    detected_objects = []
    
    try:
        # Load model
        model = load_model()
        
        # Capture frame
        with camera_context() as cap:
            frame = capture_frame(cap)
            logger.debug(f"Captured frame: {frame.shape}")
            
            # Run detection with error handling for NumPy issues
            try:
                results = model(frame, conf=confidence_threshold, verbose=False)
            except Exception as inference_error:
                if "numpy" in str(inference_error).lower() or "not available" in str(inference_error).lower():
                    logger.warning(f"NumPy/inference error, retrying: {inference_error}")
                    # Force garbage collection and retry
                    import gc
                    gc.collect()
                    time.sleep(0.1)
                    results = model(frame, conf=confidence_threshold, verbose=False)
                else:
                    raise inference_error
            
            if not results or len(results) == 0:
                logger.info("No objects detected")
                return detected_objects
            
            result = results[0]
            
            if result.boxes is None or len(result.boxes) == 0:
                logger.info("No objects detected above confidence threshold")
                return detected_objects
            
            # Process detections
            for box in result.boxes:
                try:
                    cls_id = int(box.cls[0])
                    confidence = float(box.conf[0])
                    label = model.names[cls_id]
                    
                    if return_details:
                        # Get bounding box coordinates
                        x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                        detected_objects.append({
                            'label': label,
                            'confidence': confidence,
                            'bbox': [int(x1), int(y1), int(x2), int(y2)]
                        })
                    else:
                        detected_objects.append(label)
                        
                    logger.debug(f"Detected: {label} (confidence: {confidence:.2f})")
                    
                except Exception as e:
                    logger.warning(f"Error processing detection: {e}")
                    continue
            
            logger.info(f"Successfully detected {len(detected_objects)} objects")
            
    except Exception as e:
        logger.error(f"Object detection failed: {e}")
        # Return empty list on error instead of raising
        return []
    
    return detected_objects

def get_primary_object(detected_objects):
    """Get the most likely primary object from detections"""
    if not detected_objects:
        return None
    
    # If detailed results, sort by confidence
    if isinstance(detected_objects[0], dict):
        sorted_objects = sorted(detected_objects, key=lambda x: x['confidence'], reverse=True)
        return sorted_objects[0]['label']
    
    # For simple list, return first object
    return detected_objects[0]

def test_camera():
    """Test camera functionality"""
    try:
        with camera_context() as cap:
            frame = capture_frame(cap)
            logger.info(f"Camera test successful. Frame shape: {frame.shape}")
            return True
    except Exception as e:
        logger.error(f"Camera test failed: {e}")
        return False

if __name__ == "__main__":
    # Test the detection system
    logger.info("Testing object detection system...")
    
    if test_camera():
        objects = detect_objects(return_details=True)
        if objects:
            print(f"Detected objects: {objects}")
        else:
            print("No objects detected")
    else:
        print("Camera test failed")