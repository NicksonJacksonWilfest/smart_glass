"""
Buzzer module with proper control and mock implementation
"""
import time
import threading
from utils.config import HARDWARE_CONFIG, SYSTEM_CONFIG
from utils.logger import setup_logger

logger = setup_logger(__name__)

# Hardware initialization
_gpio_initialized = False
_buzzer_thread = None
_stop_buzzer = threading.Event()

def _init_gpio():
    """Initialize GPIO for buzzer"""
    global _gpio_initialized
    
    if _gpio_initialized:
        return
    
    if not SYSTEM_CONFIG["mock_hardware"]:
        try:
            import RPi.GPIO as GPIO
            
            buzzer_pin = HARDWARE_CONFIG["buzzer"]["pin"]
            
            GPIO.setwarnings(False)
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(buzzer_pin, GPIO.OUT)
            
            logger.info(f"Buzzer initialized on pin {buzzer_pin}")
            _gpio_initialized = True
            
        except ImportError:
            logger.warning("RPi.GPIO not available, falling back to mock mode")
            SYSTEM_CONFIG["mock_hardware"] = True
        except Exception as e:
            logger.error(f"Failed to initialize buzzer GPIO: {e}")
            SYSTEM_CONFIG["mock_hardware"] = True

def beep(duration=None, count=1):
    """
    Make buzzer beep
    
    Args:
        duration: Duration of each beep in seconds
        count: Number of beeps
    """
    duration = duration or HARDWARE_CONFIG["buzzer"]["beep_duration"]
    _init_gpio()
    
    for i in range(count):
        if SYSTEM_CONFIG["mock_hardware"]:
            logger.info(f"Mock beep {i+1}/{count}")
            print(f"Beep {i+1}")
        else:
            try:
                import RPi.GPIO as GPIO
                buzzer_pin = HARDWARE_CONFIG["buzzer"]["pin"]
                
                GPIO.output(buzzer_pin, GPIO.HIGH)
                logger.debug(f"Buzzer ON (beep {i+1}/{count})")
                time.sleep(duration)
                
                GPIO.output(buzzer_pin, GPIO.LOW)
                logger.debug(f"Buzzer OFF")
                
            except Exception as e:
                logger.error(f"Buzzer control error: {e}")
        
        # Pause between beeps (except for last beep)
        if i < count - 1:
            time.sleep(duration)

def start_continuous_beep(interval=None):
    """
    Start continuous beeping in a separate thread
    
    Args:
        interval: Time between beeps in seconds
    """
    global _buzzer_thread, _stop_buzzer
    
    if _buzzer_thread and _buzzer_thread.is_alive():
        logger.warning("Continuous beep already running")
        return
    
    interval = interval or HARDWARE_CONFIG["buzzer"]["beep_duration"]
    _stop_buzzer.clear()
    
    _buzzer_thread = threading.Thread(
        target=_continuous_beep_worker, 
        args=(interval,), 
        daemon=True
    )
    _buzzer_thread.start()
    
    logger.info("Continuous beeping started")

def _continuous_beep_worker(interval):
    """Worker function for continuous beeping"""
    beep_count = 0
    
    while not _stop_buzzer.is_set():
        beep_count += 1
        
        if SYSTEM_CONFIG["mock_hardware"]:
            print(f"Continuous beep {beep_count}")
        else:
            try:
                import RPi.GPIO as GPIO
                buzzer_pin = HARDWARE_CONFIG["buzzer"]["pin"]
                
                GPIO.output(buzzer_pin, GPIO.HIGH)
                time.sleep(interval)
                GPIO.output(buzzer_pin, GPIO.LOW)
                
            except Exception as e:
                logger.error(f"Continuous beep error: {e}")
                break
        
        # Wait for interval or stop signal
        if _stop_buzzer.wait(interval):
            break
    
    logger.info(f"Continuous beeping stopped after {beep_count} beeps")

def stop_continuous_beep():
    """Stop continuous beeping"""
    global _stop_buzzer, _buzzer_thread
    
    if _buzzer_thread and _buzzer_thread.is_alive():
        _stop_buzzer.set()
        _buzzer_thread.join(timeout=2.0)
        logger.info("Continuous beeping stopped")
    else:
        logger.info("No continuous beeping to stop")

def alert_pattern():
    """Play an alert beep pattern"""
    logger.info("Playing alert pattern")
    
    # Short beeps pattern: 3 short, pause, 3 short
    for _ in range(2):
        beep(duration=0.2, count=3)
        time.sleep(0.5)

def success_pattern():
    """Play a success beep pattern"""
    logger.info("Playing success pattern")
    beep(duration=0.8, count=1)  # One long beep

def error_pattern():
    """Play an error beep pattern"""
    logger.info("Playing error pattern")
    
    # Fast short beeps
    beep(duration=0.1, count=5)

def cleanup():
    """Clean up buzzer resources"""
    global _gpio_initialized
    
    # Stop continuous beeping
    stop_continuous_beep()
    
    # Clean up GPIO
    if not SYSTEM_CONFIG["mock_hardware"] and _gpio_initialized:
        try:
            import RPi.GPIO as GPIO
            buzzer_pin = HARDWARE_CONFIG["buzzer"]["pin"]
            GPIO.output(buzzer_pin, GPIO.LOW)  # Ensure buzzer is off
            GPIO.cleanup()
            logger.info("Buzzer GPIO cleaned up")
        except Exception as e:
            logger.error(f"Buzzer cleanup error: {e}")
    
    _gpio_initialized = False

def test_buzzer():
    """Test buzzer functionality"""
    logger.info("Testing buzzer...")
    
    try:
        # Test single beep
        logger.info("Testing single beep...")
        beep()
        time.sleep(1)
        
        # Test multiple beeps
        logger.info("Testing multiple beeps...")
        beep(duration=0.3, count=3)
        time.sleep(1)
        
        # Test patterns
        logger.info("Testing alert pattern...")
        alert_pattern()
        time.sleep(1)
        
        logger.info("Testing success pattern...")
        success_pattern()
        
        logger.info("Buzzer test completed successfully")
        return True
        
    except Exception as e:
        logger.error(f"Buzzer test failed: {e}")
        return False

if __name__ == "__main__":
    # Test the buzzer instead of running infinite loop
    if test_buzzer():
        print("Buzzer test passed")
    else:
        print("Buzzer test failed")
    
    # Demonstrate continuous beeping (for testing only)
    print("\nStarting 5-second continuous beep test...")
    start_continuous_beep(interval=1.0)
    time.sleep(5)
    stop_continuous_beep()
    
    cleanup()