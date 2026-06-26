import json
import logging
import time
import urllib.request
import threading
from utils import get_setting

logger = logging.getLogger("AetherCrypt.updater")

CURRENT_VERSION = "1.0"


def check_for_updates(current_version=CURRENT_VERSION) -> tuple:
    """
    Checks the update server for a newer version.
    Returns:
        tuple: (has_update, latest_version, changelog, download_url)
    """
    logger.info(f"Checking for updates. Current version: {current_version}")
    
    server_url = get_setting("mock_server_url", "http://localhost:8000/update")
    
    try:
        # Try to make a real request (will fail gracefully if server is offline)
        with urllib.request.urlopen(server_url, timeout=3.0) as response:
            if response.status == 200:
                data = json.loads(response.read().decode('utf-8'))
                latest_version = data.get("version", "1.0")
                changelog = data.get("changelog", "No changelog provided.")
                download_url = data.get("download_url", "")
                
                # Simple version comparison (e.g. "1.1" > "1.0")
                has_update = latest_version > current_version
                logger.info(f"Update check succeeded. Latest: {latest_version}. Has update: {has_update}")
                return has_update, latest_version, changelog, download_url
    except Exception as e:
        logger.warning(f"Could not reach update server ({e}). Falling back to simulated update response.")
    
    # Mock update response for demonstration/skeleton purposes
    # We simulate that a v1.1 is available if the current is v1.0
    mock_latest = "1.1"
    mock_changelog = (
        "• Added Military-grade AES-256-GCM support\n"
        "• Universal Auto-Decoder heuristics optimized\n"
        "• Offline TTS voice enhancements\n"
        "• Batch document encryptor for PDFs, DOCX, XLSX\n"
        "• Added robust 'Auto-Fix' self-healing routines"
    )
    mock_url = "https://aethercrypt.org/downloads/aethercrypt_v1.1.zip"
    
    has_update = mock_latest > current_version
    return has_update, mock_latest, mock_changelog, mock_url


def run_simulated_download(version: str, progress_callback, complete_callback):
    """
    Simulates downloading the update with progress increments.
    Runs inside a background thread so it doesn't freeze the GUI.
    """
    def _download():
        logger.info(f"Starting simulated download for version {version}")
        try:
            steps = [
                (10, "Connecting to AetherCrypt secure server..."),
                (25, "Downloading update package (24.5 MB)..."),
                (45, "Downloading security signatures..."),
                (70, "Verifying checksum SHA-256 hashes..."),
                (90, "Extracting installation package..."),
                (100, "Update package ready. Restart required.")
            ]
            
            for percent, status in steps:
                time.sleep(0.6) # simulate latency
                if progress_callback:
                    progress_callback(percent, status)
            
            logger.info(f"Simulated download for version {version} completed successfully.")
            if complete_callback:
                complete_callback(True, "Update downloaded successfully! Please restart the app to apply.")
        except Exception as err:
            logger.error(f"Simulated download failed: {err}")
            if complete_callback:
                complete_callback(False, f"Download failed: {err}")

    t = threading.Thread(target=_download, daemon=True)
    t.start()
