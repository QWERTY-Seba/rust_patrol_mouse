import ctypes
import threading
import queue
import time
from ctypes import wintypes
import sys
import ctypes

python_dll = ctypes.WinDLL(sys.dllhandle)
print(f"Python DLL handle: {python_dll._handle}")



WH_MOUSE_LL = 14
WM_MOUSEMOVE = 0x0200
HC_ACTION = 0

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

# Tipos equivalentes
ULONG_PTR = wintypes.WPARAM
LRESULT = wintypes.LPARAM
HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
LPMSG = ctypes.POINTER(wintypes.MSG)

class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]

class MSLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [
        ("pt", POINT),
        ("mouseData", wintypes.DWORD),
        ("flags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]

class MouseHook:
    def __init__(self):
        self.mouse_queue = queue.Queue()
        self._last_pos = None
        self.hook = None
        self.callback = None
        self.thread = None

    def start(self):
        @HOOKPROC
        def low_level_mouse_proc(nCode, wParam, lParam):
            if nCode == HC_ACTION and wParam == WM_MOUSEMOVE:
                info = ctypes.cast(lParam, ctypes.POINTER(MSLLHOOKSTRUCT)).contents
                x, y = info.pt.x, info.pt.y

                if self._last_pos is not None:
                    dx = x - self._last_pos[0]
                    dy = y - self._last_pos[1]
                    self.mouse_queue.put((dx, dy))
                self._last_pos = (x, y)
            return user32.CallNextHookEx(self.hook, nCode, wParam, lParam)

        self.callback = low_level_mouse_proc
        h_instance = kernel32.GetModuleHandleW(None)
        
        print(f"[DEBUG] h_instance: {h_instance}")

        self.hook = user32.SetWindowsHookExW(WH_MOUSE_LL, self.callback, python_dll._handle, 0)

        if not self.hook:
            print("[ERROR] Hook no se instaló correctamente")
            return
        else:
            print("[✓] Hook instalado correctamente")

        def message_loop():
            print("[✓] Iniciando loop de mensajes")
            msg = wintypes.MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) != 0:
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))

        self.thread = threading.Thread(target=message_loop, daemon=True)
        self.thread.start()

    def get_move(self):
        dx = dy = 0
        while not self.mouse_queue.empty():
            _dx, _dy = self.mouse_queue.get()
            dx += _dx
            dy += _dy
        return dx, dy

    def stop(self):
        if self.hook:
            user32.UnhookWindowsHookEx(self.hook)
            self.hook = None
