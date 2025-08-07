"""
System cleanup module for graceful shutdown
"""
import signal
import sys
import atexit
from utils.logger import setup_logger

logger = setup_logger(__name__)

# Keep track of cleanup functions
_cleanup_functions = []
_cleanup_registered = False

def register_cleanup_function(func, *args, **kwargs):
    """
    Register a function to be called during cleanup
    
    Args:
        func: Function to call
        *args: Arguments to pass to function
        **kwargs: Keyword arguments to pass to function
    """
    _cleanup_functions.append((func, args, kwargs))
    logger.debug(f"Registered cleanup function: {func.__name__}")

def cleanup():
    """Main cleanup function"""
    logger.info("Starting system cleanup...")
    
    # Call all registered cleanup functions
    for func, args, kwargs in _cleanup_functions:
        try:
            logger.debug(f"Running cleanup function: {func.__name__}")
            func(*args, **kwargs)
        except Exception as e:
            logger.error(f"Error in cleanup function {func.__name__}: {e}")
    
    # Module-specific cleanup
    try:
        # Import and cleanup hardware modules
        from sensors.ultrasonic import cleanup as ultrasonic_cleanup
        from input.trigger_button import cleanup as button_cleanup
        from audio.buzzer import cleanup as buzzer_cleanup
        
        ultrasonic_cleanup()
        button_cleanup()
        buzzer_cleanup()
        
    except ImportError as e:
        logger.warning(f"Could not import cleanup modules: {e}")
    except Exception as e:
        logger.error(f"Error during module cleanup: {e}")
    
    # Final GPIO cleanup
    try:
        from utils.config import SYSTEM_CONFIG
        if not SYSTEM_CONFIG["mock_hardware"]:
            import RPi.GPIO as GPIO
            GPIO.cleanup()
            logger.info("Final GPIO cleanup completed")
    except ImportError:
        logger.debug("RPi.GPIO not available, skipping GPIO cleanup")
    except Exception as e:
        logger.error(f"Final GPIO cleanup error: {e}")
    
    logger.info("System cleanup completed")

def signal_handler(signum, frame):
    """Handle shutdown signals"""
    signal_names = {
        signal.SIGINT: "SIGINT (Ctrl+C)",
        signal.SIGTERM: "SIGTERM"
    }
    signal_name = signal_names.get(signum, f"Signal {signum}")
    
    logger.info(f"Received {signal_name}, initiating shutdown...")
    cleanup()
    sys.exit(0)

def register_signal_handlers():
    """Register signal handlers for graceful shutdown"""
    global _cleanup_registered
    
    if _cleanup_registered:
        return
    
    # Register signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    # Register atexit handler
    atexit.register(cleanup)
    
    _cleanup_registered = True
    logger.info("Cleanup handlers registered")

def emergency_shutdown():
    """Emergency shutdown with minimal cleanup"""
    logger.critical("Emergency shutdown initiated")
    
    try:
        from utils.config import SYSTEM_CONFIG
        if not SYSTEM_CONFIG["mock_hardware"]:
            import RPi.GPIO as GPIO
            GPIO.cleanup()
    except:
        pass
    
    sys.exit(1)

# Auto-register cleanup handlers when module is imported
register_signal_handlers()
