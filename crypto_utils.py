import base64
import os
import re
import string
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.fernet import Fernet
import logging

logger = logging.getLogger("AetherCrypt.crypto")

# Common English words for scoring heuristic
COMMON_ENGLISH_WORDS = {
    "the", "be", "to", "of", "and", "a", "in", "that", "have", "i", "it", "for", "not",
    "on", "with", "he", "as", "you", "do", "at", "this", "but", "his", "by", "from",
    "they", "we", "say", "her", "she", "or", "an", "will", "my", "one", "all", "would",
    "there", "their", "what", "so", "up", "out", "if", "about", "who", "get", "which",
    "go", "me", "when", "make", "can", "like", "time", "no", "just", "him", "know",
    "take", "people", "into", "year", "your", "good", "some", "could", "them", "see",
    "other", "than", "then", "now", "look", "only", "come", "its", "over", "think",
    "also", "back", "after", "use", "two", "how", "our", "work", "first", "well", "way"
}

# English letter frequency distribution (standard reference)
ENGLISH_FREQ = {
    'a': 0.0817, 'b': 0.0150, 'c': 0.0278, 'd': 0.0425, 'e': 0.1270, 'f': 0.0223,
    'g': 0.0202, 'h': 0.0609, 'i': 0.0697, 'j': 0.0015, 'k': 0.0077, 'l': 0.0403,
    'm': 0.0241, 'n': 0.0675, 'o': 0.0751, 'p': 0.0193, 'q': 0.0010, 'r': 0.0599,
    's': 0.0633, 't': 0.0906, 'u': 0.0276, 'v': 0.0098, 'w': 0.0236, 'x': 0.0015,
    'y': 0.0197, 'z': 0.0007
}

# ----------------------------------------------------------------------
# Key Derivation
# ----------------------------------------------------------------------
def derive_key(password: str, salt: bytes, length: int = 32) -> bytes:
    """Derive a cryptographically strong key of specified length using PBKDF2."""
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=length,
        salt=salt,
        iterations=100000
    )
    return kdf.derive(password.encode('utf-8'))

# ----------------------------------------------------------------------
# AES-256-GCM
# ----------------------------------------------------------------------
def encrypt_aes_gcm(plaintext: str, password: str) -> str:
    """
    Encrypt text using AES-256-GCM.
    Output: base64(salt [16 bytes] + iv [12 bytes] + ciphertext [with tag])
    """
    try:
        salt = os.urandom(16)
        iv = os.urandom(12)
        key = derive_key(password, salt, 32)
        aesgcm = AESGCM(key)
        ciphertext = aesgcm.encrypt(iv, plaintext.encode('utf-8'), None)
        combined = salt + iv + ciphertext
        return base64.b64encode(combined).decode('utf-8')
    except Exception as e:
        logger.error(f"AES-256-GCM Encryption failed: {e}")
        raise ValueError(f"AES Encryption failed: {e}")

def decrypt_aes_gcm(ciphertext_b64: str, password: str) -> str:
    """Decrypt text using AES-256-GCM."""
    try:
        combined = base64.b64decode(ciphertext_b64.encode('utf-8'))
        if len(combined) < 28: # 16 (salt) + 12 (iv) + at least 1 byte ciphertext
            raise ValueError("Invalid ciphertext structure.")
        salt = combined[:16]
        iv = combined[16:28]
        ciphertext = combined[28:]
        key = derive_key(password, salt, 32)
        aesgcm = AESGCM(key)
        decrypted_bytes = aesgcm.decrypt(iv, ciphertext, None)
        return decrypted_bytes.decode('utf-8')
    except Exception as e:
        logger.error(f"AES-256-GCM Decryption failed: {e}")
        raise ValueError(f"AES Decryption failed. Please verify your password. Error: {e}")

# ----------------------------------------------------------------------
# Fernet
# ----------------------------------------------------------------------
def encrypt_fernet(plaintext: str, password: str) -> str:
    """Encrypt using Fernet symmetric encryption.

    Uses deterministic flag-byte routing for reliable decryption:
      - Flag byte 0x00: Direct Fernet key (password IS a 32-byte base64 key)
      - Flag byte 0x01: Password-derived key with random PBKDF2 salt

    Output: base64(flag [1 byte] [+ salt 16 bytes if flag=0x01] + Fernet token)
    """
    try:
        # Check if password is already a valid 32-byte base64-encoded Fernet key
        try:
            key_bytes = base64.urlsafe_b64decode(password.encode('utf-8'))
            if len(key_bytes) == 32:
                # Direct Fernet key — no derivation, flag 0x00
                key = password.encode('utf-8')
                fernet = Fernet(key)
                encrypted_bytes = fernet.encrypt(plaintext.encode('utf-8'))
                return base64.b64encode(b'\x00' + encrypted_bytes).decode('utf-8')
        except Exception:
            pass

        # Password-derived key with random salt — flag 0x01
        salt = os.urandom(16)
        derived = derive_key(password, salt, 32)
        key = base64.urlsafe_b64encode(derived)
        fernet = Fernet(key)
        encrypted_bytes = fernet.encrypt(plaintext.encode('utf-8'))
        return base64.b64encode(b'\x01' + salt + encrypted_bytes).decode('utf-8')
    except Exception as e:
        logger.error(f"Fernet Encryption failed: {e}")
        raise ValueError(f"Fernet Encryption failed: {e}")

def decrypt_fernet(ciphertext: str, password: str) -> str:
    """Decrypt using Fernet symmetric encryption.

    Reads the flag byte (0x00 = direct key, 0x01 = derived with salt)
    to determine the exact encryption path used.
    """
    try:
        combined = base64.b64decode(ciphertext.encode('utf-8'))
        if len(combined) < 2:
            raise ValueError("Invalid ciphertext structure (too short).")

        flag = combined[0]

        if flag == 0x00:
            # Direct Fernet key (no derivation)
            fernet_data = combined[1:]
            key_bytes = base64.urlsafe_b64decode(password.encode('utf-8'))
            if len(key_bytes) != 32:
                raise ValueError("Password is not a valid 32-byte Fernet key for flag=0x00.")
            key = password.encode('utf-8')
            fernet = Fernet(key)
            return fernet.decrypt(fernet_data).decode('utf-8')

        elif flag == 0x01:
            # Password-derived key with salt
            if len(combined) < 18:  # 1 (flag) + 16 (salt) + at least 1 byte
                raise ValueError("Invalid derived ciphertext structure.")
            salt = combined[1:17]
            fernet_data = combined[17:]
            derived = derive_key(password, salt, 32)
            key = base64.urlsafe_b64encode(derived)
            fernet = Fernet(key)
            return fernet.decrypt(fernet_data).decode('utf-8')

        else:
            raise ValueError(f"Unknown Fernet encryption flag: {flag}. Data may be corrupted.")
    except Exception as e:
        logger.error(f"Fernet Decryption failed: {e}")
        raise ValueError(f"Fernet Decryption failed. Verify key/password. Error: {e}")

# ----------------------------------------------------------------------
# GrokCipher (Fernet + Repeating-Key XOR Classical Dual-Key)
# ----------------------------------------------------------------------
def encrypt_grok_cipher(plaintext: str, fernet_password: str, classical_key: str) -> str:
    """
    Dual-key encryption:
    1. Encrypt text with Fernet using 'fernet_password'.
    2. Encrypt resulting base64 string using Repeating-Key XOR using 'classical_key'.
    Returns hex representation of the scrambled base64 string.
    """
    try:
        # Step 1: Fernet Encrypt
        fernet_out = encrypt_fernet(plaintext, fernet_password)
        
        # Step 2: Repeating-Key XOR
        xor_bytes = bytearray()
        classical_bytes = classical_key.encode('utf-8')
        if not classical_bytes:
            classical_bytes = b"AetherGrok"
            
        for i, char in enumerate(fernet_out.encode('utf-8')):
            xor_bytes.append(char ^ classical_bytes[i % len(classical_bytes)])
            
        return xor_bytes.hex()
    except Exception as e:
        logger.error(f"GrokCipher encryption failed: {e}")
        raise ValueError(f"GrokCipher encryption failed: {e}")

def decrypt_grok_cipher(hex_ciphertext: str, fernet_password: str, classical_key: str) -> str:
    """Decrypt GrokCipher dual-key payload."""
    try:
        ciphertext_bytes = bytes.fromhex(hex_ciphertext)
        
        # Step 1: Reverse XOR
        fernet_bytes = bytearray()
        classical_bytes = classical_key.encode('utf-8')
        if not classical_bytes:
            classical_bytes = b"AetherGrok"
            
        for i, byte in enumerate(ciphertext_bytes):
            fernet_bytes.append(byte ^ classical_bytes[i % len(classical_bytes)])
            
        fernet_str = fernet_bytes.decode('utf-8')
        
        # Step 2: Fernet Decrypt
        return decrypt_fernet(fernet_str, fernet_password)
    except Exception as e:
        logger.error(f"GrokCipher decryption failed: {e}")
        raise ValueError(f"GrokCipher decryption failed. Verify both keys. Error: {e}")

# ----------------------------------------------------------------------
# Classical & Custom Ciphers
# ----------------------------------------------------------------------

# 1. Caesar Cipher
def encrypt_caesar(text: str, shift: int) -> str:
    result = []
    for char in text:
        if char.isupper():
            result.append(chr((ord(char) - 65 + shift) % 26 + 65))
        elif char.islower():
            result.append(chr((ord(char) - 97 + shift) % 26 + 97))
        else:
            result.append(char)
    return "".join(result)

def decrypt_caesar(text: str, shift: int) -> str:
    return encrypt_caesar(text, -shift)

# 2. Vigenere Cipher
def encrypt_vigenere(text: str, key: str) -> str:
    if not key:
        return text
    key = key.lower()
    result = []
    key_idx = 0
    for char in text:
        if char.isalpha():
            shift = ord(key[key_idx % len(key)]) - 97
            if char.isupper():
                result.append(chr((ord(char) - 65 + shift) % 26 + 65))
            else:
                result.append(chr((ord(char) - 97 + shift) % 26 + 97))
            key_idx += 1
        else:
            result.append(char)
    return "".join(result)

def decrypt_vigenere(text: str, key: str) -> str:
    if not key:
        return text
    key = key.lower()
    result = []
    key_idx = 0
    for char in text:
        if char.isalpha():
            shift = ord(key[key_idx % len(key)]) - 97
            if char.isupper():
                result.append(chr((ord(char) - 65 - shift) % 26 + 65))
            else:
                result.append(chr((ord(char) - 97 - shift) % 26 + 97))
            key_idx += 1
        else:
            result.append(char)
    return "".join(result)

# 3. ROT13
def rot13(text: str) -> str:
    return encrypt_caesar(text, 13)

# 4. XOR Cipher (Symmetric single-byte or multi-byte string XOR)
def xor_cipher(text: str, key: str) -> str:
    if not key:
        return text
    key_bytes = key.encode('utf-8')
    text_bytes = text.encode('utf-8')
    out = bytearray()
    for i, b in enumerate(text_bytes):
        out.append(b ^ key_bytes[i % len(key_bytes)])
    # Return as base64 to avoid binary strings in UI
    return base64.b64encode(out).decode('utf-8')

def xor_decipher(b64_text: str, key: str) -> str:
    """
    Decrypt XOR ciphertext, handling both base64-encoded and raw input.

    Decides which decoding path to use by trying both and picking the result
    with the higher English readability score. This resolves the ambiguity
    when input looks like valid base64 but is actually raw ciphertext.
    """
    if not key:
        return b64_text

    candidates = []
    key_bytes = key.encode('utf-8')

    # Attempt 1: Base64 decode then XOR
    try:
        text_bytes = base64.b64decode(b64_text.encode('utf-8'))
        out = bytearray()
        for i, b in enumerate(text_bytes):
            out.append(b ^ key_bytes[i % len(key_bytes)])
        decoded_b64 = out.decode('utf-8', errors='replace')
        score_b64 = calculate_english_score(decoded_b64)
        candidates.append((score_b64, decoded_b64))
    except Exception:
        pass

    # Attempt 2: Raw byte XOR directly on input string
    try:
        text_bytes = b64_text.encode('utf-8')
        out = bytearray()
        for i, b in enumerate(text_bytes):
            out.append(b ^ key_bytes[i % len(key_bytes)])
        decoded_raw = out.decode('utf-8', errors='replace')
        score_raw = calculate_english_score(decoded_raw)
        candidates.append((score_raw, decoded_raw))
    except Exception:
        pass

    if candidates:
        # Return the result with the highest English readability score
        candidates.sort(key=lambda x: x[0], reverse=True)
        logger.debug(f"xor_decipher: chosen path scored {candidates[0][0]:.1f}/100")
        return candidates[0][1]

    # Ultimate fallback: raw XOR with no scoring
    text_bytes = b64_text.encode('utf-8')
    out = bytearray()
    for i, b in enumerate(text_bytes):
        out.append(b ^ key_bytes[i % len(key_bytes)])
    return out.decode('utf-8', errors='replace')

# 5. Reverse Cipher
def reverse_cipher(text: str) -> str:
    return text[::-1]

# 6. Custom Substitution Cipher
def custom_substitution(text: str, mapping_str: str, decrypt: bool = False) -> str:
    """
    mapping_str: comma-separated pairs like "A->X, B->Y" or "A:X, B:Y"
    """
    mapping = {}
    pairs = re.split(r'[,\s]+', mapping_str)
    for pair in pairs:
        if "->" in pair:
            parts = pair.split("->")
        elif ":" in pair:
            parts = pair.split(":")
        else:
            continue
        if len(parts) == 2:
            src = parts[0].strip()
            dst = parts[1].strip()
            if len(src) == 1 and len(dst) == 1:
                if decrypt:
                    mapping[dst] = src
                    mapping[dst.lower()] = src.lower()
                else:
                    mapping[src] = dst
                    mapping[src.lower()] = dst.lower()

    if not mapping:
        return text

    result = []
    for char in text:
        result.append(mapping.get(char, char))
    return "".join(result)

# ----------------------------------------------------------------------
# Heuristics & Scoring Engine for Auto-Detection
# ----------------------------------------------------------------------
def calculate_english_score(text: str) -> float:
    """
    Returns a score from 0.0 to 100.0 based on English text characteristics:
    - Ratio of readable characters.
    - Matches of common English words (large bonus).
    - Match with English letter frequency.
    """
    if not text:
        return 0.0
    
    # 1. Reject binary data
    printable_ratio = sum(1 for c in text if c in string.printable) / len(text)
    if printable_ratio < 0.85:
        return 0.0
    
    # Count normal alphabetic and space characters
    letters_only = "".join(c.lower() for c in text if c.isalpha())
    if not letters_only and len(text) > 5:
        return 0.0

    score = 0.0
    
    # 2. Match English Letter Frequency (using Chi-Squared style scoring or frequency difference sum)
    if len(letters_only) > 0:
        counts = {}
        for char in letters_only:
            counts[char] = counts.get(char, 0) + 1
        
        freq_diff = 0.0
        for char, expected_freq in ENGLISH_FREQ.items():
            actual_freq = counts.get(char, 0) / len(letters_only)
            freq_diff += abs(actual_freq - expected_freq)
        
        # Max theoretical frequency difference is around 2.0. Scale so smaller diff is higher score.
        frequency_score = max(0.0, (2.0 - freq_diff) / 2.0) * 30.0
        score += frequency_score

    # 3. Common English Words Check (Massive boost)
    words = re.findall(r'[a-zA-Z]+', text.lower())
    matched_words = 0
    if words:
        for word in words:
            if word in COMMON_ENGLISH_WORDS:
                matched_words += 1
        
        match_ratio = matched_words / len(words)
        word_score = match_ratio * 70.0
        score += word_score

    # Apply penalty for excessive non-alphanumeric punctuation (likely gibberish)
    punc_count = sum(1 for c in text if c in string.punctuation)
    if len(text) > 0:
        punc_ratio = punc_count / len(text)
        if punc_ratio > 0.3:
            score *= 0.5

    return min(100.0, score)

def auto_detect_and_decrypt(ciphertext: str) -> list:
    """
    Run heuristic analysis to identify likely ciphers and decrypt them.
    Returns: A list of dicts sorted by English score descending:
        [{"cipher": "Caesar (Shift 3)", "text": "...", "score": 92.5, "key": "3"}]
    """
    candidates = []
    
    # Clean string
    ciphertext_clean = ciphertext.strip()
    if not ciphertext_clean:
        return []

    # 1. Try Reverse
    rev_text = reverse_cipher(ciphertext_clean)
    rev_score = calculate_english_score(rev_text)
    if rev_score > 25.0:
        candidates.append({
            "cipher": "Reverse Cipher",
            "text": rev_text,
            "score": rev_score,
            "key": "N/A"
        })

    # 2. Try ROT13 & Caesar shifts
    best_caesar = None
    best_caesar_score = -1.0
    best_shift = 0
    
    for shift in range(1, 26):
        decrypted = decrypt_caesar(ciphertext_clean, shift)
        score = calculate_english_score(decrypted)
        if score > best_caesar_score:
            best_caesar_score = score
            best_caesar = decrypted
            best_shift = shift

    if best_caesar_score > 25.0:
        name = "ROT13 Cipher" if best_shift == 13 else f"Caesar Cipher"
        candidates.append({
            "cipher": name,
            "text": best_caesar,
            "score": best_caesar_score,
            "key": f"Shift {best_shift}"
        })

    # 3. Try Base64 Decoding
    try:
        # Match base64 characters
        if re.match(r'^[A-Za-z0-9+/=\s]+$', ciphertext_clean):
            decoded_bytes = base64.b64decode(ciphertext_clean.encode('utf-8'), validate=True)
            decoded_text = decoded_bytes.decode('utf-8', errors='ignore')
            b64_score = calculate_english_score(decoded_text)
            if b64_score > 20.0:
                candidates.append({
                    "cipher": "Base64 Encoding",
                    "text": decoded_text,
                    "score": b64_score,
                    "key": "N/A"
                })
    except Exception:
        pass

    # 4. Try Single-Byte XOR
    best_xor = None
    best_xor_score = -1.0
    best_xor_key = 0
    
    # Check if input is hex representation
    hex_bytes = None
    try:
        if len(ciphertext_clean) % 2 == 0 and re.match(r'^[0-9a-fA-F]+$', ciphertext_clean):
            hex_bytes = bytes.fromhex(ciphertext_clean)
    except Exception:
        pass

    for key_val in range(1, 256):
        try:
            if hex_bytes:
                dec_bytes = bytearray(b ^ key_val for b in hex_bytes)
                dec_text = dec_bytes.decode('utf-8', errors='ignore')
            else:
                # Treat raw text bytes
                dec_bytes = bytearray(ord(b) ^ key_val for b in ciphertext_clean)
                dec_text = dec_bytes.decode('utf-8', errors='ignore')
            
            score = calculate_english_score(dec_text)
            if score > best_xor_score:
                best_xor_score = score
                best_xor = dec_text
                best_xor_key = key_val
        except Exception:
            continue

    if best_xor_score > 25.0:
        candidates.append({
            "cipher": f"XOR Cipher",
            "text": best_xor,
            "score": best_xor_score,
            "key": f"Single-byte Key {best_xor_key} (Hex: {hex(best_xor_key)})"
        })

    # 5. Try Vigenere with common keys dictionary
    vigenere_dict = ["key", "password", "secret", "crypto", "aether", "cipher", "admin", "guest", "safe"]
    best_vig_score = -1.0
    best_vig_text = ""
    best_vig_key = ""
    for k in vigenere_dict:
        dec = decrypt_vigenere(ciphertext_clean, k)
        score = calculate_english_score(dec)
        if score > best_vig_score:
            best_vig_score = score
            best_vig_text = dec
            best_vig_key = k
            
    if best_vig_score > 35.0: # require higher threshold for vigenere dictionary match
        candidates.append({
            "cipher": "Vigenere Cipher",
            "text": best_vig_text,
            "score": best_vig_score,
            "key": f"Dictionary key '{best_vig_key}'"
        })

    # Sort candidates by readability score descending
    candidates.sort(key=lambda x: x["score"], reverse=True)
    
    # If no candidate scored reasonably, append raw output as Unknown
    if not candidates or candidates[0]["score"] < 10.0:
        candidates.append({
            "cipher": "Could not automatically identify classical cipher.",
            "text": "Try manually specifying the cipher / password.",
            "score": 0.0,
            "key": "None"
        })
        
    return candidates
