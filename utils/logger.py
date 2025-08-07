"""
Enhanced logging system for Smart Glass
"""
import logging
import logging.handlers
from pathlib import Path
from .config import LOGGING_CONFIG

def setup_logger(name=None):
    """
    Setup and configure logger with file rotation
    """
    logger_name = name or __name__
    logger = logging.getLogger(logger_name)
    
    # Prevent duplicate handlers
    if logger.handlers:
        return logger
    
    logger.setLevel(getattr(logging, LOGGING_CONFIG["level"]))
    
    # Ensure log directory exists
    log_file = Path(LOGGING_CONFIG["log_file"])
    log_file.parent.mkdir(parents=True, exist_ok=True)
    
    # File handler with rotation
    file_handler = logging.handlers.RotatingFileHandler(
        log_file,
        maxBytes=LOGGING_CONFIG["max_bytes"],
        backupCount=LOGGING_CONFIG["backup_count"]
    )
    
    # Console handler
    console_handler = logging.StreamHandler()
    
    # Formatter
    formatter = logging.Formatter(LOGGING_CONFIG["format"])
    file_handler.setFormatter(formatter)
    console_handler.setFormatter(formatter)
    
    # Add handlers
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    return logger

def logger_fn():
    """Legacy function for backward compatibility"""
    logger = setup_logger("smart_glass.main")
    logger.info("Smart Glass system initialized")
    return logger

# Create default logger
logger = setup_logger("smart_glass")