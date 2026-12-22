# -*- coding: utf-8 -*-
"""
NamDPI alifbo - Cross-Platform Klaviatura va Sichqoncha Kontekst Drayveri
Windows (64-bit safe Win32 WH_KEYBOARD_LL + WH_MOUSE_LL, FIFO atomic SendInput),
macOS/Linux (pynput)

Tuzatilgan muammolar:
  - GetAsyncKeyState orqali Ctrl+C, Ctrl+V, Ctrl+A, Ctrl+X, Alt+Tab aniq ushlanadi
  - Sichqoncha bosilishi (click/copy/paste) va faol oyna almashishi buferni tozalaydi
  - Paste (Ctrl+V / Shift+Insert) dan keyin probel/enter bosilganda matn buzilmaydi
  - Space, Enter va tinish belgilarida poyga (race condition) yo'q: atomik FIFO SendInput
  - URL, domen (shahar.uz), email, fayl nomi va kodlar buzilmaydi
  - 64-bit ctypes argtypes/restype to'liq e'lon qilingan (HKL/HHOOK/LRESULT)

Namangan davlat pedagogika instituti
Raqamli ta'lim texnologiyalari markazi (NamDPI RTTM)
"""

import os
import platform
import queue
import sys
import threading
import time

from transliterator import convert_word, compute_diff_replacement, should_skip_token

OS_SYSTEM = platform.system()  # 'Windows', 'Darwin', 'Linux'

# Darhol o'girish mumkin bo'lgan tinish belgilari (domen/URL ichida qatnashmaydiganlar)
IMMEDIATE_PUNCT = set(",!?;")

if OS_SYSTEM == "Windows":
    import ctypes
    from ctypes import wintypes

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)

    LRESULT = ctypes.c_ssize_t
    ULONG_PTR = ctypes.c_size_t

    WH_KEYBOARD_LL = 13
    WH_MOUSE_LL = 14

    WM_KEYDOWN = 0x0100
    WM_KEYUP = 0x0101
    WM_SYSKEYDOWN = 0x0104
    WM_SYSKEYUP = 0x0105
    WM_QUIT = 0x0012

    WM_LBUTTONDOWN = 0x0201
    WM_RBUTTONDOWN = 0x0204
    WM_MBUTTONDOWN = 0x0207
    WM_XBUTTONDOWN = 0x020B

    VK_BACK = 0x08
    VK_TAB = 0x09
    VK_RETURN = 0x0D
    VK_SHIFT = 0x10
    VK_CONTROL = 0x11
    VK_MENU = 0x12
    VK_PAUSE = 0x13
    VK_CAPITAL = 0x14
    VK_ESCAPE = 0x1B
    VK_SPACE = 0x20
    VK_PRIOR = 0x21   # Page Up
    VK_NEXT = 0x22    # Page Down
    VK_END = 0x23
    VK_HOME = 0x24
    VK_LEFT = 0x25
    VK_UP = 0x26
    VK_RIGHT = 0x27
    VK_DOWN = 0x28
    VK_SNAPSHOT = 0x2C
    VK_INSERT = 0x2D
    VK_DELETE = 0x2E
    VK_LWIN = 0x5B
    VK_RWIN = 0x5C
    VK_APPS = 0x5D
    VK_F1 = 0x70
    VK_F8 = 0x77
    VK_F24 = 0x87
    VK_NUMLOCK = 0x90
    VK_SCROLL = 0x91
    VK_LSHIFT = 0xA0
    VK_RSHIFT = 0xA1
    VK_LCONTROL = 0xA2
    VK_RCONTROL = 0xA3
    VK_LMENU = 0xA4
    VK_RMENU = 0xA5

    PURE_MODIFIER_VKS = {
        VK_SHIFT, VK_LSHIFT, VK_RSHIFT,
        VK_CONTROL, VK_LCONTROL, VK_RCONTROL,
        VK_MENU, VK_LMENU, VK_RMENU,
        VK_LWIN, VK_RWIN,
        VK_CAPITAL, VK_NUMLOCK, VK_SCROLL, VK_PAUSE,
    }

    NAVIGATION_VKS = {
        VK_LEFT, VK_RIGHT, VK_UP, VK_DOWN,
        VK_HOME, VK_END, VK_PRIOR, VK_NEXT,
        VK_ESCAPE, VK_TAB, VK_DELETE, VK_INSERT,
        VK_APPS, VK_SNAPSHOT,
    }

    INPUT_KEYBOARD = 1
    KEYEVENTF_KEYUP = 0x0002
    KEYEVENTF_UNICODE = 0x0004
    EXTRA_MAGIC = 0x555A42
    CF_UNICODETEXT = 13

    class MOUSEINPUT(ctypes.Structure):
        _fields_ = [
            ("dx", wintypes.LONG),
            ("dy", wintypes.LONG),
            ("mouseData", wintypes.DWORD),
            ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ULONG_PTR),
        ]

    class KEYBDINPUT(ctypes.Structure):
        _fields_ = [
            ("wVk", wintypes.WORD),
            ("wScan", wintypes.WORD),
            ("dwFlags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ULONG_PTR),
        ]

    class HARDWAREINPUT(ctypes.Structure):
        _fields_ = [
            ("uMsg", wintypes.DWORD),
            ("wParamL", wintypes.WORD),
            ("wParamH", wintypes.WORD),
        ]

    class INPUT(ctypes.Structure):
        class _INPUT(ctypes.Union):
            _fields_ = [
                ("mi", MOUSEINPUT),
                ("ki", KEYBDINPUT),
                ("hi", HARDWAREINPUT),
            ]
        _anonymous_ = ("_input",)
        _fields_ = [
            ("type", wintypes.DWORD),
            ("_input", _INPUT),
        ]

    class KBDLLHOOKSTRUCT(ctypes.Structure):
        _fields_ = [
            ("vkCode", wintypes.DWORD),
            ("scanCode", wintypes.DWORD),
            ("flags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ULONG_PTR),
        ]

    class MSLLHOOKSTRUCT(ctypes.Structure):
        _fields_ = [
            ("pt", wintypes.POINT),
            ("mouseData", wintypes.DWORD),
            ("flags", wintypes.DWORD),
            ("time", wintypes.DWORD),
            ("dwExtraInfo", ULONG_PTR),
        ]

    KBDHOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
    MOUSEHOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)

    # 64-bit safe Win32 signatures
    user32.SetWindowsHookExW.argtypes = (ctypes.c_int, ctypes.c_void_p, wintypes.HINSTANCE, wintypes.DWORD)
    user32.SetWindowsHookExW.restype = ctypes.c_void_p

    user32.CallNextHookEx.argtypes = (ctypes.c_void_p, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
    user32.CallNextHookEx.restype = LRESULT

    user32.UnhookWindowsHookEx.argtypes = (ctypes.c_void_p,)
    user32.UnhookWindowsHookEx.restype = wintypes.BOOL

    user32.GetMessageW.argtypes = (ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT)
    user32.GetMessageW.restype = wintypes.BOOL

    user32.TranslateMessage.argtypes = (ctypes.POINTER(wintypes.MSG),)
    user32.TranslateMessage.restype = wintypes.BOOL

    user32.DispatchMessageW.argtypes = (ctypes.POINTER(wintypes.MSG),)
    user32.DispatchMessageW.restype = LRESULT

    user32.PostThreadMessageW.argtypes = (wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
    user32.PostThreadMessageW.restype = wintypes.BOOL

    user32.SendInput.argtypes = (wintypes.UINT, ctypes.POINTER(INPUT), ctypes.c_int)
    user32.SendInput.restype = wintypes.UINT

    user32.GetAsyncKeyState.argtypes = (ctypes.c_int,)
    user32.GetAsyncKeyState.restype = wintypes.SHORT

    user32.GetKeyState.argtypes = (ctypes.c_int,)
    user32.GetKeyState.restype = wintypes.SHORT

    user32.GetForegroundWindow.argtypes = ()
    user32.GetForegroundWindow.restype = ctypes.c_void_p

    user32.GetWindowThreadProcessId.argtypes = (ctypes.c_void_p, ctypes.POINTER(wintypes.DWORD))
    user32.GetWindowThreadProcessId.restype = wintypes.DWORD

    user32.GetKeyboardLayout.argtypes = (wintypes.DWORD,)
    user32.GetKeyboardLayout.restype = ctypes.c_void_p

    user32.ToUnicodeEx.argtypes = (
        wintypes.UINT,
        wintypes.UINT,
        ctypes.POINTER(ctypes.c_uint8),
        wintypes.LPWSTR,
        ctypes.c_int,
        wintypes.UINT,
        ctypes.c_void_p,
    )
    user32.ToUnicodeEx.restype = ctypes.c_int

    user32.OpenClipboard.argtypes = (ctypes.c_void_p,)
    user32.OpenClipboard.restype = wintypes.BOOL
    user32.CloseClipboard.argtypes = ()
    user32.CloseClipboard.restype = wintypes.BOOL
    user32.GetClipboardData.argtypes = (wintypes.UINT,)
    user32.GetClipboardData.restype = ctypes.c_void_p

    kernel32.GlobalLock.argtypes = (ctypes.c_void_p,)
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalUnlock.argtypes = (ctypes.c_void_p,)
    kernel32.GlobalUnlock.restype = wintypes.BOOL
    kernel32.GetCurrentThreadId.argtypes = ()
    kernel32.GetCurrentThreadId.restype = wintypes.DWORD


def _clipboard_ends_with_whitespace_win() -> bool:
    """Paste qilingan matn bo'sh joy yoki yangi qator bilan tugaganini xavfsiz tekshiradi."""
    if OS_SYSTEM != "Windows":
        return False
    if not user32.OpenClipboard(None):
        return False
    try:
        handle = user32.GetClipboardData(CF_UNICODETEXT)
        if not handle:
            return False
        ptr = kernel32.GlobalLock(handle)
        if not ptr:
            return False
        try:
            text = ctypes.wstring_at(ptr)
            if not text:
                return True
            return text[-1].isspace()
        finally:
            kernel32.GlobalUnlock(handle)
    except Exception:
        return False
    finally:
        user32.CloseClipboard()


class KeyboardEngine:
    def __init__(self, on_hotkey_cycle=None):
        self.mode = "yangi"       # 'yangi', 'kril', 'lotin', 'off'
        self.buffer = []          # Joriy whitespace-ajratilgan token harflari
        self.on_hotkey_cycle = on_hotkey_cycle

        self.replace_queue = queue.Queue()
        self._pending_ops = 0
        self._pending_lock = threading.Lock()
        self._after_paste = False
        self._last_hwnd = None
        self._caps_on = False
        self._caps_key_held = False

        self._is_running = False
        self._worker_thread = None
        self.is_locked = False
        self.lock_reason = ""

        if OS_SYSTEM == "Windows":
            self.hook_handle = None
            self.mouse_hook_handle = None
            self._hook_proc = None
            self._mouse_proc = None
            self._pump_thread = None
            self._hook_thread_id = 0
            try:
                self._caps_on = bool(user32.GetKeyState(VK_CAPITAL) & 1)
            except Exception:
                self._caps_on = False
        else:
            self._posix_listener = None
            self._posix_controller = None
            self._is_replacing_posix = False

    def reset_context(self, after_paste=False):
        """Kursor joyi o'zgarganda, sichqoncha bosilganda yoki shortcut ishlatilganda buferni tozalash."""
        self.buffer.clear()
        self._after_paste = after_paste

    def set_mode(self, mode: str):
        self.mode = mode
        self.reset_context()

    def get_mode(self) -> str:
        return self.mode

    def lock(self, reason: str = "update_required"):
        self.is_locked = True
        self.lock_reason = reason
        self.reset_context()

    def unlock(self):
        self.is_locked = False
        self.lock_reason = ""
        self.reset_context()

    def _enqueue_op(self, backspaces, text, post_vk=None, with_shift=False):
        with self._pending_lock:
            self._pending_ops += 1
        self.replace_queue.put(("send", backspaces, text, post_vk, with_shift))

    def _enqueue_paste_check(self):
        self.reset_context(after_paste=True)
        self.replace_queue.put(("check_paste", 0, "", None, False))

    def _has_pending_ops(self) -> bool:
        with self._pending_lock:
            return self._pending_ops > 0

    def _worker(self):
        """Orqa fonda barcha matn almashtirishlarni qat'iy FIFO tartibda bajaradi."""
        while self._is_running:
            try:
                item = self.replace_queue.get(timeout=0.2)
            except queue.Empty:
                continue

            if item is None:
                break

            kind, backspaces, text, post_vk, with_shift = item
            if kind == "check_paste":
                # Paste tugashini 15ms kutib, clipboard oxirida probel/enter bor-yo'qligini tekshiramiz
                time.sleep(0.015)
                if _clipboard_ends_with_whitespace_win():
                    self._after_paste = False
                self.replace_queue.task_done()
                continue

            try:
                if OS_SYSTEM == "Windows":
                    self._execute_replacement_win(backspaces, text, post_vk, with_shift)
                else:
                    self._execute_replacement_posix(backspaces, text, post_vk, with_shift)
            finally:
                with self._pending_lock:
                    self._pending_ops = max(0, self._pending_ops - 1)
                self.replace_queue.task_done()

    # =========================================================================
    # WINDOWS NATIVE IMPLEMENTATION
    # =========================================================================
    def _is_ctrl_down_win(self) -> bool:
        return bool(
            (user32.GetAsyncKeyState(VK_CONTROL) & 0x8000)
            or (user32.GetAsyncKeyState(VK_LCONTROL) & 0x8000)
            or (user32.GetAsyncKeyState(VK_RCONTROL) & 0x8000)
        )

    def _is_shift_down_win(self) -> bool:
        return bool(
            (user32.GetAsyncKeyState(VK_SHIFT) & 0x8000)
            or (user32.GetAsyncKeyState(VK_LSHIFT) & 0x8000)
            or (user32.GetAsyncKeyState(VK_RSHIFT) & 0x8000)
        )

    def _is_alt_down_win(self) -> bool:
        return bool(
            (user32.GetAsyncKeyState(VK_MENU) & 0x8000)
            or (user32.GetAsyncKeyState(VK_LMENU) & 0x8000)
            or (user32.GetAsyncKeyState(VK_RMENU) & 0x8000)
        )

    def _is_win_down_win(self) -> bool:
        return bool(
            (user32.GetAsyncKeyState(VK_LWIN) & 0x8000)
            or (user32.GetAsyncKeyState(VK_RWIN) & 0x8000)
        )

    def _execute_replacement_win(self, backspaces_count, text, post_vk=None, with_shift=False):
        """
        Windows: Backspace va yangi Unicode belgilarni BITTA atomik SendInput chaqiruvida yuboradi.
        Shu sababli tez yozganda ham hech bir harf oraga suqilib qolmaydi.
        """
        atomic_inputs = []

        # 1. Backspaces
        for _ in range(backspaces_count):
            d = INPUT(type=INPUT_KEYBOARD)
            d.ki.wVk = VK_BACK
            d.ki.dwExtraInfo = EXTRA_MAGIC
            u = INPUT(type=INPUT_KEYBOARD)
            u.ki.wVk = VK_BACK
            u.ki.dwFlags = KEYEVENTF_KEYUP
            u.ki.dwExtraInfo = EXTRA_MAGIC
            atomic_inputs.append(d)
            atomic_inputs.append(u)

        # 2. UTF-16 code units (surrogate pair xavfsizligi bilan)
        if text:
            utf16_bytes = text.encode("utf-16-le")
            for idx in range(0, len(utf16_bytes), 2):
                code_unit = utf16_bytes[idx] | (utf16_bytes[idx + 1] << 8)
                d = INPUT(type=INPUT_KEYBOARD)
                d.ki.wVk = 0
                d.ki.wScan = code_unit
                d.ki.dwFlags = KEYEVENTF_UNICODE
                d.ki.dwExtraInfo = EXTRA_MAGIC

                u = INPUT(type=INPUT_KEYBOARD)
                u.ki.wVk = 0
                u.ki.wScan = code_unit
                u.ki.dwFlags = KEYEVENTF_UNICODE | KEYEVENTF_KEYUP
                u.ki.dwExtraInfo = EXTRA_MAGIC

                atomic_inputs.append(d)
                atomic_inputs.append(u)

        if atomic_inputs:
            arr = (INPUT * len(atomic_inputs))(*atomic_inputs)
            user32.SendInput(len(atomic_inputs), arr, ctypes.sizeof(INPUT))

        # 3. Post VK (masalan Enter): Web/Electron/Telegram DOM yangilanishi uchun 6ms pauza
        if post_vk:
            if atomic_inputs:
                time.sleep(0.006)
            vk_inputs = []
            phys_shift = self._is_shift_down_win()
            need_synth_shift = bool(with_shift and not phys_shift)

            if need_synth_shift:
                d_s = INPUT(type=INPUT_KEYBOARD)
                d_s.ki.wVk = VK_SHIFT
                d_s.ki.dwExtraInfo = EXTRA_MAGIC
                vk_inputs.append(d_s)

            d_k = INPUT(type=INPUT_KEYBOARD)
            d_k.ki.wVk = post_vk
            d_k.ki.dwExtraInfo = EXTRA_MAGIC
            vk_inputs.append(d_k)

            u_k = INPUT(type=INPUT_KEYBOARD)
            u_k.ki.wVk = post_vk
            u_k.ki.dwFlags = KEYEVENTF_KEYUP
            u_k.ki.dwExtraInfo = EXTRA_MAGIC
            vk_inputs.append(u_k)

            if need_synth_shift:
                u_s = INPUT(type=INPUT_KEYBOARD)
                u_s.ki.wVk = VK_SHIFT
                u_s.ki.dwFlags = KEYEVENTF_KEYUP
                u_s.ki.dwExtraInfo = EXTRA_MAGIC
                vk_inputs.append(u_s)

            arr_vk = (INPUT * len(vk_inputs))(*vk_inputs)
            user32.SendInput(len(vk_inputs), arr_vk, ctypes.sizeof(INPUT))

    def _get_char_from_vk_win(self, vk, scan_code, shift_down):
        if vk in PURE_MODIFIER_VKS or (VK_F1 <= vk <= VK_F24):
            return ""

        hwnd = user32.GetForegroundWindow()
        tid = user32.GetWindowThreadProcessId(hwnd, None) if hwnd else 0
        hkl = user32.GetKeyboardLayout(tid) if tid else None

        state = (ctypes.c_uint8 * 256)()
        if shift_down:
            state[VK_SHIFT] = 0x80
            state[VK_LSHIFT] = 0x80
        if self._caps_on:
            state[VK_CAPITAL] = 0x01

        buf = ctypes.create_unicode_buffer(16)
        # Flag 0x04 (TOUNICODE_NO_CHANGE_KEY_STATE) tizim dead-key holatini buzmaydi
        res = user32.ToUnicodeEx(vk, scan_code or 0, state, buf, 16, 4, hkl)
        if res > 0:
            out = buf[:res]
            # Boshqaruv belgilarini (\r, \b, \x03, \x16 va h.k.) rad etamiz
            clean = "".join(ch for ch in out if ord(ch) >= 32)
            return clean
        return ""

    def _try_convert_current_buffer(self, trailing_text="", post_vk=None, with_shift=False) -> bool:
        """
        Joriy buferni tekshiradi va agar o'zgarish kerak bo'lsa, navbatga qo'shib True qaytaradi
        (fizik tugma hook tomonidan bloklanib, o'rniga toza o'girilgan variant yuboriladi).
        """
        if self.mode == "off" or not self.buffer or self._after_paste:
            self.reset_context()
            return False

        raw_word = "".join(self.buffer)
        self.reset_context()

        converted = convert_word(raw_word, self.mode)
        if converted == raw_word:
            return False

        bs_count, new_suffix = compute_diff_replacement(raw_word, converted)
        self._enqueue_op(bs_count, new_suffix + trailing_text, post_vk=post_vk, with_shift=with_shift)
        return True

    def _mouse_callback_win(self, nCode, wParam, lParam):
        if nCode >= 0 and wParam in (WM_LBUTTONDOWN, WM_RBUTTONDOWN, WM_MBUTTONDOWN, WM_XBUTTONDOWN):
            # Foydalanuvchi sichqoncha bilan kursor joyini o'zgartirdi yoki Copy/Paste menyusini bosdi
            self.reset_context()
        return user32.CallNextHookEx(None, nCode, wParam, lParam)

    def _hook_callback_win(self, nCode, wParam, lParam):
        if nCode >= 0:
            info = ctypes.cast(lParam, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents

            # O'zimiz SendInput orqali yuborgan sintetik hodisalarni o'tkazib yuboramiz
            if info.dwExtraInfo == EXTRA_MAGIC:
                return user32.CallNextHookEx(None, nCode, wParam, lParam)

            if wParam in (WM_KEYUP, WM_SYSKEYUP):
                if info.vkCode == VK_CAPITAL:
                    self._caps_key_held = False
                return user32.CallNextHookEx(None, nCode, wParam, lParam)

            if self.is_locked:
                return user32.CallNextHookEx(None, nCode, wParam, lParam)

            if wParam in (WM_KEYDOWN, WM_SYSKEYDOWN):
                vk = info.vkCode
                scan = info.scanCode

                # Faol oyna o'zgargan bo'lsa (Alt+Tab, yangi oyna, popup), buferni darhol tozalaymiz
                fg_hwnd = user32.GetForegroundWindow()
                if fg_hwnd != self._last_hwnd:
                    self._last_hwnd = fg_hwnd
                    self.reset_context()

                if vk == VK_CAPITAL:
                    if not self._caps_key_held:
                        self._caps_key_held = True
                        self._caps_on = not self._caps_on
                    return user32.CallNextHookEx(None, nCode, wParam, lParam)

                if vk in PURE_MODIFIER_VKS:
                    return user32.CallNextHookEx(None, nCode, wParam, lParam)

                ctrl_down = self._is_ctrl_down_win()
                shift_down = self._is_shift_down_win()
                alt_down = self._is_alt_down_win()
                win_down = self._is_win_down_win()

                # Hotkey: F8 yoki Ctrl+Shift+U
                if (ctrl_down and shift_down and not alt_down and vk == 0x55) or (
                    vk == VK_F8 and not ctrl_down and not alt_down and not win_down
                ):
                    self.reset_context()
                    if self.on_hotkey_cycle:
                        threading.Thread(target=self.on_hotkey_cycle, daemon=True).start()
                    return 1

                # Paste: Ctrl+V yoki Shift+Insert
                if (ctrl_down and not alt_down and vk == 0x56) or (
                    shift_down and not ctrl_down and not alt_down and vk == VK_INSERT
                ):
                    self._enqueue_paste_check()
                    return user32.CallNextHookEx(None, nCode, wParam, lParam)

                # Har qanday Ctrl / Alt / Win kombinatsiyasi (Ctrl+C, Ctrl+A, Ctrl+X, Ctrl+Z, Alt+Tab...)
                if ctrl_down or alt_down or win_down:
                    self.reset_context()
                    return user32.CallNextHookEx(None, nCode, wParam, lParam)

                # Navigatsiya va F1..F24 tugmalari
                if vk in NAVIGATION_VKS or (VK_F1 <= vk <= VK_F24):
                    self.reset_context()
                    return user32.CallNextHookEx(None, nCode, wParam, lParam)

                # Backspace
                if vk == VK_BACK:
                    if self.buffer:
                        self.buffer.pop()
                    if self._has_pending_ops():
                        self._enqueue_op(0, "", post_vk=VK_BACK, with_shift=False)
                        return 1
                    return user32.CallNextHookEx(None, nCode, wParam, lParam)

                # Probel (Space)
                if vk == VK_SPACE:
                    if self._try_convert_current_buffer(trailing_text=" "):
                        return 1  # Fizik Space bloklandi; o'rniga atomik o'girilgan so'z + ' ' ketadi
                    if self._has_pending_ops():
                        self._enqueue_op(0, " ")
                        return 1
                    return user32.CallNextHookEx(None, nCode, wParam, lParam)

                # Enter (VK_RETURN)
                if vk == VK_RETURN:
                    if self._try_convert_current_buffer(post_vk=VK_RETURN, with_shift=shift_down):
                        return 1  # Fizik Enter bloklandi; o'girilgach haqiqiy Enter yuboriladi
                    if self._has_pending_ops():
                        self._enqueue_op(0, "", post_vk=VK_RETURN, with_shift=shift_down)
                        return 1
                    return user32.CallNextHookEx(None, nCode, wParam, lParam)

                # Oddiy bosma belgi
                char = self._get_char_from_vk_win(vk, scan, shift_down)
                if char:
                    # Vergul, undov, so'roq, nuqtali vergul — URL bo'lmasa darhol o'giramiz
                    if char in IMMEDIATE_PUNCT:
                        if not self._after_paste and self.buffer:
                            candidate = "".join(self.buffer)
                            if not should_skip_token(candidate):
                                if self._try_convert_current_buffer(trailing_text=char):
                                    return 1
                                # O'zgarish talab qilinmagan oddiy so'zdan keyingi vergul/undov buferni yangilaydi
                                self.reset_context()
                                if self._has_pending_ops():
                                    self._enqueue_op(0, char)
                                    return 1
                                return user32.CallNextHookEx(None, nCode, wParam, lParam)
                        elif not self.buffer:
                            if self._has_pending_ops():
                                self._enqueue_op(0, char)
                                return 1
                            return user32.CallNextHookEx(None, nCode, wParam, lParam)

                    # Belgini to'liq token buferiga qo'shamiz (nuqta, ikki nuqta, slash va h.k.
                    # shu token ichida yig'iladi, shunda shahar.uz yoki https://... buzilmaydi!)
                    self.buffer.extend(list(char))

                    # Agar hozirgina oldingi so'z almashtirilayotgan bo'lsa (in-flight),
                    # harflar aralashib ketmasligi uchun FIFO navbat orqali yuboramiz
                    if self._has_pending_ops():
                        self._enqueue_op(0, char)
                        return 1
                else:
                    self.reset_context()

        return user32.CallNextHookEx(None, nCode, wParam, lParam)

    def _message_loop_win(self):
        self._hook_thread_id = kernel32.GetCurrentThreadId()
        self._hook_proc = KBDHOOKPROC(self._hook_callback_win)
        self._mouse_proc = MOUSEHOOKPROC(self._mouse_callback_win)

        self.hook_handle = user32.SetWindowsHookExW(
            WH_KEYBOARD_LL, ctypes.cast(self._hook_proc, ctypes.c_void_p), None, 0
        )
        self.mouse_hook_handle = user32.SetWindowsHookExW(
            WH_MOUSE_LL, ctypes.cast(self._mouse_proc, ctypes.c_void_p), None, 0
        )

        if not self.hook_handle:
            print("SetWindowsHookExW(WH_KEYBOARD_LL) xatosi:", ctypes.get_last_error())
            return

        msg = wintypes.MSG()
        while self._is_running:
            ret = user32.GetMessageW(ctypes.byref(msg), None, 0, 0)
            if ret <= 0:
                break
            user32.TranslateMessage(ctypes.byref(msg))
            user32.DispatchMessageW(ctypes.byref(msg))

        if self.hook_handle:
            user32.UnhookWindowsHookEx(self.hook_handle)
            self.hook_handle = None
        if self.mouse_hook_handle:
            user32.UnhookWindowsHookEx(self.mouse_hook_handle)
            self.mouse_hook_handle = None

    # =========================================================================
    # macOS & LINUX (POSIX) IMPLEMENTATION
    # =========================================================================
    def _execute_replacement_posix(self, backspaces_count, text, post_vk=None, with_shift=False):
        if not self._posix_controller:
            return

        self._is_replacing_posix = True
        try:
            from pynput.keyboard import Key

            for _ in range(backspaces_count):
                self._posix_controller.press(Key.backspace)
                self._posix_controller.release(Key.backspace)
                time.sleep(0.003)

            if text:
                time.sleep(0.006)
                self._posix_controller.type(text)

            if post_vk:
                time.sleep(0.006)
                if with_shift:
                    with self._posix_controller.pressed(Key.shift):
                        self._posix_controller.press(Key.enter)
                        self._posix_controller.release(Key.enter)
                else:
                    self._posix_controller.press(Key.enter)
                    self._posix_controller.release(Key.enter)
        finally:
            self._is_replacing_posix = False

    def _on_press_posix(self, key, *args):
        if self._is_replacing_posix or self.is_locked:
            return

        from pynput.keyboard import Key

        if key == Key.f8:
            self.reset_context()
            if self.on_hotkey_cycle:
                threading.Thread(target=self.on_hotkey_cycle, daemon=True).start()
            return

        if key in (Key.ctrl, Key.ctrl_l, Key.ctrl_r, Key.cmd, Key.cmd_l, Key.cmd_r, Key.alt, Key.alt_l, Key.alt_r):
            self.reset_context()
            return

        if key == Key.space:
            if self.mode != "off" and self.buffer and not self._after_paste:
                raw_word = "".join(self.buffer)
                converted = convert_word(raw_word, self.mode)
                if converted != raw_word:
                    bs_count, new_suffix = compute_diff_replacement(raw_word, converted)
                    self._enqueue_op(bs_count + 1, new_suffix + " ")
            self.reset_context()
            return

        if key == Key.enter:
            if self.mode != "off" and self.buffer and not self._after_paste:
                raw_word = "".join(self.buffer)
                converted = convert_word(raw_word, self.mode)
                if converted != raw_word:
                    bs_count, new_suffix = compute_diff_replacement(raw_word, converted)
                    self._enqueue_op(bs_count + 1, new_suffix + "\n")
            self.reset_context()
            return

        if key == Key.backspace:
            if self.buffer:
                self.buffer.pop()
            return

        if key in (
            Key.tab, Key.esc, Key.left, Key.right, Key.up, Key.down,
            Key.delete, Key.home, Key.end, Key.page_up, Key.page_down,
        ):
            self.reset_context()
            return

        try:
            if hasattr(key, "char") and key.char and ord(key.char[0]) >= 32:
                ch = key.char
                if ch in IMMEDIATE_PUNCT and self.mode != "off" and self.buffer and not self._after_paste:
                    raw_word = "".join(self.buffer)
                    if not should_skip_token(raw_word):
                        converted = convert_word(raw_word, self.mode)
                        if converted != raw_word:
                            bs_count, new_suffix = compute_diff_replacement(raw_word, converted)
                            self._enqueue_op(bs_count + 1, new_suffix + ch)
                            self.reset_context()
                            return
                self.buffer.extend(list(ch))
        except Exception:
            pass

    # =========================================================================
    # START / STOP
    # =========================================================================
    def start(self):
        if self._is_running:
            return
        self._is_running = True
        self._worker_thread = threading.Thread(target=self._worker, daemon=True)
        self._worker_thread.start()

        if OS_SYSTEM == "Windows":
            self._pump_thread = threading.Thread(target=self._message_loop_win, daemon=True)
            self._pump_thread.start()
        else:
            try:
                from pynput import keyboard
                self._posix_controller = keyboard.Controller()
                self._posix_listener = keyboard.Listener(on_press=self._on_press_posix)
                self._posix_listener.start()
            except Exception as e:
                print("POSIX keyboard listener start error:", e)

    def stop(self):
        self._is_running = False
        self.replace_queue.put(None)

        if OS_SYSTEM == "Windows":
            if self._hook_thread_id:
                user32.PostThreadMessageW(self._hook_thread_id, WM_QUIT, 0, 0)
            if self.hook_handle:
                user32.UnhookWindowsHookEx(self.hook_handle)
                self.hook_handle = None
            if self.mouse_hook_handle:
                user32.UnhookWindowsHookEx(self.mouse_hook_handle)
                self.mouse_hook_handle = None
        else:
            if self._posix_listener:
                try:
                    self._posix_listener.stop()
                except Exception:
                    pass
                self._posix_listener = None
