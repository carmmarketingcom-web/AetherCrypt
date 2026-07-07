"""
AetherCrypt License Module — Pro License Key Validation & Feature Gating.

Implements a stubbed license key system with 30-day trial:
- Free Tier: Standard text encryption (AES/Fernet), basic classical cipher solvers.
- Trial: Full Pro features for 30 days from first launch.
- Pro Tier: Document encryption/decryption (PDF, DOCX, XLSX), advanced voice controls,
  batch processing, and priority support.

Data Trust Guarantee: Users who encrypt documents during trial or Pro always retain
the ability to decrypt them, even if the license expires.
"""

import os
import json
import hashlib
import logging
import string
import datetime

logger = logging.getLogger("AetherCrypt.license")

# Base directory: same as utils
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
LICENSE_FILE = os.path.join(BASE_DIR, ".license.json")

TRIAL_DURATION_DAYS = 30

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

def _get_default_license():
    """Return the default license dict (Free Tier)."""
    return {
        "key": "",
        "status": "free",
        "message": "Free Tier — no license key activated.",
        "trial_start": None,
        "ever_had_pro_or_trial": False,
    }


def load_license():
    """
    Load saved license from .license.json.
    Auto-starts a 30-day trial for first-time users.
    """
    if not os.path.exists(LICENSE_FILE):
        logger.info("No license file found. Starting 30-day trial.")
        now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
        lic = _get_default_license()
        lic["status"] = "trial"
        lic["message"] = f"30-day trial active. {TRIAL_DURATION_DAYS} days remaining."
        lic["trial_start"] = now_iso
        lic["ever_had_pro_or_trial"] = True
        _write_license(lic)
        return lic

    try:
        with open(LICENSE_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
            lic = _get_default_license()
            lic["key"] = data.get("key", "")
            lic["status"] = data.get("status", "free")
            lic["message"] = data.get("message", "")
            lic["trial_start"] = data.get("trial_start", None)
            lic["ever_had_pro_or_trial"] = data.get("ever_had_pro_or_trial", False)

            # If status is "free" and user never had trial, start one now
            if lic["status"] == "free" and not lic["ever_had_pro_or_trial"] and not lic["key"]:
                logger.info("No prior license found. Auto-starting 30-day trial.")
                now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
                lic["status"] = "trial"
                lic["trial_start"] = now_iso
                lic["ever_had_pro_or_trial"] = True
                lic["message"] = f"30-day trial active. {TRIAL_DURATION_DAYS} days remaining."
                _write_license(lic)
                return lic

            # If trial but trial_start is somehow missing, fix it
            if lic["status"] == "trial" and not lic["trial_start"]:
                now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
                lic["trial_start"] = now_iso
                _write_license(lic)

            return lic
    except Exception as e:
        logger.error(f"Failed to load license file: {e}")
        return _get_default_license()


def _write_license(lic_dict):
    """Write license dict to .license.json."""
    try:
        data = {
            "key": lic_dict.get("key", ""),
            "status": lic_dict.get("status", "free"),
            "message": lic_dict.get("message", ""),
            "trial_start": lic_dict.get("trial_start", None),
            "ever_had_pro_or_trial": lic_dict.get("ever_had_pro_or_trial", False),
        }
        with open(LICENSE_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4)
        logger.info(f"License saved. Status: {data['status']}")
        return True
    except Exception as e:
        logger.error(f"Failed to save license: {e}")
        return False


def save_license(key, status, message=""):
    """Save license information to .license.json, preserving trial history."""
    existing = load_license()
    data = {
        "key": key,
        "status": status,
        "message": message,
        "trial_start": existing.get("trial_start", None),
        "ever_had_pro_or_trial": existing.get("ever_had_pro_or_trial", False) or status == "pro",
    }
    # If status is "pro", mark ever_had_pro_or_trial
    if status == "pro":
        data["ever_had_pro_or_trial"] = True
    return _write_license(data)


# ------------------------------------------------------------------
# License Key Validation (Stubbed)
# ------------------------------------------------------------------
def validate_license_key(key: str) -> dict:
    """
    Validate a license key (stubbed for demonstration).
    Returns dict: {"valid": bool, "tier": "free"|"pro", "message": str}
    """
    if not key or key.strip().upper() in ("", "FREE", "FREE TIER"):
        return {"valid": True, "tier": "free", "message": "Free Tier activated. Upgrade to Pro for document and advanced voice features."}

    key = key.strip()

    if not key.startswith("AETHER-PRO-"):
        return {"valid": False, "tier": "free", "message": "Invalid license key format. Pro keys start with 'AETHER-PRO-'."}

    code_part = key[11:]
    segments = code_part.split("-")

    if len(segments) != 4:
        return {"valid": False, "tier": "free", "message": "Invalid license key format. Expected: AETHER-PRO-XXXX-XXXX-XXXX-XXXX"}

    for seg in segments:
        if len(seg) != 4 or not all(c in string.hexdigits for c in seg):
            return {"valid": False, "tier": "free", "message": "Invalid license key format. Each segment must be 4 hex characters (0-9, A-F)."}

    preceding = key[:-1]
    check_hash = hashlib.md5(preceding.encode('utf-8')).hexdigest()[0].upper()
    if key[-1].upper() != check_hash:
        return {"valid": False, "tier": "free", "message": "License key checksum failed. Key may be corrupted or invalid."}

    return {"valid": True, "tier": "pro", "message": "AetherCrypt Pro activated! All features unlocked."}


def activate_license(key: str) -> dict:
    """Attempt to activate a license key."""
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
    """Reset to Free Tier, preserving trial history."""
    existing = load_license()
    _write_license({
        "key": "",
        "status": "free",
        "message": "Free Tier — license deactivated.",
        "trial_start": existing.get("trial_start", None),
        "ever_had_pro_or_trial": existing.get("ever_had_pro_or_trial", True),
    })
    logger.info("License deactivated. Reverted to Free Tier.")


# ------------------------------------------------------------------
# Trial Helpers
# ------------------------------------------------------------------
def get_trial_days_remaining() -> int:
    """
    Return the number of remaining trial days.
    Returns 0 if trial never started or has expired.
    """
    lic = load_license()
    if lic["status"] != "trial":
        return 0
    trial_start = lic.get("trial_start")
    if not trial_start:
        return 0
    try:
        start = datetime.datetime.fromisoformat(trial_start)
        now = datetime.datetime.now(datetime.timezone.utc)
        elapsed = (now - start).days
        remaining = TRIAL_DURATION_DAYS - elapsed
        return max(0, remaining)
    except Exception:
        return 0


def is_trial_active() -> bool:
    """Check if the user is currently in an active trial period."""
    lic = load_license()
    if lic["status"] != "trial":
        return False
    remaining = get_trial_days_remaining()
    return remaining > 0


def is_trial_expired() -> bool:
    """Check if the trial period has ended."""
    lic = load_license()
    if lic["status"] != "trial":
        return False
    remaining = get_trial_days_remaining()
    return remaining <= 0


# ------------------------------------------------------------------
# Feature Gating
# ------------------------------------------------------------------
def get_license_status() -> dict:
    """Get current license status with tier info."""
    lic = load_license()
    # Compute effective display status
    effective = lic["status"]
    if effective == "trial":
        remaining = get_trial_days_remaining()
        if remaining <= 0:
            effective = "trial_expired"
    return {
        "key": lic.get("key", ""),
        "status": effective,
        "raw_status": lic.get("status", "free"),
        "message": get_license_display(),
        "trial_days_remaining": get_trial_days_remaining(),
        "ever_had_pro_or_trial": lic.get("ever_had_pro_or_trial", False),
    }


def is_pro() -> bool:
    """Check if the current installation has a valid Pro license."""
    lic = load_license()
    return lic.get("status") == "pro"


def check_feature_access(feature_name: str, operation: str = "encrypt") -> bool:
    """
    Check if the current license allows access to a specific feature.

    Parameters:
        feature_name: One of PRO_FEATURES keys ("documents", "advanced_voice",
                      "batch_processing", "priority_support").
        operation: "encrypt" or "decrypt". Decrypt operations on documents
                   are always allowed if the user has ever had trial or Pro.

    Returns:
        bool: True if the user can access the feature.
    """
    if feature_name not in PRO_FEATURES:
        # Free features are always accessible
        return True

    # Pro features
    if is_pro():
        return True

    if is_trial_active():
        return True

    # Data Trust Guarantee: Decrypt is always allowed for documents
    # if the user has ever had a trial or Pro license
    if feature_name == "documents" and operation == "decrypt":
        lic = load_license()
        if lic.get("ever_had_pro_or_trial", False):
            logger.info("Data Trust Guarantee: document decrypt allowed for prior trial/Pro user.")
            return True

    # Trial expired or never had access
    return False


def get_feature_list():
    """Return a dict of all features and their availability."""
    pro = is_pro()
    trial = is_trial_active()
    has_pro_or_trial = pro or trial
    features = {}
    for fname, finfo in FREE_FEATURES.items():
        features[fname] = {"name": finfo, "available": True, "tier": "free"}
    for fname, finfo in PRO_FEATURES.items():
        features[fname] = {
            "name": finfo["name"],
            "description": finfo["description"],
            "available": has_pro_or_trial,
            "tier": "pro",
        }
    return features


def get_license_display() -> str:
    """
    Return a human-readable license status string for the UI.
    """
    lic = load_license()
    status = lic.get("status", "free")

    if status == "pro":
        return "✅ AetherCrypt PRO — All features unlocked"

    if status == "trial":
        remaining = get_trial_days_remaining()
        if remaining > 0:
            return f"🔓 AetherCrypt Trial — {remaining} day(s) remaining"
        else:
            return "⏳ AetherCrypt Trial — Expired. Upgrade to Pro to continue."

    if lic.get("ever_had_pro_or_trial", False):
        return "🔓 AetherCrypt Free — Prior trial/Pro. Decryption always available."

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