"""
AetherCrypt License Module — Pro License Key Validation & Feature Gating.

Implements a stubbed license key system:
- Free Tier: Standard text encryption (AES/Fernet), basic classical cipher solvers.
- Pro Tier: Document encryption/decryption (PDF, DOCX, XLSX), advanced voice controls,
  batch processing, and priority support.

License keys are stored alongside settings. Validation is currently stubbed:
any key matching the "AETHER-PRO-" format with valid structure and check digit is accepted.
"""

import os
import json
import hashlib
import logging
import string

logger = logging.getLogger("AetherCrypt.license")

# Base directory: same as utils
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LICENSE_FILE = os.path.join(BASE_DIR, ".license.json")

# ------------------------------------------------------------------
# Pro Feature Definitions
# ------------------------------------------------------------------
PRO_FEATURES = {
    "documents": {
        "name": "Document Cryptography",
        "description": "Encrypt/Decrypt PDF, DOCX, and XLSX files",
    },
    "advanced_voice": {
        "name": "Advanced Voice Controls",
        "description": "Transcribe & Encrypt, Transcribe & Decrypt from speech",
    },
    "batch_processing": {
        "name": "Batch Processing",
        "description": "Process multiple files in sequence",
    },
    "priority_support": {
        "name": "Priority Support",
        "description": "Priority technical support access",
    },
}

FREE_FEATURES = {
    "text_encrypt": "Standard text encryption (AES-256-GCM, Fernet)",
    "text_decrypt": "Manual text decryption",
    "classical_ciphers": "Classical cipher solvers (Caesar, Vigenere, ROT13, Base64, XOR, Reverse, Substitution)",
    "auto_detect": "Universal classical cipher auto-detection",
    "basic_voice": "Basic voice transcription",
    "history": "Operation history",
}

# ------------------------------------------------------------------
# License Storage
# ------------------------------------------------------------------
def load_license():
    """Load saved license key from .license.json."""
    if not os.path.exists(LICENSE_FILE):
        logger.info("No license file found. Using Free Tier.")
        return {"key": "", "status": "free", "message": "Free Tier — no license key activated."}

    try:
        with open(LICENSE_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            return {
                "key": data.get("key", ""),
                "status": data.get("status", "free"),
                "message": data.get("message", ""),
            }
    except Exception as e:
        logger.error(f"Failed to load license file: {e}")
        return {"key": "", "status": "free", "message": "Could not read license. Defaulting to Free Tier."}


def save_license(key, status, message=""):
    """Save license information to .license.json."""
    try:
        data = {
            "key": key,
            "status": status,
            "message": message,
        }
        with open(LICENSE_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4)
        logger.info(f"License saved. Status: {status}")
        return True
    except Exception as e:
        logger.error(f"Failed to save license: {e}")
        return False


# ------------------------------------------------------------------
# License Key Validation (Stubbed)
# ------------------------------------------------------------------
def validate_license_key(key: str) -> dict:
    """
    Validate a license key.

    Stubbed validation rules (for demonstration):
      - Free keys: empty string or "FREE" -> Free Tier
      - Pro keys must:
        1. Start with "AETHER-PRO-"
        2. Have format: AETHER-PRO-XXXX-XXXX-XXXX-XXXX (4 groups of 4 alphanumeric chars after prefix)
        3. Have a valid check digit (last character = simple hash of preceding chars)

    Returns dict: {"valid": bool, "tier": "free"|"pro", "message": str}
    """
    if not key or key.strip().upper() in ("", "FREE", "FREE TIER"):
        return {"valid": True, "tier": "free", "message": "Free Tier activated. Upgrade to Pro for document and advanced voice features."}

    key = key.strip()

    # Pro key format check
    if not key.startswith("AETHER-PRO-"):
        return {"valid": False, "tier": "free", "message": "Invalid license key format. Pro keys start with 'AETHER-PRO-'."}

    # Extract the code portion: "AETHER-PRO-" is 11 chars
    code_part = key[11:]
    segments = code_part.split("-")

    if len(segments) != 4:
        return {"valid": False, "tier": "free", "message": "Invalid license key format. Expected: AETHER-PRO-XXXX-XXXX-XXXX-XXXX"}

    for seg in segments:
        if len(seg) != 4 or not all(c in string.hexdigits for c in seg):
            return {"valid": False, "tier": "free", "message": "Invalid license key format. Each segment must be 4 hex characters (0-9, A-F)."}

    # Check digit: last character of the whole key should equal
    # the hex-encoded hash (first nibble) of the preceding characters
    preceding = key[:-1]  # Everything except last char
    check_hash = hashlib.md5(preceding.encode('utf-8')).hexdigest()[0].upper()
    if key[-1].upper() != check_hash:
        return {"valid": False, "tier": "free", "message": "License key checksum failed. Key may be corrupted or invalid."}

    return {"valid": True, "tier": "pro", "message": "AetherCrypt Pro activated! All features unlocked."}


def activate_license(key: str) -> dict:
    """
    Attempt to activate a license key.
    Returns dict: {"success": bool, "tier": "free"|"pro", "message": str}
    """
    result = validate_license_key(key)

    if result["valid"]:
        save_license(key, result["tier"], result["message"])
        logger.info(f"License activated: {result['tier']} tier")
    else:
        logger.warning(f"License activation failed: {result['message']}")

    return {
        "success": result["valid"],
        "tier": result["tier"],
        "message": result["message"],
    }


def deactivate_license():
    """Reset to Free Tier."""
    save_license("", "free", "Free Tier — no license key activated.")
    logger.info("License deactivated. Reverted to Free Tier.")


# ------------------------------------------------------------------
# Feature Gating
# ------------------------------------------------------------------
def get_license_status() -> dict:
    """Get current license status with tier info."""
    lic = load_license()
    return lic


def is_pro() -> bool:
    """Check if the current installation has a valid Pro license."""
    lic = load_license()
    return lic.get("status") == "pro"


def check_feature_access(feature_name: str) -> bool:
    """
    Check if the current license allows access to a specific feature.

    Parameters:
        feature_name: One of PRO_FEATURES keys ("documents", "advanced_voice",
                      "batch_processing", "priority_support").

    Returns:
        bool: True if the user can access the feature.
    """
    if feature_name in PRO_FEATURES:
        return is_pro()
    # Free features are always accessible
    return True


def get_feature_list():
    """Return a dict of all features and their availability."""
    pro = is_pro()
    features = {}
    for fname, finfo in FREE_FEATURES.items():
        features[fname] = {"name": finfo, "available": True, "tier": "free"}
    for fname, finfo in PRO_FEATURES.items():
        features[fname] = {"name": finfo["name"], "description": finfo["description"], "available": pro, "tier": "pro"}
    return features


def get_license_display() -> str:
    """
    Return a human-readable license status string for the UI.
    """
    lic = load_license()
    if lic.get("status") == "pro":
        return "✅ AetherCrypt PRO — All features unlocked"
    else:
        return "🔓 AetherCrypt Free Tier — Upgrade to Pro for document & advanced voice features"


def get_license_key_display() -> str:
    """Return the stored license key (masked for UI display)."""
    lic = load_license()
    key = lic.get("key", "")
    if not key:
        return ""
    if len(key) > 8:
        return key[:4] + "..." + key[-4:]
    return key