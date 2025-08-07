"""
Trigger button module with mock implementation for development
"""
import time
import threading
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
_mock_button_pressed = False
_mock_thread = None

def _init_gpio():
    """Initialize GPIO for trigger button"""
    global _gpio_initialized
    
    if _gpio_initialized:
        return
    
    if not SYSTEM_CONFIG["mock_hardware"]:
        try:
            import RPi.GPIO as GPIO
            
            button_pin = HARDWARE_CONFIG["button"]["pin"]
            
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(button_pin, GPIO.IN, pull_up_down=GPIO.PUD_UP)
            
            logger.info(f"Trigger button initialized on pin {button_pin}")
            _gpio_initialized = True
            
        except ImportError:
            logger.warning("RPi.GPIO not available, falling back to mock mode")
            SYSTEM_CONFIG["mock_hardware"] = True
        except Exception as e:
            logger.error(f"Failed to initialize GPIO: {e}")
            SYSTEM_CONFIG["mock_hardware"] = True

def _start_mock_input():
    """Start mock input thread for development"""
    global _mock_thread
    
    if _mock_thread is None or not _mock_thread.is_alive():
        _mock_thread = threading.Thread(target=_mock_input_handler, daemon=True)
        _mock_thread.start()
        logger.info("Mock input handler started (press Enter to simulate button)")

def _mock_input_handler():
    """Handle mock input in separate thread"""
    global _mock_button_pressed
    
    while True:
        try:
            input()  # Wait for Enter key
            _mock_button_pressed = True
            logger.debug("Mock button press triggered")
        except (EOFError, KeyboardInterrupt):
            break

def _wait_for_button_real(timeout=None):
    """Wait for real button press"""
    try:
        import RPi.GPIO as GPIO
        
        button_pin = HARDWARE_CONFIG["button"]["pin"]
        debounce_delay = HARDWARE_CONFIG["button"]["debounce_delay"]
        
        start_time = time.time()
        
        # Wait for button press (LOW state due to pull-up)
        while GPIO.input(button_pin):
            if timeout and (time.time() - start_time) > timeout:
                return False
            time.sleep(0.01)
        
        # Debounce delay
        time.sleep(debounce_delay)
        
        # Verify button is still pressed
        if not GPIO.input(button_pin):
            logger.debug("Button press confirmed")
            return True
        else:
            logger.debug("Button press debounce failed")
            return False
            
    except Exception as e:
        logger.error(f"Button read error: {e}")
        return False

def _wait_for_button_mock(timeout=None):
    """Wait for mock button press"""
    global _mock_button_pressed
    
    start_time = time.time()
    
    while not _mock_button_pressed:
        if timeout and (time.time() - start_time) > timeout:
            return False
        time.sleep(0.1)
    
    # Reset the flag
    _mock_button_pressed = False
    logger.debug("Mock button press detected")
    return True

def wait_for_trigger(timeout=None):
    """
    Wait for trigger button press
    
    Args:
        timeout: Maximum time to wait in seconds (None for infinite)
        
    Returns:
        True if button was pressed, False if timeout occurred
    """
    _init_gpio()
    
    if SYSTEM_CONFIG["mock_hardware"]:
        _start_mock_input()
        logger.info("Waiting for trigger (press Enter to simulate button)...")
        return _wait_for_button_mock(timeout)
    else:
        logger.info("Waiting for button press...")
        return _wait_for_button_real(timeout)

def is_button_pressed():
    """
    Check if button is currently pressed (non-blocking)
    
    Returns:
        True if button is pressed, False otherwise
    """
    _init_gpio()
    
    if SYSTEM_CONFIG["mock_hardware"]:
        global _mock_button_pressed
        if _mock_button_pressed:
            _mock_button_pressed = False
            return True
        return False
    else:
        try:
            import RPi.GPIO as GPIO
            button_pin = HARDWARE_CONFIG["button"]["pin"]
            return not GPIO.input(button_pin)  # Inverted due to pull-up
        except Exception as e:
            logger.error(f"Button state check error: {e}")
            return False

def test_button():
    """Test button functionality"""
    logger.info("Testing trigger button...")
    logger.info("Please press the button within 10 seconds...")
    
    if wait_for_trigger(timeout=10):
        logger.info("Button test successful!")
        return True
    else:
        logger.warning("Button test timed out")
        return False

def cleanup():
    """Clean up GPIO resources"""
    global _gpio_initialized, _mock_thread
    
    if not SYSTEM_CONFIG["mock_hardware"] and _gpio_initialized:
        try:
            import RPi.GPIO as GPIO
            GPIO.cleanup()
            logger.info("Button GPIO cleaned up")
        except Exception as e:
            logger.error(f"GPIO cleanup error: {e}")
    
    _gpio_initialized = False
    
    # Stop mock thread
    if _mock_thread and _mock_thread.is_alive():
        _mock_thread = None

if __name__ == "__main__":
    # Test the button
    if test_button():
        print("Trigger button test passed")
    else:
        print("Trigger button test failed")
