# File: automation_logic.py
import pygetwindow as gw
import win32gui
import win32con
import time
import pyautogui
from tkinter import messagebox

def find_and_activate_app(partial_title):
    try:
        windows = gw.getWindowsWithTitle(partial_title)
        if not windows:
            messagebox.showwarning("Không Tìm Thấy", f"Không tìm thấy cửa sổ '{partial_title}'.")
            return None
        window = windows[0]
        if window.isMinimized: window.restore()
        window.activate()
        time.sleep(0.1)
        if not window.isActive: window.activate()
        win32gui.SetWindowPos(window._hWnd, win32con.HWND_TOPMOST, 0,0,0,0, win32con.SWP_NOMOVE|win32con.SWP_NOSIZE)
        time.sleep(0.5)
        win32gui.SetWindowPos(window._hWnd, win32con.HWND_NOTOPMOST, 0,0,0,0, win32con.SWP_NOMOVE|win32con.SWP_NOSIZE)
        return window
    except Exception as e:
        messagebox.showerror("Lỗi Kích Hoạt", f"Có lỗi khi kích hoạt cửa sổ:\n{e}")
        return None

def take_app_screenshot(app_title, full_save_path):
    window = find_and_activate_app(app_title)
    if not window: 
        raise Exception(f"Không tìm thấy cửa sổ '{app_title}' để chụp ảnh.")
    
    time.sleep(0.5)
    region = (window.left, window.top, window.width, window.height)
    pyautogui.screenshot(full_save_path, region=region)
    print(f"✅ Đã lưu ảnh màn hình tại: {full_save_path}")