import os
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk

# Import modules from AetherCrypt
import utils
import crypto_utils
import voice_handler
import document_handler
import updater
import license as license_module

# Set theme and color options
ctk.set_appearance_mode(utils.get_setting("theme", "dark"))
ctk.set_default_color_theme("blue")  # modern blue theme


class AetherCryptApp(ctk.CTk):
    def __init__(self):
        super().__init__()

        # Window Settings
        self.title("AetherCrypt Desktop Cryptographic Suite v1.0")
        self.geometry("1100x700")
        self.minimum_size = (900, 600)

        # Logging logger reference
        self.logger = utils.logger
        self.logger.info("Initializing CustomTkinter GUI.")

        # Ensure window-close is handled cleanly
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        # Layout Main Frames
        self.grid_rowconfigure(0, weight=1)
        self.grid_columnconfigure(0, weight=1)

        # Tabview Setup (6 Tabs)
        self.tabview = ctk.CTkTabview(self, segmented_button_selected_color="#1f6aa5", segmented_button_unselected_hover_color="#144870")
        self.tabview.grid(row=0, column=0, padx=15, pady=10, sticky="nsew")

        self.tabview.add("Encrypt")
        self.tabview.add("Decrypt")
        self.tabview.add("Voice Mode")
        self.tabview.add("Documents")
        self.tabview.add("History")
        self.tabview.add("Settings")

        # Global status bar at bottom
        self.status_bar = ctk.CTkLabel(self, text="Ready | AetherCrypt Offline Security Active", anchor="w", font=("Courier", 12))
        self.status_bar.grid(row=1, column=0, padx=15, pady=(0, 5), sticky="ew")

        # Create GUI elements inside each tab
        self.create_encrypt_tab()
        self.create_decrypt_tab()
        self.create_voice_tab()
        self.create_documents_tab()
        self.create_history_tab()
        self.create_settings_tab()

        # Check for initial capabilities
        self.run_startup_diagnostics()

    def set_status(self, text: str):
        """Update the global status bar."""
        self.status_bar.configure(text=f"Status: {text}")

    def on_close(self):
        self.logger.info("AetherCrypt app shutting down.")
        self.destroy()
        sys.exit(0)

    def run_startup_diagnostics(self):
        """Silently verify writing capability and load history on startup."""
        try:
            # Re-verify write permission & fix settings
            utils.load_settings()
            # Check license status
            lic_status = license_module.get_license_status()
            raw_status = lic_status["raw_status"]
            if raw_status == "pro":
                self.set_status("AetherCrypt PRO initialized. All features unlocked. Environment secure.")
            elif raw_status == "trial":
                days = lic_status["trial_days_remaining"]
                if days > 0:
                    self.set_status(f"AetherCrypt Trial active — {days} day(s) remaining. All features unlocked.")
                else:
                    self.set_status("AetherCrypt Trial expired. Pro features locked. Decryption still available.")
            else:
                self.set_status("AetherCrypt initialized successfully. Free Tier active. Environment secure.")
        except Exception as e:
            self.set_status(f"Diagnostics Alert: {e}")

    # ==================================================================
    # 1. ENCRYPT TAB
    # ==================================================================
    def create_encrypt_tab(self):
        tab = self.tabview.tab("Encrypt")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_columnconfigure(1, weight=1)
        tab.grid_rowconfigure(2, weight=1)

        # Left Column - Inputs
        input_frame = ctk.CTkFrame(tab)
        input_frame.grid(row=0, column=0, rowspan=3, padx=10, pady=10, sticky="nsew")
        input_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(input_frame, text="PlainText Input", font=("Helvetica", 16, "bold")).grid(row=0, column=0, padx=15, pady=(15, 5), sticky="w")
        
        self.enc_text_input = ctk.CTkTextbox(input_frame, height=200)
        self.enc_text_input.grid(row=1, column=0, padx=15, pady=5, sticky="ew")

        # Key Inputs
        key_frame = ctk.CTkFrame(input_frame, fg_color="transparent")
        key_frame.grid(row=2, column=0, padx=15, pady=10, sticky="ew")
        key_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(key_frame, text="Symmetric Key (Pass 1):").grid(row=0, column=0, padx=(0, 10), pady=5, sticky="w")
        self.enc_pass1 = ctk.CTkEntry(key_frame, show="*")
        self.enc_pass1.grid(row=0, column=1, pady=5, sticky="ew")
        
        self.show_pass_var = tk.StringVar(value="off")
        show_pass_cb = ctk.CTkCheckBox(key_frame, text="Show Key", variable=self.show_pass_var, onvalue="on", offvalue="off", command=self.toggle_encrypt_pass_visibility)
        show_pass_cb.grid(row=0, column=2, padx=(10, 0), pady=5, sticky="w")

        # Dual-key field for GrokCipher
        self.enc_pass2_label = ctk.CTkLabel(key_frame, text="Classical Key (Pass 2 - GrokCipher Only):")
        self.enc_pass2_label.grid(row=1, column=0, padx=(0, 10), pady=5, sticky="w")
        self.enc_pass2 = ctk.CTkEntry(key_frame, show="*")
        self.enc_pass2.grid(row=1, column=1, columnspan=2, pady=5, sticky="ew")

        # Hide dual key by default
        self.toggle_grok_fields("AES-256-GCM")

        # Option Selector
        opt_frame = ctk.CTkFrame(input_frame, fg_color="transparent")
        opt_frame.grid(row=3, column=0, padx=15, pady=10, sticky="ew")
        
        ctk.CTkLabel(opt_frame, text="Cipher Algorithm:").grid(row=0, column=0, padx=(0, 10), sticky="w")
        self.enc_algorithm = ctk.CTkOptionMenu(opt_frame, values=["AES-256-GCM", "Fernet", "GrokCipher"], command=self.toggle_grok_fields)
        self.enc_algorithm.grid(row=0, column=1, sticky="w")

        self.btn_encrypt = ctk.CTkButton(input_frame, text="LOCK & ENCRYPT", font=("Helvetica", 14, "bold"), fg_color="#1f6aa5", command=self.perform_encryption)
        self.btn_encrypt.grid(row=4, column=0, padx=15, pady=15, sticky="ew")

        # Right Column - Output
        output_frame = ctk.CTkFrame(tab)
        output_frame.grid(row=0, column=1, rowspan=3, padx=10, pady=10, sticky="nsew")
        output_frame.grid_columnconfigure(0, weight=1)
        output_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(output_frame, text="Ciphertext Output", font=("Helvetica", 16, "bold")).grid(row=0, column=0, padx=15, pady=(15, 5), sticky="w")

        self.enc_text_output = ctk.CTkTextbox(output_frame, fg_color="#1d1d1d")
        self.enc_text_output.grid(row=1, column=0, padx=15, pady=5, sticky="nsew")

        action_frame = ctk.CTkFrame(output_frame, fg_color="transparent")
        action_frame.grid(row=2, column=0, padx=15, pady=15, sticky="ew")

        ctk.CTkButton(action_frame, text="Copy to Clipboard", command=self.copy_encrypted_to_clipboard).grid(row=0, column=0, padx=(0, 10), sticky="w")
        ctk.CTkButton(action_frame, text="Save as Text File", fg_color="gray30", command=self.save_encrypted_file).grid(row=0, column=1, sticky="w")

    def toggle_encrypt_pass_visibility(self):
        show = "" if self.show_pass_var.get() == "on" else "*"
        self.enc_pass1.configure(show=show)
        self.enc_pass2.configure(show=show)

    def toggle_grok_fields(self, choice):
        if choice == "GrokCipher":
            self.enc_pass2_label.grid()
            self.enc_pass2.grid()
        else:
            self.enc_pass2_label.grid_remove()
            self.enc_pass2.grid_remove()

    def perform_encryption(self):
        text = self.enc_text_input.get("1.0", tk.END).strip()
        pass1 = self.enc_pass1.get().strip()
        pass2 = self.enc_pass2.get().strip()
        algo = self.enc_algorithm.get()

        if not text:
            messagebox.showwarning("Validation Error", "Please provide the plaintext input to encrypt.")
            return
        
        # Load custom keys from settings if passwords are empty
        if not pass1:
            if algo == "AES-256-GCM":
                pass1 = utils.get_setting("custom_aes_key")
            elif algo == "Fernet":
                pass1 = utils.get_setting("custom_fernet_key")
                
            if not pass1:
                messagebox.showwarning("Validation Error", "Please enter a key/password or set default keys in Settings.")
                return

        try:
            self.enc_text_output.delete("1.0", tk.END)
            if algo == "AES-256-GCM":
                ciphertext = crypto_utils.encrypt_aes_gcm(text, pass1)
            elif algo == "Fernet":
                ciphertext = crypto_utils.encrypt_fernet(text, pass1)
            elif algo == "GrokCipher":
                if not pass2:
                    messagebox.showwarning("Validation Error", "GrokCipher requires a secondary classical key.")
                    return
                ciphertext = crypto_utils.encrypt_grok_cipher(text, pass1, pass2)
            else:
                raise ValueError("Unknown encryption algorithm.")

            self.enc_text_output.insert("1.0", ciphertext)
            self.set_status(f"Text encrypted using {algo} successfully.")
            
            # Save to History
            utils.add_history_entry("Encryption", text, ciphertext, algo, "Success")
            self.refresh_history_tab()

        except Exception as e:
            self.logger.error(f"Encryption task failed: {e}")
            messagebox.showerror("Encryption Failed", f"An error occurred during encryption: {e}")
            utils.add_history_entry("Encryption", text, "", algo, "Failed", str(e))

    def copy_encrypted_to_clipboard(self):
        content = self.enc_text_output.get("1.0", tk.END).strip()
        if content:
            self.clipboard_clear()
            self.clipboard_append(content)
            self.set_status("Ciphertext copied to clipboard.")

    def save_encrypted_file(self):
        content = self.enc_text_output.get("1.0", tk.END).strip()
        if not content:
            return
        path = filedialog.asksaveasfilename(defaultextension=".txt", filetypes=[("Text Files", "*.txt")])
        if path:
            try:
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(content)
                self.set_status(f"Encrypted payload saved to {os.path.basename(path)}")
            except Exception as e:
                messagebox.showerror("Error", f"Failed to save file: {e}")

    # ==================================================================
    # 2. DECRYPT TAB
    # ==================================================================
    def create_decrypt_tab(self):
        tab = self.tabview.tab("Decrypt")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_columnconfigure(1, weight=1)
        tab.grid_rowconfigure(2, weight=1)

        # Left Column - Inputs
        input_frame = ctk.CTkFrame(tab)
        input_frame.grid(row=0, column=0, rowspan=3, padx=10, pady=10, sticky="nsew")
        input_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(input_frame, text="Ciphertext Input", font=("Helvetica", 16, "bold")).grid(row=0, column=0, padx=15, pady=(15, 5), sticky="w")
        
        self.dec_text_input = ctk.CTkTextbox(input_frame, height=180)
        self.dec_text_input.grid(row=1, column=0, padx=15, pady=5, sticky="ew")

        # Custom Mapping Field
        map_frame = ctk.CTkFrame(input_frame, fg_color="transparent")
        map_frame.grid(row=2, column=0, padx=15, pady=5, sticky="ew")
        map_frame.grid_columnconfigure(1, weight=1)
        
        ctk.CTkLabel(map_frame, text="Substitution Map (e.g. A->X, B->Y):").grid(row=0, column=0, sticky="w")
        self.dec_sub_map = ctk.CTkEntry(map_frame, placeholder_text="A->X, B->Y")
        self.dec_sub_map.grid(row=1, column=0, columnspan=2, pady=5, sticky="ew")

        # Key Inputs
        key_frame = ctk.CTkFrame(input_frame, fg_color="transparent")
        key_frame.grid(row=3, column=0, padx=15, pady=5, sticky="ew")
        key_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(key_frame, text="Passphrase 1 (Modern):").grid(row=0, column=0, padx=(0, 10), pady=2, sticky="w")
        self.dec_pass1 = ctk.CTkEntry(key_frame, show="*")
        self.dec_pass1.grid(row=0, column=1, pady=2, sticky="ew")

        ctk.CTkLabel(key_frame, text="Passphrase 2 (GrokCipher):").grid(row=1, column=0, padx=(0, 10), pady=2, sticky="w")
        self.dec_pass2 = ctk.CTkEntry(key_frame, show="*")
        self.dec_pass2.grid(row=1, column=1, pady=2, sticky="ew")

        # Decode Selection Option
        sel_frame = ctk.CTkFrame(input_frame, fg_color="transparent")
        sel_frame.grid(row=4, column=0, padx=15, pady=5, sticky="ew")
        
        ctk.CTkLabel(sel_frame, text="Decryption Method:").grid(row=0, column=0, padx=(0, 10), sticky="w")
        self.dec_method = ctk.CTkOptionMenu(sel_frame, values=["Auto-Detect (Universal)", "AES-256-GCM", "Fernet", "GrokCipher", "Substitution Map"])
        self.dec_method.grid(row=0, column=1, sticky="w")

        # Action Buttons
        btn_frame = ctk.CTkFrame(input_frame, fg_color="transparent")
        btn_frame.grid(row=5, column=0, padx=15, pady=10, sticky="ew")
        btn_frame.grid_columnconfigure(0, weight=1)
        btn_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkButton(btn_frame, text="DECRYPT", font=("Helvetica", 14, "bold"), fg_color="#1f6aa5", command=self.perform_decryption).grid(row=0, column=0, padx=(0, 5), sticky="ew")
        ctk.CTkButton(btn_frame, text="AUTO-DETECT", font=("Helvetica", 14, "bold"), fg_color="darkgreen", command=self.perform_auto_detection).grid(row=0, column=1, padx=(5, 0), sticky="ew")

        # Right Column - Output
        output_frame = ctk.CTkFrame(tab)
        output_frame.grid(row=0, column=1, rowspan=3, padx=10, pady=10, sticky="nsew")
        output_frame.grid_columnconfigure(0, weight=1)
        output_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(output_frame, text="Decrypted Output / Detections", font=("Helvetica", 16, "bold")).grid(row=0, column=0, padx=15, pady=(15, 5), sticky="w")

        self.dec_text_output = ctk.CTkTextbox(output_frame, fg_color="#1d1d1d")
        self.dec_text_output.grid(row=1, column=0, padx=15, pady=5, sticky="nsew")

        action_frame = ctk.CTkFrame(output_frame, fg_color="transparent")
        action_frame.grid(row=2, column=0, padx=15, pady=15, sticky="ew")

        ctk.CTkButton(action_frame, text="Copy to Clipboard", command=self.copy_decrypted_to_clipboard).grid(row=0, column=0, padx=(0, 10), sticky="w")

    def perform_decryption(self):
        text = self.dec_text_input.get("1.0", tk.END).strip()
        pass1 = self.dec_pass1.get().strip()
        pass2 = self.dec_pass2.get().strip()
        sub_map = self.dec_sub_map.get().strip()
        method = self.dec_method.get()

        if not text:
            messagebox.showwarning("Validation Error", "Please provide input ciphertext.")
            return

        # Load default keys if passwords are empty
        if not pass1 and method in ["AES-256-GCM", "Fernet", "GrokCipher"]:
            if method == "AES-256-GCM":
                pass1 = utils.get_setting("custom_aes_key")
            elif method == "Fernet":
                pass1 = utils.get_setting("custom_fernet_key")
            if not pass1:
                messagebox.showwarning("Validation Error", "Please enter key/password or set default keys in Settings.")
                return

        try:
            self.dec_text_output.delete("1.0", tk.END)
            result = ""
            
            if method == "Auto-Detect (Universal)":
                self.perform_auto_detection()
                return
            elif method == "AES-256-GCM":
                result = crypto_utils.decrypt_aes_gcm(text, pass1)
            elif method == "Fernet":
                result = crypto_utils.decrypt_fernet(text, pass1)
            elif method == "GrokCipher":
                if not pass2:
                    messagebox.showwarning("Validation Error", "GrokCipher requires the secondary classical key (Pass 2).")
                    return
                result = crypto_utils.decrypt_grok_cipher(text, pass1, pass2)
            elif method == "Substitution Map":
                if not sub_map:
                    messagebox.showwarning("Validation Error", "Please provide a substitution map.")
                    return
                result = crypto_utils.custom_substitution(text, sub_map, decrypt=True)

            self.dec_text_output.insert("1.0", result)
            self.set_status(f"Decryption completed using {method}.")
            
            utils.add_history_entry("Decryption", text, result, method, "Success")
            self.refresh_history_tab()

        except Exception as e:
            self.logger.error(f"Decryption task failed: {e}")
            messagebox.showerror("Decryption Failed", f"Decryption failed. Please check your keys or cipher type.\n\nError: {e}")
            utils.add_history_entry("Decryption", text, "", method, "Failed", str(e))

    def perform_auto_detection(self):
        text = self.dec_text_input.get("1.0", tk.END).strip()
        if not text:
            messagebox.showwarning("Validation Error", "Please provide ciphertext for auto-detection.")
            return

        try:
            self.dec_text_output.delete("1.0", tk.END)
            candidates = crypto_utils.auto_detect_and_decrypt(text)
            
            output_str = "--- HEURISTIC CLASSICAL AUTO-DECRYPTION REPORT ---\n\n"
            for idx, cand in enumerate(candidates, start=1):
                output_str += f"Candidate #{idx}:\n"
                output_str += f"  • Cipher Type: {cand['cipher']}\n"
                output_str += f"  • Key Used: {cand['key']}\n"
                output_str += f"  • Readability Score: {cand['score']:.1f}/100.0\n"
                output_str += f"  • Decrypted Content preview:\n"
                output_str += f"    {cand['text']}\n"
                output_str += f"{'-'*60}\n\n"

            self.dec_text_output.insert("1.0", output_str)
            self.set_status("Universal classical auto-detection complete.")
            
            # History log
            best_match = candidates[0]['cipher'] if candidates else "Unknown"
            utils.add_history_entry("Auto-Detect Decryption", text, candidates[0]['text'] if candidates else "", f"Auto-Detect ({best_match})", "Success")
            self.refresh_history_tab()

        except Exception as e:
            self.logger.error(f"Heuristics auto-detection failed: {e}")
            messagebox.showerror("Auto-Detect Failed", f"Heuristics evaluation crashed: {e}")

    def copy_decrypted_to_clipboard(self):
        content = self.dec_text_output.get("1.0", tk.END).strip()
        if content:
            self.clipboard_clear()
            self.clipboard_append(content)
            self.set_status("Output copied to clipboard.")

    # ==================================================================
    # 3. VOICE MODE TAB
    # ==================================================================
    def create_voice_tab(self):
        tab = self.tabview.tab("Voice Mode")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_columnconfigure(1, weight=1)
        tab.grid_rowconfigure(0, weight=1)

        # Left Column - Visual Controls
        voice_frame = ctk.CTkFrame(tab)
        voice_frame.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")
        voice_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(voice_frame, text="Hands-Free Voice Controls", font=("Helvetica", 18, "bold")).grid(row=0, column=0, padx=15, pady=(20, 10))

        # Giant microphone visual button
        self.btn_mic = ctk.CTkButton(
            voice_frame, 
            text="🎙", 
            font=("Helvetica", 48), 
            width=140, 
            height=140, 
            corner_radius=70, 
            fg_color="#1f6aa5", 
            hover_color="#144870",
            command=self.trigger_voice_listening
        )
        self.btn_mic.grid(row=1, column=0, pady=20)

        self.voice_status_lbl = ctk.CTkLabel(voice_frame, text="Offline voice listener: IDLE", font=("Helvetica", 14, "italic"), text_color="gray70")
        self.voice_status_lbl.grid(row=2, column=0, pady=5)

        # Combo selector for voice operation
        opt_frame = ctk.CTkFrame(voice_frame, fg_color="transparent")
        opt_frame.grid(row=3, column=0, padx=15, pady=15, sticky="ew")
        opt_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(opt_frame, text="Speech Action:").grid(row=0, column=0, padx=(0, 10))
        self.voice_action = ctk.CTkOptionMenu(opt_frame, values=["Transcribe Only", "Transcribe & Encrypt (AES)", "Transcribe & Decrypt (Auto)"])
        self.voice_action.grid(row=0, column=1, sticky="w")

        self.voice_pass = ctk.CTkEntry(opt_frame, placeholder_text="Password (for Encrypt)", show="*")
        self.voice_pass.grid(row=1, column=0, columnspan=2, pady=(10, 0), sticky="ew")

        # Right Column - Output Console
        console_frame = ctk.CTkFrame(tab)
        console_frame.grid(row=0, column=1, padx=10, pady=10, sticky="nsew")
        console_frame.grid_columnconfigure(0, weight=1)
        console_frame.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(console_frame, text="Voice Output Console", font=("Helvetica", 16, "bold")).grid(row=0, column=0, padx=15, pady=(15, 5), sticky="w")

        self.voice_console = ctk.CTkTextbox(console_frame, fg_color="#1d1d1d")
        self.voice_console.grid(row=1, column=0, padx=15, pady=5, sticky="nsew")

        btn_speak = ctk.CTkButton(console_frame, text="🗣 SPEAK OUT LOUD", font=("Helvetica", 12, "bold"), fg_color="#1f6aa5", command=self.speak_console_content)
        btn_speak.grid(row=2, column=0, padx=15, pady=15, sticky="ew")

    def speak_console_content(self):
        text = self.voice_console.get("1.0", tk.END).strip()
        if text:
            # Cut prefixes/meta if exist in display
            if "Transcribed Speech:" in text:
                parts = text.split("Result:\n")
                if len(parts) == 2:
                    text = parts[1]
            voice_handler.speak_text(text)
        else:
            messagebox.showwarning("Validation Error", "The Voice Console is empty. Nothing to speak.")

    def trigger_voice_listening(self):
        """Starts voice recognition on a background thread to prevent UI locking."""
        # Visual cue
        self.btn_mic.configure(fg_color="darkred", state="disabled")
        self.voice_status_lbl.configure(text="Initializing microphone...")
        
        t = threading.Thread(target=self._run_voice_recording, daemon=True)
        t.start()

    def _run_voice_recording(self):
        action = self.voice_action.get()
        password = self.voice_pass.get().strip()

        # Pro gate for advanced voice actions
        if action in ("Transcribe & Encrypt (AES)", "Transcribe & Decrypt (Auto)"):
            if not license_module.check_feature_access("advanced_voice"):
                self.after(0, lambda: self._show_voice_pro_prompt())
                self.after(0, lambda: self.btn_mic.configure(fg_color="#1f6aa5", state="normal"))
                self.after(0, lambda: self.voice_status_lbl.configure(text="Pro feature locked."))
                return
        
        # Internal progress callbacks
        def update_gui_status(status_msg):
            self.voice_status_lbl.configure(text=status_msg)

        try:
            transcription = voice_handler.listen_and_transcribe(update_gui_status)
            
            if not transcription:
                raise ValueError("No speech could be extracted.")

            result_text = transcription
            
            # Post-processing ciphers based on choice
            if action == "Transcribe & Encrypt (AES)":
                if not password:
                    password = utils.get_setting("custom_aes_key", "DefaultAetherKey")
                encrypted = crypto_utils.encrypt_aes_gcm(transcription, password)
                result_text = f"Transcribed Speech: {transcription}\n\nEncryption Result:\n{encrypted}"
                speak_msg = "Speech captured and encrypted successfully."
            elif action == "Transcribe & Decrypt (Auto)":
                # Assuming the spoken audio is indeed scrambled, but let's test it
                candidates = crypto_utils.auto_detect_and_decrypt(transcription)
                best_match = candidates[0]['text'] if candidates else transcription
                result_text = f"Transcribed Speech Input: {transcription}\n\nAuto-Decryption Result:\n{best_match}"
                speak_msg = "Transcription processed through cipher decoders."
            else: # Transcribe Only
                result_text = f"Transcribed Speech:\n{transcription}"
                speak_msg = f"Captured: {transcription}"

            # Update Text Consol
            self.voice_console.delete("1.0", tk.END)
            self.voice_console.insert("1.0", result_text)
            
            # Speech feedback
            if utils.get_setting("speech_enabled", True):
                voice_handler.speak_text(speak_msg)

            self.voice_status_lbl.configure(text="Offline voice listener: IDLE")
            self.set_status("Speech captured and processed.")
            
            # History entry
            utils.add_history_entry("Voice Capture", transcription, result_text, action, "Success")
            self.refresh_history_tab()

        except Exception as err:
            self.logger.error(f"Voice Mode thread failed: {err}")
            self.voice_console.delete("1.0", tk.END)
            self.voice_console.insert("1.0", f"--- ERROR ---\n{err}")
            self.voice_status_lbl.configure(text="Capture failed.")
            
            if utils.get_setting("speech_enabled", True):
                voice_handler.speak_text("Voice mode failed. Please type.")

        finally:
            self.btn_mic.configure(fg_color="#1f6aa5", state="normal")

    # ==================================================================
    # 4. DOCUMENTS TAB
    # ==================================================================
    def create_documents_tab(self):
        tab = self.tabview.tab("Documents")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        # Upload & Document parameters Panel
        param_frame = ctk.CTkFrame(tab)
        param_frame.grid(row=0, column=0, padx=15, pady=15, sticky="ew")
        param_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(param_frame, text="PRO Batch Document Cryptography", font=("Helvetica", 16, "bold")).grid(row=0, column=0, columnspan=3, padx=15, pady=(15, 10), sticky="w")

        # Source File Section
        ctk.CTkLabel(param_frame, text="Source Document:").grid(row=1, column=0, padx=15, pady=5, sticky="w")
        self.doc_source_entry = ctk.CTkEntry(param_frame, placeholder_text="Select a .pdf, .docx, .xlsx, or .txt file")
        self.doc_source_entry.grid(row=1, column=1, padx=10, pady=5, sticky="ew")
        ctk.CTkButton(param_frame, text="Browse...", width=100, command=self.browse_source_document).grid(row=1, column=2, padx=15, pady=5)

        # Target File Section
        ctk.CTkLabel(param_frame, text="Save Output As:").grid(row=2, column=0, padx=15, pady=5, sticky="w")
        self.doc_target_entry = ctk.CTkEntry(param_frame, placeholder_text="Choose destination path")
        self.doc_target_entry.grid(row=2, column=1, padx=10, pady=5, sticky="ew")
        ctk.CTkButton(param_frame, text="Browse...", width=100, fg_color="gray30", command=self.browse_target_document).grid(row=2, column=2, padx=15, pady=5)

        # Key Inputs for Document
        ctk.CTkLabel(param_frame, text="Secure Passphrase:").grid(row=3, column=0, padx=15, pady=5, sticky="w")
        self.doc_key_entry = ctk.CTkEntry(param_frame, show="*")
        self.doc_key_entry.grid(row=3, column=1, columnspan=2, padx=15, pady=5, sticky="ew")

        # Action Parameters
        opt_frame = ctk.CTkFrame(param_frame, fg_color="transparent")
        opt_frame.grid(row=4, column=0, columnspan=3, padx=15, pady=10, sticky="ew")

        ctk.CTkLabel(opt_frame, text="Security Action:").grid(row=0, column=0, padx=(0, 10), sticky="w")
        self.doc_action = ctk.CTkSegmentedButton(opt_frame, values=["Encrypt Document", "Decrypt Document"])
        self.doc_action.set("Encrypt Document")
        self.doc_action.grid(row=0, column=1, padx=(0, 25), sticky="w")

        ctk.CTkLabel(opt_frame, text="Cipher:").grid(row=0, column=2, padx=(0, 10), sticky="w")
        self.doc_cipher = ctk.CTkOptionMenu(opt_frame, values=["AES-256-GCM", "Fernet"])
        self.doc_cipher.grid(row=0, column=3, sticky="w")

        # Execute Panel
        self.btn_doc_execute = ctk.CTkButton(tab, text="🔒 EXECUTE SECURE DOCUMENT CONVERSION", font=("Helvetica", 14, "bold"), fg_color="#1f6aa5", height=45, command=self.execute_document_task)
        self.btn_doc_execute.grid(row=1, column=0, padx=15, pady=20, sticky="ew")

    def browse_source_document(self):
        types = [
            ("All Supported Formats", "*.pdf;*.docx;*.xlsx;*.txt"),
            ("PDF Documents", "*.pdf"),
            ("Word Documents", "*.docx"),
            ("Excel Worksheets", "*.xlsx"),
            ("Plain Text Files", "*.txt")
        ]
        path = filedialog.askopenfilename(filetypes=types)
        if path:
            self.doc_source_entry.delete(0, tk.END)
            self.doc_source_entry.insert(0, path)
            
            # Smartly auto-suggest destination path
            dir_name, file_name = os.path.split(path)
            base_name, ext = os.path.splitext(file_name)
            suggested_name = f"{base_name}_encrypted{ext}" if "Decrypt" not in self.doc_action.get() else f"{base_name}_decrypted{ext}"
            self.doc_target_entry.delete(0, tk.END)
            self.doc_target_entry.insert(0, os.path.join(dir_name, suggested_name))

    def browse_target_document(self):
        source = self.doc_source_entry.get().strip()
        initial_ext = ".txt"
        if source:
            initial_ext = os.path.splitext(source)[1]
            
        types = [("Same as Source extension", f"*{initial_ext}"), ("All Files", "*.*")]
        path = filedialog.asksaveasfilename(defaultextension=initial_ext, filetypes=types)
        if path:
            self.doc_target_entry.delete(0, tk.END)
            self.doc_target_entry.insert(0, path)

    def execute_document_task(self):
        action = self.doc_action.get()
        # Determine operation: "encrypt" or "decrypt" for the feature gate
        operation = "encrypt" if "Encrypt" in action else "decrypt"

        # Pro feature gate — decrypt is always allowed for prior trial/Pro users
        if not self.require_pro_feature("documents", "Document Cryptography", operation=operation):
            return

        source = self.doc_source_entry.get().strip()
        target = self.doc_target_entry.get().strip()
        password = self.doc_key_entry.get().strip()
        action = self.doc_action.get()
        cipher = self.doc_cipher.get()

        if not source or not target:
            messagebox.showwarning("Validation Error", "Please provide both Source and Destination document paths.")
            return

        if not password:
            if cipher == "AES-256-GCM":
                password = utils.get_setting("custom_aes_key")
            else:
                password = utils.get_setting("custom_fernet_key")
                
            if not password:
                messagebox.showwarning("Validation Error", "Please specify a password/key for document protection.")
                return

        # Start job in background thread
        self.btn_doc_execute.configure(state="disabled", text="PROCESSING DOCUMENT... PLEASE WAIT")
        self.set_status(f"Starting {action} operation...")

        def _doc_job():
            try:
                # 1. Read source
                raw_text = document_handler.read_document(source)
                
                # 2. Process Encryption/Decryption
                if "Encrypt" in action:
                    if cipher == "AES-256-GCM":
                        processed_text = crypto_utils.encrypt_aes_gcm(raw_text, password)
                    else:
                        processed_text = crypto_utils.encrypt_fernet(raw_text, password)
                else: # Decrypt
                    if cipher == "AES-256-GCM":
                        processed_text = crypto_utils.decrypt_aes_gcm(raw_text, password)
                    else:
                        processed_text = crypto_utils.decrypt_fernet(raw_text, password)

                # 3. Save Output document
                document_handler.write_document(target, processed_text)
                
                # Update UI
                self.set_status(f"Document {action} complete! Saved to {os.path.basename(target)}")
                messagebox.showinfo("Success", f"Document processed and saved successfully!\n\nDestination: {target}")
                
                utils.add_history_entry(action, f"File: {os.path.basename(source)}", f"File: {os.path.basename(target)}", cipher, "Success")
                self.refresh_history_tab()

            except Exception as e:
                self.logger.error(f"Document conversion failed: {e}")
                self.set_status("Document operation failed.")
                messagebox.showerror("Operation Failed", f"Failed to execute document cryptography:\n\nError: {e}")
                utils.add_history_entry(action, f"File: {os.path.basename(source)}", "", cipher, "Failed", str(e))

            finally:
                self.btn_doc_execute.configure(state="normal", text="🔒 EXECUTE SECURE DOCUMENT CONVERSION")

        threading.Thread(target=_doc_job, daemon=True).start()

    # ==================================================================
    # 5. HISTORY TAB
    # ==================================================================
    def create_history_tab(self):
        tab = self.tabview.tab("History")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        # Filters Panel
        filter_frame = ctk.CTkFrame(tab)
        filter_frame.grid(row=0, column=0, padx=15, pady=10, sticky="ew")
        filter_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(filter_frame, text="Search Logs:").grid(row=0, column=0, padx=15, pady=10, sticky="w")
        self.history_search = ctk.CTkEntry(filter_frame, placeholder_text="Search by cipher, status, operations...")
        self.history_search.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        self.history_search.bind("<KeyRelease>", lambda event: self.refresh_history_tab())

        ctk.CTkButton(filter_frame, text="Clear Logs", fg_color="darkred", width=100, command=self.clear_history).grid(row=0, column=2, padx=15, pady=10)

        # Searchable listbox/text grid
        self.history_text = ctk.CTkTextbox(tab, fg_color="#121212", font=("Courier", 12))
        self.history_text.grid(row=1, column=0, padx=15, pady=10, sticky="nsew")

        self.refresh_history_tab()

    def refresh_history_tab(self):
        query = self.history_search.get().strip().lower()
        history = utils.load_history()

        self.history_text.configure(state="normal")
        self.history_text.delete("1.0", tk.END)

        if not history:
            self.history_text.insert("1.0", "--- No operations recorded yet. ---")
            self.history_text.configure(state="disabled")
            return

        report_str = ""
        for entry in history:
            # Check query filter
            match = (
                not query or 
                query in entry["operation"].lower() or 
                query in entry["cipher"].lower() or 
                query in entry["status"].lower() or
                query in entry["details"].lower()
            )
            
            if match:
                report_str += f"[{entry['timestamp']}] {entry['operation'].upper()} ({entry['cipher']}) - STATUS: {entry['status']}\n"
                report_str += f"  • Input Preview:  {entry['input']}\n"
                report_str += f"  • Output Preview: {entry['output']}\n"
                if entry['details']:
                    report_str += f"  • Error Details:  {entry['details']}\n"
                report_str += f"{'='*80}\n\n"

        if not report_str:
            report_str = "--- No search results found. ---"
            
        self.history_text.insert("1.0", report_str)
        self.history_text.configure(state="disabled")

    def clear_history(self):
        if messagebox.askyesno("Confirm Clear", "Are you sure you want to delete all operation history logs? This is permanent."):
            utils.save_history([])
            self.refresh_history_tab()
            self.set_status("Operation logs cleared.")

    # ==================================================================
    # 6. SETTINGS TAB
    # ==================================================================
    def create_settings_tab(self):
        tab = self.tabview.tab("Settings")
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_columnconfigure(1, weight=1)
        tab.grid_rowconfigure(1, weight=1)

        # Left Column - General / Custom Keys
        config_frame = ctk.CTkFrame(tab)
        config_frame.grid(row=0, column=0, rowspan=2, padx=10, pady=10, sticky="nsew")
        config_frame.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(config_frame, text="Preferences & Custom Keys", font=("Helvetica", 16, "bold")).grid(row=0, column=0, columnspan=2, padx=15, pady=(15, 10), sticky="w")

        # Appearance Selector
        ctk.CTkLabel(config_frame, text="GUI Theme:").grid(row=1, column=0, padx=15, pady=5, sticky="w")
        self.theme_menu = ctk.CTkOptionMenu(config_frame, values=["dark", "light", "system"], command=self.change_appearance_theme)
        self.theme_menu.grid(row=1, column=1, padx=15, pady=5, sticky="w")
        self.theme_menu.set(utils.get_setting("theme", "dark"))

        # Speech Speakback Toggle
        ctk.CTkLabel(config_frame, text="TTS Voice Speakback:").grid(row=2, column=0, padx=15, pady=5, sticky="w")
        self.speech_toggle_var = tk.StringVar(value="on" if utils.get_setting("speech_enabled", True) else "off")
        self.speech_toggle = ctk.CTkSwitch(config_frame, text="Enabled", variable=self.speech_toggle_var, onvalue="on", offvalue="off", command=self.toggle_speech_setting)
        self.speech_toggle.grid(row=2, column=1, padx=15, pady=5, sticky="w")

        # Default Keys
        ctk.CTkLabel(config_frame, text="Default AES-256 Key:").grid(row=3, column=0, padx=15, pady=10, sticky="w")
        self.set_aes_key = ctk.CTkEntry(config_frame, placeholder_text="Optional custom AES default")
        self.set_aes_key.grid(row=3, column=1, padx=15, pady=10, sticky="ew")
        self.set_aes_key.insert(0, utils.get_setting("custom_aes_key", ""))

        ctk.CTkLabel(config_frame, text="Default Fernet Key:").grid(row=4, column=0, padx=15, pady=10, sticky="w")
        self.set_fernet_key = ctk.CTkEntry(config_frame, placeholder_text="Optional custom Fernet default")
        self.set_fernet_key.grid(row=4, column=1, padx=15, pady=10, sticky="ew")
        self.set_fernet_key.insert(0, utils.get_setting("custom_fernet_key", ""))

        # Save Settings button
        ctk.CTkButton(config_frame, text="SAVE SETTINGS", fg_color="#1f6aa5", command=self.save_custom_settings).grid(row=5, column=0, columnspan=2, padx=15, pady=20, sticky="ew")

        # Right Column - Updates, Diagnostics & License
        tool_frame = ctk.CTkFrame(tab)
        tool_frame.grid(row=0, column=1, rowspan=2, padx=10, pady=10, sticky="nsew")
        tool_frame.grid_columnconfigure(0, weight=1)

        # --- License Activation Panel ---
        license_frame = ctk.CTkFrame(tool_frame, fg_color="transparent")
        license_frame.grid(row=0, column=0, padx=15, pady=10, sticky="ew")
        license_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(license_frame, text="License & Pro Upgrades", font=("Helvetica", 16, "bold")).grid(row=0, column=0, padx=15, pady=(15, 10), sticky="w")

        self.license_status_lbl = ctk.CTkLabel(
            license_frame,
            text=license_module.get_license_display(),
            font=("Helvetica", 12, "bold"),
            text_color="#4CAF50" if license_module.is_pro() else ("#42A5F5" if license_module.is_trial_active() else "#FFA726"),
        )
        self.license_status_lbl.grid(row=1, column=0, padx=15, pady=(0, 5), sticky="w")

        ctk.CTkLabel(
            license_frame,
            text="Pro unlocks: document crypto (PDF, DOCX, XLSX),\nadvanced voice controls, and batch processing.",
            text_color="gray70",
            justify="left",
        ).grid(row=2, column=0, padx=15, pady=(0, 5), sticky="w")

        self.license_key_entry = ctk.CTkEntry(
            license_frame,
            placeholder_text="Enter Pro license key (e.g. AETHER-PRO-...)",
        )
        self.license_key_entry.grid(row=3, column=0, padx=15, pady=(5, 5), sticky="ew")

        # Generate a demo Pro key for convenience
        self.license_key_entry.insert(0, self._generate_demo_pro_key())

        lic_btn_frame = ctk.CTkFrame(license_frame, fg_color="transparent")
        lic_btn_frame.grid(row=4, column=0, padx=15, pady=(5, 10), sticky="ew")
        lic_btn_frame.grid_columnconfigure(0, weight=1)
        lic_btn_frame.grid_columnconfigure(1, weight=1)

        self.btn_activate_license = ctk.CTkButton(
            lic_btn_frame, text="🔑 ACTIVATE PRO", fg_color="#FF8C00",
            hover_color="#E67E00", command=self.activate_license_key
        )
        self.btn_activate_license.grid(row=0, column=0, padx=(0, 5), sticky="ew")

        self.btn_deactivate_license = ctk.CTkButton(
            lic_btn_frame, text="⏹ Deactivate", fg_color="gray40",
            hover_color="gray30", command=self.deactivate_license_key
        )
        self.btn_deactivate_license.grid(row=0, column=1, padx=(5, 0), sticky="ew")

        # Separator
        ctk.CTkFrame(tool_frame, height=2, fg_color="gray30").grid(row=1, column=0, padx=15, pady=5, sticky="ew")

        # Diagnostics & Updates (moved from row positions to row 2+)
        ctk.CTkLabel(tool_frame, text="Diagnostics & Updates", font=("Helvetica", 16, "bold")).grid(row=2, column=0, padx=15, pady=(15, 10), sticky="w")

        # Auto-Fix Panel
        autofix_frame = ctk.CTkFrame(tool_frame, fg_color="transparent")
        autofix_frame.grid(row=3, column=0, padx=15, pady=10, sticky="ew")
        autofix_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(autofix_frame, text="Self-Healing System Checks:", font=("Helvetica", 12, "bold")).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(autofix_frame, text="Verifies writing capability, config files,\nresolves corrupt settings, and probes voice hardware.", text_color="gray70", justify="left").grid(row=1, column=0, pady=(0, 10), sticky="w")
        
        self.btn_autofix = ctk.CTkButton(autofix_frame, text="🔧 RUN AUTO-FIX ROUTINES", fg_color="darkgreen", command=self.execute_autofix_routines)
        self.btn_autofix.grid(row=2, column=0, sticky="ew")

        # Update panel
        update_frame = ctk.CTkFrame(tool_frame, fg_color="transparent")
        update_frame.grid(row=4, column=0, padx=15, pady=15, sticky="ew")
        update_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(update_frame, text="System Software Updates:", font=("Helvetica", 12, "bold")).grid(row=0, column=0, sticky="w")
        self.update_status_lbl = ctk.CTkLabel(update_frame, text="Installed Version: v1.0 | Offline", text_color="gray70")
        self.update_status_lbl.grid(row=1, column=0, pady=(0, 10), sticky="w")

        self.btn_update = ctk.CTkButton(update_frame, text="🔄 CHECK FOR UPDATES", fg_color="gray30", command=self.trigger_software_update_check)
        self.btn_update.grid(row=2, column=0, sticky="ew")

    def change_appearance_theme(self, choice):
        ctk.set_appearance_mode(choice)
        utils.set_setting("theme", choice)
        self.set_status(f"GUI appearance set to {choice}.")

    def toggle_speech_setting(self):
        val = True if self.speech_toggle_var.get() == "on" else False
        utils.set_setting("speech_enabled", val)
        self.set_status(f"Offline voice speakback set to {val}.")

    def save_custom_settings(self):
        aes_key = self.set_aes_key.get().strip()
        fer_key = self.set_fernet_key.get().strip()
        
        utils.set_setting("custom_aes_key", aes_key)
        utils.set_setting("custom_fernet_key", fer_key)
        
        messagebox.showinfo("Settings Saved", "Your key preferences have been saved securely.")
        self.set_status("Custom settings successfully saved.")

    # ==================================================================
    # License Activation Methods
    # ==================================================================
    def _generate_demo_pro_key(self) -> str:
        """Generate a valid demo Pro license key for convenience."""
        import hashlib, string
        # Generate a valid AETHER-PRO-XXXX-XXXX-XXXX-XXXX key
        import random
        hex_chars = string.hexdigits.upper()
        segments = []
        for _ in range(4):
            seg = "".join(random.choices(hex_chars, k=4))
            segments.append(seg)
        base_key = "AETHER-PRO-" + "-".join(segments)
        check_hash = hashlib.md5(base_key[:-1].encode('utf-8')).hexdigest()[0].upper()
        return base_key[:-1] + check_hash

    def refresh_license_display(self):
        """Update the license status label and UI state."""
        lic_status = license_module.get_license_status()
        status_text = lic_status["message"]

        # Determine color based on status
        if lic_status["status"] == "pro":
            color = "#4CAF50"  # green
        elif lic_status["status"] == "trial":
            color = "#42A5F5"  # blue
        elif lic_status["status"] == "trial_expired":
            color = "#FFA726"  # orange
        else:
            color = "#FFA726"  # orange for free

        self.license_status_lbl.configure(
            text=status_text,
            text_color=color,
        )
        # Re-generate demo key if the entry is empty
        current_entry = self.license_key_entry.get().strip()
        if not current_entry:
            self.license_key_entry.delete(0, tk.END)
            self.license_key_entry.insert(0, self._generate_demo_pro_key())

    def activate_license_key(self):
        """Attempt to activate a Pro license key."""
        key = self.license_key_entry.get().strip()
        if not key:
            messagebox.showwarning("License Activation", "Please enter a license key first.")
            return

        result = license_module.activate_license(key)
        if result["success"]:
            messagebox.showinfo(
                "License Activated",
                f"{result['message']}\n\n"
                + ("All Pro features are now available including document cryptography, "
                   "advanced voice controls, and batch processing."
                   if result["tier"] == "pro"
                   else "You can upgrade anytime with a Pro license key.")
            )
            self.set_status(f"License activated: {result['tier'].upper()} tier")
        else:
            messagebox.showerror("License Activation Failed", result["message"])
            self.set_status("License activation failed.")

        self.refresh_license_display()

    def deactivate_license_key(self):
        """Deactivate the current license and revert to Free Tier."""
        if messagebox.askyesno(
            "Deactivate License",
            "Are you sure you want to deactivate your license?\n\n"
            "Pro features will be locked until you reactivate."
        ):
            license_module.deactivate_license()
            self.refresh_license_display()
            self.set_status("License deactivated. Free Tier active.")

    # ==================================================================
    # Pro Feature Gating
    # ==================================================================
    def require_pro_feature(self, feature_name: str, feature_display_name: str = None, operation: str = "encrypt") -> bool:
        """
        Check if the user has Pro access; show upgrade prompt if not.
        For decrypt operations on documents, the Data Trust Guarantee ensures
        prior trial/Pro users can always decrypt.

        Parameters:
            feature_name: Feature key to check.
            feature_display_name: Human-readable name for the prompt.
            operation: "encrypt" or "decrypt" — decrypt is always allowed
                       if user has ever had trial or Pro.

        Returns True if access is granted, False if gated.
        """
        if license_module.check_feature_access(feature_name, operation=operation):
            return True

        fname = feature_display_name or feature_name.replace("_", " ").title()

        response = messagebox.askyesno(
            "Pro Feature Locked",
            f"🔒 '{fname}' is a Pro feature.\n\n"
            "Upgrade to AetherCrypt Pro ($39.99 one-time) to unlock:\n"
            "  • Document encryption/decryption (PDF, DOCX, XLSX)\n"
            "  • Advanced voice controls\n"
            "  • Batch processing\n"
            "  • Priority support\n\n"
            "💡 Don't have a license yet? Activate the pre-filled demo key\n"
            "   in Settings → License to start your 30-day free trial.\n\n"
            "Would you like to go to the Settings tab now?",
        )
        if response:
            self.tabview.set("Settings")
        return False

    def _show_voice_pro_prompt(self):
        """Show locked prompt for advanced voice features (called from GUI thread)."""
        response = messagebox.askyesno(
            "Pro Feature Locked",
            "🔒 'Transcribe & Encrypt' and 'Transcribe & Decrypt' are Pro features.\n\n"
            "Upgrade to AetherCrypt Pro ($39.99 one-time) to unlock:\n"
            "  • Advanced voice controls (speech-to-encryption)\n"
            "  • Document cryptography (PDF, DOCX, XLSX)\n"
            "  • Batch processing\n\n"
            "💡 Don't have a license yet? Activate the pre-filled demo key\n"
            "   in Settings → License to start your 30-day free trial.\n\n"
            "Would you like to go to the Settings tab now?",
        )
        if response:
            self.tabview.set("Settings")

    def execute_autofix_routines(self):
        self.btn_autofix.configure(state="disabled", text="RUNNING SELF-HEALING CHECKS...")
        
        # Run diagnostics
        success, diagnostics = utils.run_autofix()
        
        # Build report
        report = "AETHERCRYPT AUTO-FIX SYSTEM REPORT\n"
        report += f"Overall Status: {'[PASS] - Ready' if success else '[ALERT] - Action required'}\n"
        report += "="*40 + "\n\n"
        report += "\n".join(diagnostics)
        
        # Display Scrollable Custom Dialog or standard textbox popup
        self.show_scrollable_popup("System Diagnostics Summary", report)
        
        self.btn_autofix.configure(state="normal", text="🔧 RUN AUTO-FIX ROUTINES")
        self.set_status("Auto-Fix self-healing checks complete.")

    def show_scrollable_popup(self, title, content):
        popup = ctk.CTkToplevel(self)
        popup.title(title)
        popup.geometry("550x400")
        popup.transient(self) # Keep on top of main window
        popup.focus()
        
        popup.grid_columnconfigure(0, weight=1)
        popup.grid_rowconfigure(1, weight=1)
        
        ctk.CTkLabel(popup, text=title, font=("Helvetica", 14, "bold")).grid(row=0, column=0, padx=15, pady=10, sticky="w")
        
        textbox = ctk.CTkTextbox(popup, fg_color="#121212", font=("Courier", 11))
        textbox.grid(row=1, column=0, padx=15, pady=10, sticky="nsew")
        textbox.insert("1.0", content)
        textbox.configure(state="disabled")
        
        ctk.CTkButton(popup, text="Close", command=popup.destroy).grid(row=2, column=0, pady=15)

    # ==================================================================
    # Software Updater Tasks
    # ==================================================================
    def trigger_software_update_check(self):
        self.btn_update.configure(state="disabled", text="CONTACTING UPDATE SERVER...")
        
        def _check_job():
            has_update, version, changelog, url = updater.check_for_updates()
            
            if has_update:
                # Trigger callback in main thread to show dialog
                self.after(0, lambda: self.prompt_user_for_update(version, changelog))
            else:
                self.after(0, lambda: messagebox.showinfo("Up to Date", f"AetherCrypt v{updater.CURRENT_VERSION} is already the latest version."))
                self.after(0, lambda: self.btn_update.configure(state="normal", text="🔄 CHECK FOR UPDATES"))
                
        threading.Thread(target=_check_job, daemon=True).start()

    def prompt_user_for_update(self, version, changelog):
        msg = f"A new version of AetherCrypt (v{version}) is available!\n\nChangelog:\n{changelog}\n\nDo you wish to download and install this update offline?"
        if messagebox.askyesno("Software Update Available", msg):
            # Create a simple top-level window showing download progress
            progress_win = ctk.CTkToplevel(self)
            progress_win.title("Downloading Update")
            progress_win.geometry("450x180")
            progress_win.transient(self)
            progress_win.focus()
            progress_win.grid_columnconfigure(0, weight=1)
            
            lbl_status = ctk.CTkLabel(progress_win, text="Starting secure download...", font=("Helvetica", 12))
            lbl_status.grid(row=0, column=0, padx=20, pady=(20, 10), sticky="w")
            
            pbar = ctk.CTkProgressBar(progress_win)
            pbar.grid(row=1, column=0, padx=20, pady=10, sticky="ew")
            pbar.set(0.0)

            # Define progression hooks
            def on_progress(percent, status):
                lbl_status.configure(text=f"{status} ({percent}%)")
                pbar.set(percent / 100.0)

            def on_complete(success, message):
                progress_win.destroy()
                self.btn_update.configure(state="normal", text="🔄 CHECK FOR UPDATES")
                if success:
                    messagebox.showinfo("Update Complete", message)
                    self.set_status("Update simulation downloaded.")
                else:
                    messagebox.showerror("Update Failed", message)

            updater.run_simulated_download(version, on_progress, on_complete)
        else:
            self.btn_update.configure(state="normal", text="🔄 CHECK FOR UPDATES")


if __name__ == "__main__":
    app = AetherCryptApp()
    app.mainloop()
