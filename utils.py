import os
import json
import logging
import sys

# Define base paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_FILE = os.path.join(BASE_DIR, "aethercrypt.log")
SETTINGS_FILE = os.path.join(BASE_DIR, "settings.json")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("AetherCrypt")
logger.info("Initializing AetherCrypt logging system.")

DEFAULT_SETTINGS = {
    "theme": "dark",
    "speech_enabled": True,
    "custom_aes_key": "",
    "custom_fernet_key": "",
    "history_file": os.path.join(BASE_DIR, "history.json"),
    "mock_server_url": "http://localhost:8000/update"
}

def load_settings():
    """Load settings from JSON. If missing or corrupt, heal and reset to default."""
    if not os.path.exists(SETTINGS_FILE):
        logger.info("Settings file not found. Creating default settings.")
        save_settings(DEFAULT_SETTINGS)
        return DEFAULT_SETTINGS.copy()
    
    try:
        with open(SETTINGS_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            # Ensure all default keys are present and typed correctly
            healed = False
            for k, v in DEFAULT_SETTINGS.items():
                if k not in data:
                    data[k] = v
                    healed = True
                elif type(data[k]) is not type(v) and v is not None and data[k] is not None:
                    # Type mismatch (except where None is allowed)
                    data[k] = v
                    healed = True
            
            if healed:
                logger.warning("Corrupted or incomplete settings detected. Healed settings.")
                save_settings(data)
            return data
    except Exception as e:
        logger.error(f"Error loading settings: {e}. Re-initializing defaults.")
        save_settings(DEFAULT_SETTINGS)
        return DEFAULT_SETTINGS.copy()

def save_settings(settings_dict):
    """Save settings dictionary to JSON file."""
    try:
        with open(SETTINGS_FILE, 'w', encoding='utf-8') as f:
            json.dump(settings_dict, f, indent=4)
        logger.info("Settings saved successfully.")
        return True
    except Exception as e:
        logger.error(f"Failed to save settings: {e}")
        return False

def get_setting(key, default=None):
    """Retrieve a single setting."""
    settings = load_settings()
    return settings.get(key, default if default is not None else DEFAULT_SETTINGS.get(key))

def set_setting(key, value):
    """Update a single setting."""
    settings = load_settings()
    settings[key] = value
    return save_settings(settings)

# Operation History management
def load_history():
    """Load operations history from JSON."""
    history_file = get_setting("history_file", os.path.join(BASE_DIR, "history.json"))
    if not os.path.exists(history_file):
        return []
    try:
        with open(history_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Failed to load operation history: {e}")
        return []

def save_history(history_list):
    """Save operations history list to JSON."""
    history_file = get_setting("history_file", os.path.join(BASE_DIR, "history.json"))
    try:
        with open(history_file, 'w', encoding='utf-8') as f:
            json.dump(history_list, f, indent=4)
        return True
    except Exception as e:
        logger.error(f"Failed to save operation history: {e}")
        return False

def add_history_entry(operation_type, input_preview, output_preview, cipher_used, status="Success", details=""):
    """Append an entry to the operation history."""
    import datetime
    entry = {
        "timestamp": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "operation": operation_type,
        "input": input_preview[:100] + "..." if len(input_preview) > 100 else input_preview,
        "output": output_preview[:100] + "..." if len(output_preview) > 100 else output_preview,
        "cipher": cipher_used,
        "status": status,
        "details": details
    }
    history = load_history()
    history.insert(0, entry)  # Prepend so newest is first
    # Cap at 500 entries to prevent memory-related slowdowns
    if len(history) > 500:
        history = history[:500]
    save_history(history)
    logger.info(f"Added history entry for operation: {operation_type} using {cipher_used}")

def run_autofix():
    """
    Checks system environment, heals config corruption, evaluates system capabilities
    and verifies that optional/critical libraries are ready.
    Returns:
        tuple: (bool, list of message strings)
    """
    logger.info("Auto-Fix system check initiated.")
    messages = []
    success = True

    # 1. Check Write Permissions
    try:
        test_file = os.path.join(BASE_DIR, ".write_test")
        with open(test_file, 'w') as f:
            f.write("test")
        os.remove(test_file)
        messages.append("✓ Directory write permission verified.")
    except Exception as e:
        messages.append(f"✗ No write permission in workspace: {e}")
        success = False

    # 2. Heal Settings Configuration
    try:
        load_settings()
        messages.append("✓ Configuration settings checked and healed.")
    except Exception as e:
        messages.append(f"✗ Failed to heal settings configuration: {e}")
        success = False

    # 3. Check Critical Libraries
    critical_libs = [
        ("customtkinter", "customtkinter"),
        ("cryptography", "cryptography"),
        ("speech_recognition", "SpeechRecognition"),
        ("pyttsx3", "pyttsx3"),
        ("pypdf", "pypdf"),
        ("docx", "python-docx"),
        ("openpyxl", "openpyxl"),
    ]

    for module_name, package_name in critical_libs:
        try:
            __import__(module_name)
            messages.append(f"✓ Library '{package_name}' is correctly installed.")
        except ImportError:
            messages.append(f"⚠ Library '{package_name}' is MISSING or corrupt.")
            # Note: We do not automatically run pip install because of externally-managed-environments,
            # but we inform the user.
            success = False

    # 4. Check Speech Recognition / Audio hardware
    try:
        import speech_recognition as sr
        try:
            mics = sr.Microphone.list_microphone_names()
            if mics:
                messages.append(f"✓ Microphone hardware detected ({len(mics)} device(s) found).")
            else:
                messages.append("⚠ No microphone hardware found. Speech recognition will degrade to text-only.")
        except Exception as mic_err:
            messages.append("⚠ Failed to probe microphone hardware. Speech recognition will degrade gracefully.")
            logger.warning(f"Microphone probe error: {mic_err}")
    except Exception as sr_err:
        messages.append("✗ Speech Recognition module is unavailable.")
        logger.error(f"Speech recognition module missing/erroneous: {sr_err}")

    # 5. Check TTS Engine Initialization
    try:
        import pyttsx3
        try:
            engine = pyttsx3.init()
            # Test initialization
            engine.getProperty('rate')
            messages.append("✓ Text-to-Speech (TTS) offline engine initialized successfully.")
        except Exception as tts_init_err:
            messages.append("⚠ TTS engine failed initialization. Audio speakback will degrade gracefully.")
            logger.warning(f"TTS engine initialization failed: {tts_init_err}")
    except Exception as tts_err:
        messages.append("✗ Text-to-Speech module is unavailable.")
        logger.error(f"TTS module missing/erroneous: {tts_err}")

    logger.info(f"Auto-Fix process complete. Success: {success}")
    return success, messages
