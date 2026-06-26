# AetherCrypt Desktop Cryptographic Suite v1.0

AetherCrypt is a secure, user-friendly, and highly resilient offline-first desktop cryptographic suite. It combines modern military-grade encryption with universal classic cipher auto-decryption, offline voice controls, and multi-format document batch processing. Built with self-healing and auto-fixing robustness, AetherCrypt ensures that privacy remains accessible to anyone, regardless of technical background or internet connectivity.

---

## Key Features

1. **Modern Encryption (Encrypt Tab)**
   - **AES-256-GCM**: Authentic military-grade symmetric encryption with authenticated dynamic salt and initialization vectors (IV).
   - **Fernet**: Secure symmetric encryption from Python's Cryptography library.
   - **GrokCipher (Pro)**: A customized, high-security dual-key setup merging Fernet symmetric encryption with a classical repeating-key XOR cipher.

2. **Universal Decryptor (Decrypt Tab)**
   - **Auto-Detect**: Heuristic analysis engine that scans ciphertext payloads to identify and decrypt classical ciphers automatically (Caesar, ROT13, Vigenere, XOR, Reverse, and Base64).
   - **Custom Substitution Maps**: Decode custom single-character mapping configurations.

3. **Hands-Free Voice Mode (Voice Mode Tab)**
   - **Speech-to-Text**: Offline voice recognition using SpeechRecognition.
   - **Text-to-Speech (TTS)**: Clean, natural offline TTS feedback using pyttsx3.
   - **Graceful Degradation**: System detects hardware or driver failures silently, logging errors and degrading gracefully to standard text entry without crashing.

4. **Pro Batch Document Cryptography (Documents Tab)**
   - Seamlessly extracts text, encrypts or decrypts it, and writes back cleanly to **PDF**, **DOCX**, **XLSX**, and **TXT** files.
   - Multi-page wrapping is completely supported—including an offline-compiled raw PDF 1.4 layout generator built from scratch!

5. **Self-Healing Diagnostics (Settings Tab)**
   - **Auto-Fix Routine**: Instant checks for write permissions, configuration sanity, database/settings corruption, library installation states, and voice hardware. Automatically heals file and settings corruptions on the fly.

6. **History Logs (History Tab)**
   - View, search, and filter a local searchable log of all past cryptographic operations.

---

## File Structure

```text
aethercrypt/
├── main.py              # Application entrypoint with global exception hooks
├── gui.py               # CustomTkinter dark-themed desktop GUI design
├── crypto_utils.py      # AES-256-GCM, Fernet, GrokCipher, and heuristic auto-detector
├── voice_handler.py     # Thread-safe speech recognition and pyttsx3 voice feedback
├── document_handler.py  # File reader & writer for PDF, DOCX, XLSX, and TXT format
├── updater.py           # Simulated offline-capable background updates engine
├── utils.py             # Config loading/saving, logger configuration, and Auto-Fix diagnostics
├── license.py            # Pro License key validation & feature gating (Free vs Pro tiers)
├── requirements.txt     # Pinned Python package dependencies
└── README.md            # Extensive setup and usage manual
```

---

## Local Development & Setup

### Prerequisites

- **Python 3.10 to 3.12** is recommended.
- **Audio Hardware**: Working microphone and sound drivers are recommended for Voice Mode (standard text fallback is used if absent).

### Installation Steps

1. **Clone the Repository**
   ```bash
   git clone <repository-url> aethercrypt
   cd aethercrypt
   ```

2. **Set up Virtual Environment**
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows, use: venv\Scripts\activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run AetherCrypt**
   ```bash
   python main.py
   ```

---

## System Usage Guide

### 1. Encrypting Plaintext
- Navigate to the **Encrypt** tab.
- Type or paste your plaintext into the left panel.
- Choose your algorithm from the dropdown. For **GrokCipher**, enter both Passphrase 1 and Passphrase 2 (dual-key).
- Click **LOCK & ENCRYPT**. Copy the ciphertext or save it directly as a text file.

### 2. Classical Cipher Auto-Detection
- Navigate to the **Decrypt** tab.
- Paste a scrambled message into the ciphertext input.
- Click **AUTO-DETECT**.
- View the **Heuristic Detection Report** in the output panel. It ranks identified ciphers with an English readability confidence score (0-100%).

### 3. Protecting Documents
- Navigate to the **Documents** tab.
- Select your document (PDF, Word, Excel, or Text).
- Choose **Encrypt Document** or **Decrypt Document** along with your algorithm and secure passphrase.
- Click **EXECUTE SECURE DOCUMENT CONVERSION**. The text will be processed and saved cleanly to your output destination.

### 4. Running Auto-Fix
- If you notice any issues or missing drivers, navigate to the **Settings** tab.
- Click the green **RUN AUTO-FIX ROUTINES** button.
- Review the compiled diagnostic popup showing checked capabilities and self-healed files.

---

## PyInstaller Desktop Packaging

To compile AetherCrypt into a single executable application for offline distribution, use **PyInstaller**:

### 1. Single Executable Build Command

Run the following command inside your virtual environment to bundle all resources, assets, and libraries:

```bash
pyinstaller --noconfirm --onedir --windowed --name "AetherCrypt" \
  --add-data "settings.json:." \
  --collect-all customtkinter \
  main.py
```

*Note on platform-specific assets: CustomTkinter requires its theme and widget assets packaged together. PyInstaller handles this beautifully with `--collect-all customtkinter`.*

### 2. Output Build Artifacts

Once the compilation finishes:
- The executable folder is created inside the `dist/AetherCrypt/` directory.
- Run `dist/AetherCrypt/AetherCrypt` (Linux/Mac) or `dist/AetherCrypt/AetherCrypt.exe` (Windows) to launch.

---
## License & Pro Features

AetherCrypt uses a **Freemium / Paid License** model:

### 🔓 Free Tier
- Standard text encryption (AES-256-GCM, Fernet)
- Basic classical cipher solvers (Caesar, Vigenere, Base64, XOR, ROT13, Reverse, Substitution)
- Manual decryption with password
- Universal classical cipher auto-detection
- Basic voice transcription
- Operation history

### 🔑 Pro Tier ($29.99 one-time)
- **Document Cryptography**: Encrypt/Decrypt PDF, DOCX, and XLSX files
- **Advanced Voice Controls**: Speech-to-encryption and speech-to-decryption
- **Batch Processing**: Process multiple files in sequence
- **Priority Support**: Priority technical support access

### Activating Pro
1. Go to **Settings → License & Pro Upgrades**
2. Enter a valid Pro license key (format: `AETHER-PRO-XXXX-XXXX-XXXX-XXXX`)
3. Click **ACTIVATE PRO**
4. The app immediately unlocks all Pro features

A **demo Pro key** is pre-filled in the license entry field. The validation uses a simple checksum algorithm — in production, this would connect to a license server.

---
## Free vs Pro Feature Matrix

| Feature | Free | Pro |
|---------|:----:|:---:|
| Text Encryption (AES-256-GCM, Fernet, GrokCipher) | ✅ | ✅ |
| Text Decryption | ✅ | ✅ |
| Classical Cipher Solvers | ✅ | ✅ |
| Universal Auto-Detection | ✅ | ✅ |
| Basic Voice Transcription | ✅ | ✅ |
| Operation History | ✅ | ✅ |
| Document Crypto (PDF, DOCX, XLSX) | ❌ | ✅ |
| Advanced Voice (Encrypt/Decrypt via Speech) | ❌ | ✅ |
| Batch Processing | ❌ | ✅ |
| Priority Support | ❌ | ✅ |

---

All application operations, thread dispatches, and warning events are logged to:
`aethercrypt.log`

Check this log file directly if you encounter any system driver errors or unhandled crashes.

---

## Developer and Team Ratification
- **Author**: Lead Software Engineer, Team AetherCrypt
- **Endorsed By**: Business & Strategic Lead
- **Ratification Date**: 2026-06-21
