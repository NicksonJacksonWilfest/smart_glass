"""
Text-to-Speech module with error handling and configuration
"""
import pyttsx3
import threading
import queue
try:
    from ..utils.config import AUDIO_CONFIG
    from ..utils.logger import setup_logger
except ImportError:
    # Fallback for direct execution
    import sys
    from pathlib import Path
    sys.path.append(str(Path(__file__).parent.parent))
    from utils.config import AUDIO_CONFIG
    from utils.logger import setup_logger

logger = setup_logger(__name__)

# Global TTS engine
_engine = None
_engine_lock = threading.Lock()
_speech_queue = queue.Queue()
_speech_thread = None
_stop_speech = threading.Event()

def _init_engine():
    """Initialize TTS engine with error handling"""
    global _engine
    
    if _engine is not None:
        return _engine
    
    try:
        _engine = pyttsx3.init()
        
        # Configure engine properties
        _engine.setProperty('rate', AUDIO_CONFIG['speech_rate'])
        _engine.setProperty('volume', AUDIO_CONFIG['volume'])
        
        # Set voice if specified
        if AUDIO_CONFIG['voice_id']:
            voices = _engine.getProperty('voices')
            if voices and len(voices) > AUDIO_CONFIG['voice_id']:
                _engine.setProperty('voice', voices[AUDIO_CONFIG['voice_id']].id)
        
        logger.info("TTS engine initialized successfully")
        return _engine
        
    except Exception as e:
        logger.error(f"Failed to initialize TTS engine: {e}")
        return None

def speak(text, blocking=True):
    """
    Speak text using TTS
    
    Args:
        text: Text to speak
        blocking: If True, wait for speech to complete
    """
    if not text or not text.strip():
        logger.warning("Empty text provided to speak()")
        return False
    
    text = str(text).strip()
    logger.info(f"Speaking: {text}")
    
    try:
        with _engine_lock:
            engine = _init_engine()
            if engine is None:
                logger.error("TTS engine not available")
                print(f"TTS unavailable - would say: {text}")
                return False
            
            engine.say(text)
            if blocking:
                engine.runAndWait()
            
        return True
        
    except Exception as e:
        logger.error(f"Speech synthesis error: {e}")
        print(f"TTS error - would say: {text}")
        return False

def speak_async(text):
    """
    Speak text asynchronously using queue
    
    Args:
        text: Text to speak
    """
    global _speech_thread
    
    if not text or not text.strip():
        return
    
    # Start speech thread if not running
    if _speech_thread is None or not _speech_thread.is_alive():
        _start_speech_thread()
    
    # Add to queue
    _speech_queue.put(text)
    logger.debug(f"Added to speech queue: {text}")

def _start_speech_thread():
    """Start the speech processing thread"""
    global _speech_thread, _stop_speech
    
    _stop_speech.clear()
    _speech_thread = threading.Thread(target=_speech_worker, daemon=True)
    _speech_thread.start()
    logger.info("Speech thread started")

def _speech_worker():
    """Worker thread for processing speech queue"""
    while not _stop_speech.is_set():
        try:
            # Get next item from queue (with timeout)
            text = _speech_queue.get(timeout=1.0)
            
            # Speak the text
            speak(text, blocking=True)
            
            # Mark task as done
            _speech_queue.task_done()
            
        except queue.Empty:
            continue
        except Exception as e:
            logger.error(f"Speech worker error: {e}")

def stop_speech():
    """Stop current speech and clear queue"""
    global _stop_speech, _speech_thread
    
    try:
        with _engine_lock:
            engine = _init_engine()
            if engine:
                engine.stop()
        
        # Clear queue
        while not _speech_queue.empty():
            try:
                _speech_queue.get_nowait()
                _speech_queue.task_done()
            except queue.Empty:
                break
        
        # Stop thread
        _stop_speech.set()
        if _speech_thread and _speech_thread.is_alive():
            _speech_thread.join(timeout=2.0)
        
        logger.info("Speech stopped and queue cleared")
        
    except Exception as e:
        logger.error(f"Error stopping speech: {e}")

def get_available_voices():
    """Get list of available voices"""
    try:
        engine = _init_engine()
        if engine is None:
            return []
        
        voices = engine.getProperty('voices')
        if not voices:
            return []
        
        voice_info = []
        for i, voice in enumerate(voices):
            voice_info.append({
                'id': i,
                'name': voice.name,
                'language': getattr(voice, 'languages', ['unknown'])[0]
            })
        
        return voice_info
        
    except Exception as e:
        logger.error(f"Error getting voices: {e}")
        return []

def set_voice(voice_id):
    """
    Set the TTS voice
    
    Args:
        voice_id: Voice ID (integer index)
    """
    try:
        with _engine_lock:
            engine = _init_engine()
            if engine is None:
                return False
            
            voices = engine.getProperty('voices')
            if voices and 0 <= voice_id < len(voices):
                engine.setProperty('voice', voices[voice_id].id)
                logger.info(f"Voice set to: {voices[voice_id].name}")
                return True
            else:
                logger.warning(f"Invalid voice ID: {voice_id}")
                return False
                
    except Exception as e:
        logger.error(f"Error setting voice: {e}")
        return False

def set_rate(rate):
    """
    Set speech rate
    
    Args:
        rate: Speech rate (words per minute)
    """
    try:
        with _engine_lock:
            engine = _init_engine()
            if engine is None:
                return False
            
            engine.setProperty('rate', rate)
            logger.info(f"Speech rate set to: {rate}")
            return True
            
    except Exception as e:
        logger.error(f"Error setting speech rate: {e}")
        return False

def test_tts():
    """Test TTS functionality"""
    logger.info("Testing TTS system...")
    
    # Test basic speech
    if not speak("Testing text to speech system"):
        return False
    
    # Test async speech
    speak_async("This is an asynchronous test")
    
    # Wait for async speech to complete
    _speech_queue.join()
    
    logger.info("TTS test completed successfully")
    return True

def cleanup():
    """Clean up TTS resources"""
    global _engine, _speech_thread
    
    logger.info("Cleaning up TTS resources...")
    
    # Stop speech
    stop_speech()
    
    # Clean up engine
    try:
        with _engine_lock:
            if _engine:
                _engine.stop()
                _engine = None
        logger.info("TTS engine cleaned up")
    except Exception as e:
        logger.error(f"TTS cleanup error: {e}")

if __name__ == "__main__":
    # Test the TTS system
    if test_tts():
        print("TTS test passed")
    else:
        print("TTS test failed")
    
    cleanup()
