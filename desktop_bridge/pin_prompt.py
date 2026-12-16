"""Native token PIN prompt. Returns PIN only to the local calling process."""
def request_token_pin():
    import tkinter as tk
    from tkinter import simpledialog
    root = tk.Tk()
    root.withdraw()
    try:
        pin = simpledialog.askstring('DUPATIX USB DSC', 'Enter token PIN locally:', show='*', parent=root)
        if pin is None or not pin or len(pin) > 128:
            return None
        return pin
    finally:
        root.destroy()
