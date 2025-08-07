"""
Ultrasonic distance sensor module with mock implementation for development
"""
import time
import random
try:
    from ..utils.config import HARDWARE_CONFIG, SYSTEM_CONFIG
    from ..utils.logger import setup_logger
except ImportError:
    # Fallback for direct execution
    import sys
    from pathlib import Path
    sys.path.append(str(Path(__file__).parent.parent))
    from utils.config import HARDWARE_CONFIG, SYSTEM_CONFIG
    from utils.logger import setup_logger

logger = setup_logger(__name__)

# Hardware initialization
_gpio_initialized = False

def _init_gpio():
    """Initialize GPIO for ultrasonic sensor"""
    global _gpio_initialized
    
    if _gpio_initialized:
        return
    
    if not SYSTEM_CONFIG["mock_hardware"]:
        try:
            import RPi.GPIO as GPIO
            
            trig_pin = HARDWARE_CONFIG["ultrasonic"]["trig_pin"]
            echo_pin = HARDWARE_CONFIG["ultrasonic"]["echo_pin"]
            
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(trig_pin, GPIO.OUT)
            GPIO.setup(echo_pin, GPIO.IN)
            
            logger.info(f"Ultrasonic sensor initialized (TRIG: {trig_pin}, ECHO: {echo_pin})")
            _gpio_initialized = True
            
        except ImportError:
            logger.warning("RPi.GPIO not available, falling back to mock mode")
            SYSTEM_CONFIG["mock_hardware"] = True
        except Exception as e:
            logger.error(f"Failed to initialize GPIO: {e}")
            SYSTEM_CONFIG["mock_hardware"] = True

def _measure_distance_real():
    """Measure distance using real hardware"""
    try:
        import RPi.GPIO as GPIO
        
        trig_pin = HARDWARE_CONFIG["ultrasonic"]["trig_pin"]
        echo_pin = HARDWARE_CONFIG["ultrasonic"]["echo_pin"]
        timeout = HARDWARE_CONFIG["ultrasonic"]["measurement_timeout"]
        
        # Send trigger pulse
        GPIO.output(trig_pin, False)
        time.sleep(0.05)
        
        GPIO.output(trig_pin, True)
        time.sleep(0.00001)
        GPIO.output(trig_pin, False)
        
        # Wait for echo
        start_time = time.time()
        pulse_start = None
        pulse_end = None
        
        # Wait for echo to start
        while GPIO.input(echo_pin) == 0:
            pulse_start = time.time()
            if pulse_start - start_time > timeout:
                raise TimeoutError("Echo start timeout")
        
        # Wait for echo to end
        while GPIO.input(echo_pin) == 1:
            pulse_end = time.time()
            if pulse_end - start_time > timeout:
                raise TimeoutError("Echo end timeout")
        
        if pulse_start is None or pulse_end is None:
            raise ValueError("Invalid pulse measurement")
        
        # Calculate distance
        pulse_duration = pulse_end - pulse_start
        distance = pulse_duration * 17150  # Speed of sound = 34300 cm/s, divide by 2
        distance = round(distance, 2)
        
        # Validate measurement
        max_distance = HARDWARE_CONFIG["ultrasonic"]["max_distance"]
        if distance > max_distance:
            logger.warning(f"Distance measurement {distance}cm exceeds maximum {max_distance}cm")
            return None
        
        return distance
        
    except Exception as e:
        logger.error(f"Distance measurement failed: {e}")
        return None

def _measure_distance_mock():
    """Mock distance measurement for development"""
    # Simulate realistic distance readings
    base_distance = 50 + random.uniform(-20, 100)  # 30-150 cm range
    distance = round(base_distance + random.uniform(-5, 5), 2)  # Add some noise
    
    logger.debug(f"Mock distance measurement: {distance} cm")
    return max(5.0, min(distance, 400.0))  # Clamp to realistic range

def get_distance(max_retries=3):
    """
    Get distance measurement from ultrasonic sensor
    
    Args:
        max_retries: Maximum number of measurement attempts
        
    Returns:
        Distance in centimeters, or None if measurement fails
    """
    _init_gpio()
    
    for attempt in range(max_retries):
        try:
            if SYSTEM_CONFIG["mock_hardware"]:
                distance = _measure_distance_mock()
            else:
                distance = _measure_distance_real()
            
            if distance is not None:
                logger.debug(f"Distance measured: {distance} cm (attempt {attempt + 1})")
                return distance
            else:
                logger.warning(f"Distance measurement failed (attempt {attempt + 1})")
                
        except Exception as e:
            logger.warning(f"Distance measurement error (attempt {attempt + 1}): {e}")
        
        if attempt < max_retries - 1:
            time.sleep(0.1)  # Brief delay before retry
    
    logger.error("All distance measurement attempts failed")
    return None

def test_sensor():
    """Test ultrasonic sensor functionality"""
    logger.info("Testing ultrasonic sensor...")
    
    distances = []
    for i in range(5):
        distance = get_distance()
        if distance is not None:
            distances.append(distance)
            logger.info(f"Test measurement {i+1}: {distance} cm")
        else:
            logger.error(f"Test measurement {i+1}: Failed")
        time.sleep(0.5)
    
    if distances:
        avg_distance = sum(distances) / len(distances)
        logger.info(f"Sensor test completed. Average distance: {avg_distance:.2f} cm")
        return True
    else:
        logger.error("Sensor test failed - no successful measurements")
        return False

def cleanup():
    """Clean up GPIO resources"""
    global _gpio_initialized
    
    if not SYSTEM_CONFIG["mock_hardware"] and _gpio_initialized:
        try:
            import RPi.GPIO as GPIO
            GPIO.cleanup()
            logger.info("Ultrasonic sensor GPIO cleaned up")
        except Exception as e:
            logger.error(f"GPIO cleanup error: {e}")
    
    _gpio_initialized = False

if __name__ == "__main__":
    # Test the sensor
    if test_sensor():
        print("Ultrasonic sensor test passed")
    else:
        print("Ultrasonic sensor test failed")
