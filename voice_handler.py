import logging
import threading

logger = logging.getLogger("AetherCrypt.voice")

# Graceful import handling for speech recognition
SR_AVAILABLE = False
try:
    import speech_recognition as sr
    SR_AVAILABLE = True
except ImportError as e:
    logger.warning(f"Speech recognition library not available: {e}. Voice mode will degrade gracefully.")

# Graceful import handling for Text-to-Speech
TTS_AVAILABLE = False
try:
    import pyttsx3
    TTS_AVAILABLE = True
except ImportError as e:
    logger.warning(f"pyttsx3 Text-to-Speech library not available: {e}. Voice feedback will be disabled.")


def speak_text(text: str):
    """
    Speak text using pyttsx3 offline engine.
    Runs inside a thread to prevent freezing the GUI.
    """
    if not TTS_AVAILABLE:
        logger.warning(f"TTS offline engine unavailable. Output would have been: '{text}'")
        return

    def _speak():
        try:
            # Re-initialize engine within thread for thread-safety
            engine = pyttsx3.init()
            
            # Configure speed and voice slightly for modern feel
            engine.setProperty('rate', 170)
            voices = engine.getProperty('voices')
            if voices:
                # Default to index 1 (usually female voice) if available, else 0
                if len(voices) > 1:
                    engine.setProperty('voice', voices[1].id)
                else:
                    engine.setProperty('voice', voices[0].id)
                    
            engine.say(text)
            engine.runAndWait()
            logger.info(f"TTS spoke successfully: '{text[:40]}...'")
        except Exception as err:
            logger.error(f"TTS engine speech failed: {err}")
            
    # Run in daemon thread
    t = threading.Thread(target=_speak, daemon=True)
    t.start()


def listen_and_transcribe(status_callback=None) -> str:
    """
    Listen from microphone and transcribe using Google Web Speech API.
    Provides intermediate status updates via a callback function.
    Returns:
        str: Transcribed text or empty string on failure.
    """
    if not SR_AVAILABLE:
        raise RuntimeError("Speech Recognition library is not installed.")

    try:
        r = sr.Recognizer()
        r.energy_threshold = 300  # Default baseline energy
        r.dynamic_energy_threshold = True
        
        # Check for microphone availability
        mics = sr.Microphone.list_microphone_names()
        if not mics:
            raise RuntimeError("No microphone hardware detected on this device.")

        mic = sr.Microphone()
        
        if status_callback:
            status_callback("Adjusting for ambient noise... Please wait.")
            
        with mic as source:
            # Adjust for 1 second
            r.adjust_for_ambient_noise(source, duration=1.0)
            
            if status_callback:
                status_callback("Listening... Speak now.")
                
            # Listen with absolute timeout parameters to prevent hanging forever
            audio = r.listen(source, timeout=6.0, phrase_time_limit=10.0)
            
        if status_callback:
            status_callback("Processing speech... Transcribing.")
            
        logger.info("Voice handler captured audio. Beginning transcription.")
        
        # Transcribe using Google Speech Recognition
        # While it is an online API, we wrap it in an offline fallback check
        try:
            transcription = r.recognize_google(audio)
            logger.info(f"Transcription successful: '{transcription}'")
            return transcription
        except sr.UnknownValueError:
            logger.warning("Google Speech Recognition could not understand the audio.")
            raise ValueError("Could not understand your speech. Please try speaking clearly or typing.")
        except sr.RequestError as e:
            logger.warning(f"Google Speech Recognition service request failed: {e}")
            raise ConnectionError("Transcription service is offline or unreachable. Please type your message.")
            
    except sr.WaitTimeoutError:
        logger.warning("Speech recognition listening timed out (no speech detected).")
        raise TimeoutError("No speech detected. The listener timed out.")
    except Exception as e:
        logger.error(f"Error during speech recognition: {e}")
        raise e
