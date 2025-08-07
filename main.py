#!/usr/bin/env python3
"""
Smart Glass Main Application

A smart glass system that provides audio feedback about detected objects
and their distances using computer vision and sensors.

Features:
- Object detection using YOLO
- Distance measurement using ultrasonic sensor
- Text-to-speech feedback
- Button trigger interface
- Mock hardware support for development
"""

import time
import sys
from pathlib import Path

# Add project root to path for imports
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from vision.object_detect import detect_objects, get_primary_object, test_camera
from audio.tts import speak, speak_async, cleanup as tts_cleanup
from audio.buzzer import beep, success_pattern, error_pattern, alert_pattern
from sensors.ultrasonic import get_distance, test_sensor
from input.trigger_button import wait_for_trigger, test_button
from utils.cleanup import register_cleanup_function
from utils.logger import setup_logger
from utils.config import SYSTEM_CONFIG

# Setup logging
logger = setup_logger("smart_glass.main")

class SmartGlassSystem:
    """Main Smart Glass system controller"""
    
    def __init__(self):
        self.running = False
        self.stats = {
            'detections': 0,
            'successful_cycles': 0,
            'errors': 0,
            'start_time': None
        }
        
        # Register cleanup
        register_cleanup_function(self.shutdown)
    
    def startup_checks(self):
        """Perform system startup checks"""
        logger.info("Performing startup checks...")
        
        checks_passed = 0
        total_checks = 4
        
        # Test camera
        logger.info("Testing camera...")
        if test_camera():
            logger.info("✓ Camera test passed")
            checks_passed += 1
        else:
            logger.warning("✗ Camera test failed")
        
        # Test TTS
        logger.info("Testing text-to-speech...")
        try:
            from audio.tts import test_tts
            if test_tts():
                logger.info("✓ TTS test passed")
                checks_passed += 1
            else:
                logger.warning("✗ TTS test failed")
        except Exception as e:
            logger.error(f"✗ TTS test error: {e}")
        
        # Test sensors
        logger.info("Testing ultrasonic sensor...")
        if test_sensor():
            logger.info("✓ Sensor test passed")
            checks_passed += 1
        else:
            logger.warning("✗ Sensor test failed")
        
        # Test button
        logger.info("Testing trigger button...")
        if SYSTEM_CONFIG["mock_hardware"]:
            logger.info("✓ Button test passed (mock mode)")
            checks_passed += 1
        else:
            if test_button():
                logger.info("✓ Button test passed")
                checks_passed += 1
            else:
                logger.warning("✗ Button test failed")
        
        logger.info(f"Startup checks: {checks_passed}/{total_checks} passed")
        
        if checks_passed >= 2:  # At least camera and one other component
            success_pattern()
            return True
        else:
            error_pattern()
            logger.error("Too many startup checks failed")
            return False
    
    def process_detection_cycle(self):
        """Process one detection cycle"""
        try:
            logger.info("Starting detection cycle...")
            
            # Wait for trigger
            logger.info("Waiting for trigger...")
            if not wait_for_trigger(timeout=None):
                logger.warning("Trigger timeout")
                return False
            
            # Single beep to acknowledge trigger
            beep(duration=0.2)
            
            logger.info("Trigger activated - processing...")
            
            # Detect objects
            detected_objects = detect_objects()
            self.stats['detections'] += 1
            
            # Get distance
            distance = get_distance()
            
            # Generate message
            message = self.generate_message(detected_objects, distance)
            
            # Provide feedback
            self.provide_feedback(message, detected_objects, distance)
            
            self.stats['successful_cycles'] += 1
            logger.info("Detection cycle completed successfully")
            return True
            
        except Exception as e:
            self.stats['errors'] += 1
            logger.error(f"Detection cycle error: {e}")
            error_pattern()
            speak("System error occurred")
            return False
    
    def generate_message(self, detected_objects, distance):
        """Generate appropriate message based on detections"""
        if not detected_objects:
            if distance is not None and distance < 50:
                return f"Object detected at {distance:.0f} centimeters, but not recognized"
            else:
                return "No objects detected in view"
        
        primary_object = get_primary_object(detected_objects)
        
        if distance is not None:
            if distance < 30:
                urgency = "very close"
            elif distance < 100:
                urgency = "nearby"
            else:
                urgency = "distant"
            
            return f"{primary_object} detected {urgency} at {distance:.0f} centimeters"
        else:
            return f"{primary_object} detected in view"
    
    def provide_feedback(self, message, detected_objects, distance):
        """Provide audio and buzzer feedback"""
        logger.info(f"Feedback: {message}")
        
        # Audio feedback
        speak_async(message)
        
        # Buzzer feedback based on distance
        if distance is not None and distance < 30:
            # Close object - alert pattern
            alert_pattern()
        elif detected_objects:
            # Object detected - success beep
            beep(duration=0.5)
    
    def run(self):
        """Main application loop"""
        logger.info("Starting Smart Glass system...")
        
        # Startup delay
        startup_delay = SYSTEM_CONFIG["startup_delay"]
        if startup_delay > 0:
            logger.info(f"Startup delay: {startup_delay} seconds...")
            time.sleep(startup_delay)
        
        # Perform startup checks
        if not self.startup_checks():
            logger.error("Startup checks failed - system may not work properly")
            if not SYSTEM_CONFIG["mock_hardware"]:
                logger.error("Exiting due to hardware failures")
                return False
            logger.warning("Continuing in mock mode...")
        
        # Initialize stats
        self.stats['start_time'] = time.time()
        self.running = True
        
        logger.info("Smart Glass system ready!")
        speak("Smart Glass system ready")
        
        try:
            while self.running:
                success = self.process_detection_cycle()
                
                if not success:
                    logger.warning("Detection cycle failed")
                
                # Brief pause between cycles
                cycle_delay = SYSTEM_CONFIG["main_loop_delay"]
                if cycle_delay > 0:
                    time.sleep(cycle_delay)
                
        except KeyboardInterrupt:
            logger.info("Received keyboard interrupt")
        except Exception as e:
            logger.error(f"Main loop error: {e}")
            self.stats['errors'] += 1
        finally:
            self.shutdown()
        
        return True
    
    def shutdown(self):
        """Graceful shutdown"""
        if not self.running:
            return
        
        logger.info("Shutting down Smart Glass system...")
        self.running = False
        
        # Stop speech
        try:
            tts_cleanup()
        except Exception as e:
            logger.error(f"TTS cleanup error: {e}")
        
        # Print statistics
        self.print_statistics()
        
        # Final feedback
        speak("Smart Glass system shutting down")
        beep(duration=0.3, count=2)  # Two short beeps
        
        logger.info("Smart Glass system shutdown complete")
    
    def print_statistics(self):
        """Print system statistics"""
        if self.stats['start_time']:
            runtime = time.time() - self.stats['start_time']
            logger.info(f"System Statistics:")
            logger.info(f"  Runtime: {runtime:.1f} seconds")
            logger.info(f"  Detection cycles: {self.stats['successful_cycles']}")
            logger.info(f"  Total detections: {self.stats['detections']}")
            logger.info(f"  Errors: {self.stats['errors']}")
            if self.stats['successful_cycles'] > 0:
                avg_cycle_time = runtime / self.stats['successful_cycles']
                logger.info(f"  Average cycle time: {avg_cycle_time:.2f} seconds")

def main():
    """Main entry point"""
    logger.info("Smart Glass Application Starting...")
    logger.info(f"Hardware mode: {'Real' if not SYSTEM_CONFIG['mock_hardware'] else 'Mock'}")
    
    try:
        system = SmartGlassSystem()
        success = system.run()
        return 0 if success else 1
        
    except Exception as e:
        logger.critical(f"Critical system error: {e}")
        error_pattern()
        return 1

if __name__ == "__main__":
    exit_code = main()
    sys.exit(exit_code)
