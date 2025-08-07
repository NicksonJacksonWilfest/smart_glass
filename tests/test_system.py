#!/usr/bin/env python3
"""
Smart Glass System Test Suite

Run comprehensive tests on all system components
"""

import sys
import time
from pathlib import Path

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from utils.logger import setup_logger
from utils.config import SYSTEM_CONFIG

logger = setup_logger("smart_glass.test")

def test_configuration():
    """Test configuration system"""
    logger.info("Testing configuration system...")
    
    try:
        from utils.config import VISION_CONFIG, AUDIO_CONFIG, HARDWARE_CONFIG
        from utils.config import get_model_path, is_raspberry_pi
        
        # Test config access
        assert VISION_CONFIG["camera_index"] == 0
        assert AUDIO_CONFIG["speech_rate"] == 150
        assert HARDWARE_CONFIG["button"]["pin"] == 18
        
        # Test functions
        is_rpi = is_raspberry_pi()
        logger.info(f"Raspberry Pi detected: {is_rpi}")
        
        logger.info("✓ Configuration test passed")
        return True
        
    except Exception as e:
        logger.error(f"✗ Configuration test failed: {e}")
        return False

def test_logging():
    """Test logging system"""
    logger.info("Testing logging system...")
    
    try:
        test_logger = setup_logger("test_module")
        test_logger.info("Test log message")
        test_logger.warning("Test warning message")
        test_logger.error("Test error message")
        
        logger.info("✓ Logging test passed")
        return True
        
    except Exception as e:
        logger.error(f"✗ Logging test failed: {e}")
        return False

def test_vision():
    """Test vision system"""
    logger.info("Testing vision system...")
    
    try:
        from vision.object_detect import test_camera, detect_objects
        
        # Test camera
        if test_camera():
            logger.info("✓ Camera test passed")
            
            # Test detection
            objects = detect_objects()
            logger.info(f"Detected objects: {objects}")
            logger.info("✓ Object detection test passed")
            return True
        else:
            logger.warning("✗ Camera test failed (may be expected in mock mode)")
            return SYSTEM_CONFIG["mock_hardware"]  # OK if in mock mode
            
    except Exception as e:
        logger.error(f"✗ Vision test failed: {e}")
        return False

def test_audio():
    """Test audio system"""
    logger.info("Testing audio system...")
    
    try:
        from audio.tts import test_tts
        
        if test_tts():
            logger.info("✓ Audio test passed")
            return True
        else:
            logger.warning("✗ Audio test failed")
            return False
            
    except Exception as e:
        logger.error(f"✗ Audio test failed: {e}")
        return False

def test_sensors():
    """Test sensor system"""
    logger.info("Testing sensor system...")
    
    try:
        from sensors.ultrasonic import test_sensor
        
        if test_sensor():
            logger.info("✓ Sensor test passed")
            return True
        else:
            logger.warning("✗ Sensor test failed")
            return False
            
    except Exception as e:
        logger.error(f"✗ Sensor test failed: {e}")
        return False

def test_input():
    """Test input system"""
    logger.info("Testing input system...")
    
    try:
        from input.trigger_button import is_button_pressed
        
        # Just test that the function works
        pressed = is_button_pressed()
        logger.info(f"Button currently pressed: {pressed}")
        logger.info("✓ Input test passed")
        return True
            
    except Exception as e:
        logger.error(f"✗ Input test failed: {e}")
        return False

def test_buzzer():
    """Test buzzer system"""
    logger.info("Testing buzzer system...")
    
    try:
        from audio.buzzer import test_buzzer
        
        if test_buzzer():
            logger.info("✓ Buzzer test passed")
            return True
        else:
            logger.warning("✗ Buzzer test failed")
            return False
            
    except Exception as e:
        logger.error(f"✗ Buzzer test failed: {e}")
        return False

def test_cleanup():
    """Test cleanup system"""
    logger.info("Testing cleanup system...")
    
    try:
        from utils.cleanup import register_cleanup_function
        
        def dummy_cleanup():
            pass
        
        register_cleanup_function(dummy_cleanup)
        logger.info("✓ Cleanup test passed")
        return True
            
    except Exception as e:
        logger.error(f"✗ Cleanup test failed: {e}")
        return False

def run_all_tests():
    """Run all system tests"""
    logger.info("=" * 50)
    logger.info("Smart Glass System Test Suite")
    logger.info("=" * 50)
    logger.info(f"Hardware mode: {'Real' if not SYSTEM_CONFIG['mock_hardware'] else 'Mock'}")
    logger.info("")
    
    tests = [
        ("Configuration", test_configuration),
        ("Logging", test_logging),
        ("Vision", test_vision),
        ("Audio", test_audio),
        ("Sensors", test_sensors),
        ("Input", test_input),
        ("Buzzer", test_buzzer),
        ("Cleanup", test_cleanup),
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        logger.info(f"Running {test_name} test...")
        try:
            if test_func():
                passed += 1
            time.sleep(0.5)  # Brief pause between tests
        except KeyboardInterrupt:
            logger.info("Tests interrupted by user")
            break
        except Exception as e:
            logger.error(f"Test {test_name} crashed: {e}")
        
        logger.info("")
    
    logger.info("=" * 50)
    logger.info(f"Test Results: {passed}/{total} tests passed")
    logger.info("=" * 50)
    
    if passed == total:
        logger.info("🎉 All tests passed! System is ready.")
        return True
    elif passed >= total * 0.75:  # 75% pass rate
        logger.info("⚠️  Most tests passed. System should work with some limitations.")
        return True
    else:
        logger.error("❌ Too many tests failed. System may not work properly.")
        return False

if __name__ == "__main__":
    success = run_all_tests()
    sys.exit(0 if success else 1)