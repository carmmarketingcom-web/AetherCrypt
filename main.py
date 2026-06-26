import sys
import traceback
import tkinter as tk
from tkinter import messagebox
import logging

# Set up raw logger just in case imports crash
logging.basicConfig(
    filename="aethercrypt.log",
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("AetherCrypt.main")

def global_exception_handler(exc_type, exc_value, exc_traceback):
    """
    Global exception hook to catch any unhandled exceptions,
    log them to 'aethercrypt.log', and show a user-friendly error popup.
    """
    # Don't handle KeyboardInterrupt to let user exit in console
    if issubclass(exc_type, KeyboardInterrupt):
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
        return

    # Structure traceback message
    tb_lines = traceback.format_exception(exc_type, exc_value, exc_traceback)
    tb_text = "".join(tb_lines)
    
    logger.critical(f"Unhandled exception crashed AetherCrypt:\n{tb_text}")
    
    # Show user-friendly GUI warning dialog
    try:
        # Create a hidden Tk instance if none exists to display messagebox
        root = tk.Tk()
        root.withdraw()
        
        error_msg = (
            "A fatal unhandled crash has occurred in AetherCrypt.\n\n"
            f"Error details: {exc_value}\n\n"
            "This error has been logged to 'aethercrypt.log'. "
            "Please run the 'Auto-Fix' routine inside Settings to repair files or environment."
        )
        messagebox.showerror("Fatal Application Crash", error_msg)
        root.destroy()
    except Exception as gui_err:
        print(f"Could not spawn crash dialog: {gui_err}", file=sys.stderr)
        print(tb_text, file=sys.stderr)

    # Call original system exception hook
    sys.__excepthook__(exc_type, exc_value, exc_traceback)


# Set the global exception hook
sys.excepthook = global_exception_handler


def main():
    logger.info("Starting AetherCrypt application context...")
    try:
        # Delayed import of gui to allow exception handler to catch import-time errors
        from gui import AetherCryptApp
        
        app = AetherCryptApp()
        logger.info("Launching CustomTkinter main event loop.")
        app.mainloop()
    except Exception as e:
        logger.critical(f"Critical error during application startup: {e}")
        # Re-raise to trigger excepthook
        raise e


if __name__ == "__main__":
    main()
