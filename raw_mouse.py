import ctypes
import threading
import queue
import sys
from ctypes import wintypes

user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

WM_INPUT = 0x00FF
RIDEV_INPUTSINK = 0x00000100
RID_INPUT = 0x10000003
RIM_TYPEMOUSE = 0
wintypes.HRAWINPUT = wintypes.HANDLE

class RAWINPUTHEADER(ctypes.Structure):
    _fields_ = [
        ("dwType", wintypes.DWORD),
        ("dwSize", wintypes.DWORD),
        ("hDevice", wintypes.HANDLE),
        ("wParam", wintypes.WPARAM),
    ]

class RAWMOUSE(ctypes.Structure):
    _fields_ = [
        ("usFlags", wintypes.USHORT),
        ("ulButtons", wintypes.ULONG),
        ("usButtonFlags", wintypes.USHORT),
        ("usButtonData", wintypes.USHORT),
        ("ulRawButtons", wintypes.ULONG),
        ("lLastX", ctypes.c_long),
        ("lLastY", ctypes.c_long),
        ("ulExtraInformation", wintypes.ULONG),
    ]

class RAWINPUTDATA(ctypes.Union):
    _fields_ = [
        ("mouse", RAWMOUSE),
    ]

class RAWINPUT(ctypes.Structure):
    _fields_ = [
        ("header", RAWINPUTHEADER),
        ("data", RAWINPUTDATA),
    ]

# Tipos faltantes
wintypes.HICON = wintypes.HANDLE
wintypes.HCURSOR = wintypes.HANDLE
wintypes.HBRUSH = wintypes.HANDLE

# Detectar arquitectura y ajustar tipos
if sys.maxsize > 2**32:
    LPARAM = ctypes.c_longlong
else:
    LPARAM = ctypes.c_long

# Declarar correctamente la firma para evitar OverflowError
user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, LPARAM]
user32.DefWindowProcW.restype = ctypes.c_long

# Callback window type
WNDPROCTYPE = ctypes.WINFUNCTYPE(ctypes.c_long, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, LPARAM)

class WNDCLASS(ctypes.Structure):
    _fields_ = [
        ("style", wintypes.UINT),
        ("lpfnWndProc", WNDPROCTYPE),
        ("cbClsExtra", ctypes.c_int),
        ("cbWndExtra", ctypes.c_int),
        ("hInstance", wintypes.HINSTANCE),
        ("hIcon", wintypes.HICON),
        ("hCursor", wintypes.HCURSOR),
        ("hbrBackground", wintypes.HBRUSH),
        ("lpszMenuName", wintypes.LPCWSTR),
        ("lpszClassName", wintypes.LPCWSTR),
    ]

def register_raw_input(hwnd):
    class RAWINPUTDEVICE(ctypes.Structure):
        _fields_ = [
            ("usUsagePage", wintypes.USHORT),
            ("usUsage", wintypes.USHORT),
            ("dwFlags", wintypes.DWORD),
            ("hwndTarget", wintypes.HWND),
        ]

    rid = RAWINPUTDEVICE()
    rid.usUsagePage = 0x01
    rid.usUsage = 0x02  # Mouse
    rid.dwFlags = RIDEV_INPUTSINK
    rid.hwndTarget = hwnd

    if not user32.RegisterRawInputDevices(ctypes.byref(rid), 1, ctypes.sizeof(rid)):
        raise ctypes.WinError()

class RawInputMouse:
    def __init__(self):
        self._queue = queue.Queue()
        self._hwnd = None
        self._running = False
        self._thread = threading.Thread(target=self._message_loop, daemon=True)
        self._wnd_proc_c = WNDPROCTYPE(self._wnd_proc)  # Guardar referencia del callback

    def start(self):
        self._running = True
        self._thread.start()

    def stop(self):
        self._running = False
        if self._hwnd:
            user32.PostMessageW(self._hwnd, 0x0010, 0, 0)  # WM_CLOSE

    def get_move(self):
        dx, dy = 0, 0
        try:
            while True:
                mdx, mdy = self._queue.get_nowait()
                dx += mdx
                dy += mdy
        except queue.Empty:
            pass
        return dx, dy

    def _message_loop(self):
        wc = WNDCLASS()
        hInstance = kernel32.GetModuleHandleW(None)
        wc.lpfnWndProc = self._wnd_proc_c
        wc.lpszClassName = "RawInputHiddenWindow"
        wc.hInstance = hInstance
        wc.style = 0
        wc.cbClsExtra = 0
        wc.cbWndExtra = 0
        wc.hIcon = 0
        wc.hCursor = 0
        wc.hbrBackground = 0
        wc.lpszMenuName = None

        atom = user32.RegisterClassW(ctypes.byref(wc))
        if not atom and ctypes.GetLastError() != 1410:  # 1410 = Class already exists
            raise ctypes.WinError()

        self._hwnd = user32.CreateWindowExW(
            0,
            wc.lpszClassName,
            "RawInputHiddenWindow",
            0, 0, 0, 0, 0,
            0, 0, hInstance, None
        )
        if not self._hwnd:
            raise ctypes.WinError()

        register_raw_input(self._hwnd)

        msg = wintypes.MSG()
        while self._running:
            ret = user32.GetMessageW(ctypes.byref(msg), 0, 0, 0)
            if ret == 0:
                break
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))

    def _wnd_proc(self, hwnd, msg, wparam, lparam):
        if msg == WM_INPUT:
            print("WM INPUT")
            self._process_raw_input(lparam)
            return 0
        elif msg == 0x0010:  # WM_CLOSE
            user32.DestroyWindow(hwnd)
            user32.PostQuitMessage(0)
            return 0
        else:
            return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    def _process_raw_input(self, lparam):
        dwSize = wintypes.UINT()
        res = user32.GetRawInputData(
            ctypes.wintypes.HRAWINPUT(lparam),
            RID_INPUT,
            None,
            ctypes.byref(dwSize),
            ctypes.sizeof(RAWINPUTHEADER)
        )
        if res == 0:
            return
        buffer = ctypes.create_string_buffer(dwSize.value)
        res2 = user32.GetRawInputData(
    ctypes.wintypes.HRAWINPUT(lparam),
    RID_INPUT,
    buffer,
    ctypes.byref(dwSize),
    ctypes.sizeof(RAWINPUTHEADER)
)

        if res2 != dwSize.value:
            return

        raw = ctypes.cast(buffer, ctypes.POINTER(RAWINPUT)).contents
        if raw.header.dwType == RIM_TYPEMOUSE:
            mouse_data = raw.data.mouse
            dx = mouse_data.lLastX
            dy = mouse_data.lLastY
            print(f">> Movimiento detectado: {dx}, {dy}")
            self._queue.put((dx, dy))
