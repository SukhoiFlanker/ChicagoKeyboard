import ctypes
try:
    ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Neo.ChicagoKeyboard.1")
except Exception:
    pass
