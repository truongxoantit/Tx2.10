# File: Tx_14_Integrated.py
# Phiên bản 17.0 - Tối ưu Performance & UI
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, font
import pandas as pd
import threading
import os
import sys
from datetime import datetime
import pyperclip
import requests
from PIL import Image, ImageTk, ImageDraw, ImageFont
import io
import json
import zipfile
import re
import fitz  # Thư viện PyMuPDF
import webbrowser
import configparser
import base64
import subprocess
import time
import csv

# --- CÁC THƯ VIỆN CẦN CÀI ĐẶT ---
try:
    import gspread
    from google.oauth2.service_account import Credentials
except ImportError:
    import tkinter.messagebox
    tkinter.messagebox.showerror(
        "Thiếu thư viện",
        "Vui lòng cài đặt tất cả các thư viện cần thiết:\n"
        "pip install gspread google-auth-oauthlib pandas Pillow requests pyperclip PyMuPDF"
    )
    sys.exit()

# keyring là tùy chọn
try:
    import keyring  # type: ignore
    HAS_KEYRING = True
except Exception:
    HAS_KEYRING = False


# ----------------- TÍCH HỢP KEY JSON -----------------
#
# !!! QUAN TRỌNG !!!
# XÓA KEY CŨ CỦA BẠN NGAY LẬP TỨC.
# TẠO MỘT KEY MỚI VÀ DÁN NỘI DUNG FILE `credentials.json` MỚI VÀO ĐÂY.
#
SERVICE_ACCOUNT_INFO = {}
try:
    # Thử load từ file credentials.json bên ngoài (đã được gitignore)
    cred_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'credentials.json')
    if os.path.exists(cred_path):
        with open(cred_path, 'r', encoding='utf-8') as f:
            SERVICE_ACCOUNT_INFO = json.load(f)
except Exception as e:
    print(f"Warning: Could not load credentials.json: {e}")

# -----------------------------------------------------

WINDOW_THEMES = {
    "dark": {
        "bg": "#1f1f1f",
        "surface": "#262626",
        "fg": "#f5f5f5",
        "muted": "#a0a0a0",
        "border": "#3a3a3a",
        "accent": "#4cc9f0",
        "title_bg": "#2c2c2c",
        "title_fg": "#f5f5f5",
        "button_bg": "#333333",
        "button_fg": "#f5f5f5",
        "entry_bg": "#2f2f2f",
        "entry_fg": "#f5f5f5"
    },
    "light": {
        "bg": "#f8f8f8",
        "surface": "#ffffff",
        "fg": "#1f1f1f",
        "muted": "#5f5f5f",
        "border": "#d0d0d0",
        "accent": "#0078d7",
        "title_bg": "#ececec",
        "title_fg": "#1f1f1f",
        "button_bg": "#e6e6e6",
        "button_fg": "#1f1f1f",
        "entry_bg": "#ffffff",
        "entry_fg": "#1f1f1f"
    }
}


def get_window_theme(name: str) -> dict:
    return WINDOW_THEMES.get(name, WINDOW_THEMES["dark"])


# Giả định file này tồn tại, nếu không có, bạn cần tạo file automation_logic.py
try:
    import automation_logic as auto
except ImportError:
    class MockAuto:
        def take_app_screenshot(self, app_title, save_path):
                print(f"--- GIẢ LẬP ---")
                print(f"Đã chụp ảnh cửa sổ '{app_title}'")
                print(f"Lưu tại: {save_path}")
                try:
                    img = Image.new('RGB', (600, 400), color = 'green')
                    d = ImageDraw.Draw(img)
                    fnt = ImageFont.load_default()
                    d.text((10,10), f"Ảnh giả cho {os.path.basename(save_path)}", font=fnt, fill=(255,255,0))
                    img.save(save_path)
                except Exception as e:
                    print(f"Lỗi tạo ảnh giả: {e}")
                print(f"--- KẾT THÚC GIẢ LẬP ---")
    auto = MockAuto()


# --- HÀM HỖ TRỢ TÌM FILE KHI ĐÓNG GÓI EXE ---
def resource_path(relative_path):
#    """ Lấy đường dẫn tuyệt đối tới tài nguyên, hoạt động cho cả chế độ dev và PyInstaller """
    try:
        base_path = sys._MEIPASS
    except AttributeError:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

# ==============================================================================
# --- CÁC LỚP THÔNG BÁO TÙY CHỈNH (CHO ỨNG DỤNG CHÍNH) ---
# ==============================================================================
class CustomDialog:
    def __init__(self, parent, title, message):
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.attributes('-topmost', True)
        self.dialog.overrideredirect(True)
        BG_COLOR, FG_COLOR, BORDER_COLOR, BUTTON_BG, BUTTON_HOVER = "#1e1e1e", "#ffffff", "#0078d4", "#333333", "#555555"
        msg_lines = message.count('\n') + 1
        width, height = 420, 160 + (msg_lines * 10)
        self.dialog.geometry(f'{width}x{height}+0+0')
        self.dialog.configure(bg=BG_COLOR)
        main_frame = tk.Frame(self.dialog, bg=BG_COLOR, highlightbackground=BORDER_COLOR, highlightthickness=1)
        main_frame.pack(expand=True, fill="both", padx=1, pady=1)
        title_bar = tk.Frame(main_frame, bg="#2d2d2d", height=30)
        title_bar.pack(fill="x")
        tk.Label(title_bar, text=title, fg=FG_COLOR, bg="#2d2d2d", font=("Segoe UI", 10, "bold")).pack(pady=5)
        title_bar.bind("<ButtonPress-1>", self.start_move)
        title_bar.bind("<B1-Motion>", self.do_move)
        tk.Label(main_frame, text=message, fg=FG_COLOR, bg=BG_COLOR, font=("Segoe UI", 10), wraplength=width-40, justify="left").pack(pady=20, padx=20)
        ok_button = tk.Button(main_frame, text="OK", command=self.dialog.destroy, bg=BUTTON_BG, fg=FG_COLOR, relief="flat", font=("Segoe UI", 10, "bold"), width=12, activebackground=BUTTON_HOVER, activeforeground=FG_COLOR)
        ok_button.pack(pady=15)
        self.dialog.transient(parent)
        self.dialog.grab_set()
        parent.wait_window(self.dialog)
    def start_move(self, event): self.x, self.y = event.x, event.y
    def do_move(self, event):
        deltax, deltay = event.x - self.x, event.y - self.y
        x, y = self.dialog.winfo_x() + deltax, self.dialog.winfo_y() + deltay
        self.dialog.geometry(f"+{x}+{y}")

class ToastNotification:
    """Toast notification với animation đẹp mắt, trong suốt, click-through, auto-dismiss khi hover"""
    def __init__(self, parent, title, message, duration=1000, notification_type="info"):
        """
        notification_type: "info", "success", "warning", "error"
        duration: thời gian hiển thị (mặc định 1 giây)
        """
        self.toast = tk.Toplevel(parent)
        self.toast.overrideredirect(True)
        self.toast.attributes('-topmost', True)
        
        # Click-through: không thể bấm vào (Windows)
        # Sử dụng cách đơn giản hơn: chỉ làm trong suốt, không click-through hoàn toàn
        # Vì click-through hoàn toàn sẽ làm mất khả năng hover để dismiss
        
        # Màu sắc theo loại thông báo
        color_map = {
            "info": ("#2b2b2b", "#dcdcdc", "#007acc"),
            "success": ("#1e3a1e", "#90ee90", "#00cc00"),
            "warning": ("#3a2e1e", "#ffd700", "#ffaa00"),
            "error": ("#3a1e1e", "#ff6b6b", "#cc0000")
        }
        BG_COLOR, FG_COLOR, BORDER_COLOR = color_map.get(notification_type, color_map["info"])
        
        # Tạo main frame với border
        main_frame = tk.Frame(
            self.toast, 
            bg=BG_COLOR, 
            highlightbackground=BORDER_COLOR, 
            highlightthickness=2
        )
        main_frame.pack()
        
        # Title label
        title_label = tk.Label(
            main_frame, 
            text=title, 
            font=("Segoe UI", 10, "bold"), 
            bg="#3c3c3c", 
            fg=FG_COLOR, 
            width=50
        )
        title_label.pack(fill="x", pady=(0, 1), ipady=4)
        
        # Message label
        msg_label = tk.Label(
            main_frame, 
            text=message, 
            font=("Segoe UI", 9), 
            bg=BG_COLOR, 
            fg=FG_COLOR, 
            wraplength=380, 
            justify="left"
        )
        msg_label.pack(padx=10, pady=10)
        
        # Tính toán vị trí
        try:
            self.toast.update_idletasks()
            window_width = self.toast.winfo_reqwidth()
            window_height = self.toast.winfo_reqheight()
            screen_width = self.toast.winfo_screenwidth()
            x = (screen_width - window_width) // 2
            y = 10
            self.toast.geometry(f"{window_width}x{window_height}+{x}+{y}")
        except Exception:
            pass

        # Biến để quản lý animation
        self.alpha = 0.0
        self.fade_in_step = 0.12
        self.fade_out_step = 0.2
        self.is_dismissing = False
        self.duration = duration
        
        # Bind events để auto-dismiss khi hover
        for widget in [self.toast, main_frame, title_label, msg_label]:
            widget.bind("<Enter>", self._on_mouse_enter)
            widget.bind("<Leave>", self._on_mouse_leave)
        
        # Bắt đầu animation fade in
        self._fade_in()
        
        # Tự động dismiss sau duration
        self.toast.after(duration, self._fade_out)
    
    def _fade_in(self):
        """Animation fade in mượt mà"""
        if self.is_dismissing:
            return
        
        self.alpha = min(0.95, self.alpha + self.fade_in_step)
        try:
            self.toast.attributes('-alpha', self.alpha)
        except Exception:
            pass
        
        if self.alpha < 0.95:
            self.toast.after(20, self._fade_in)
    
    def _fade_out(self):
        """Animation fade out mượt mà"""
        self.is_dismissing = True
        self.alpha = max(0.0, self.alpha - self.fade_out_step)
        try:
            self.toast.attributes('-alpha', self.alpha)
        except Exception:
            pass
        
        if self.alpha > 0.0:
            self.toast.after(20, self._fade_out)
        else:
            self.toast.destroy()
    
    def _on_mouse_enter(self, event):
        """Khi di chuyển chuột vào, tự động biến mất ngay lập tức"""
        if not self.is_dismissing:
            self._fade_out()
    
    def _on_mouse_leave(self, event):
        """Không cần làm gì khi chuột rời"""
        pass

# ==============================================================================
# --- PHẦN LOGIC ĐĂNG NHẬP MỚI (TỪ LOGIN.PY) ---
# ==============================================================================
SPREADSHEET_ID = "1bID05GsQqWJWYA6SBSUJqND6qSve--SMv4or54_SZZM"
SHEET_NAME = "USERS"
TELEGRAM_LINK = "https://t.me/Hama848"
APP_NAME = "Member Login"
VERSION = "v10.0 UI Refresh"
CONFIG_FILE = "config.ini"  # fallback nếu không có keyring
SERVICE_NAME = "LoginApp" # Tên dịch vụ cho keyring

# Cache HWID để tránh gọi lại nhiều lần (tối ưu)
_HWID_CACHE = None

def get_machine_hwid() -> str | None:
    """Tối ưu: cache HWID để tránh gọi lại nhiều lần"""
    global _HWID_CACHE
    if _HWID_CACHE is not None:
        return _HWID_CACHE
    
    try:
        startupinfo = subprocess.STARTUPINFO()
        startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        result = subprocess.check_output(
            ['wmic', 'csproduct', 'get', 'uuid'], stderr=subprocess.DEVNULL, startupinfo=startupinfo
        )
        _HWID_CACHE = result.decode('utf-8').split('\n')[1].strip()
        return _HWID_CACHE
    except Exception:
        return None

def save_credentials(username: str, password: str) -> None:
    if HAS_KEYRING:
        try:
            keyring.set_password(SERVICE_NAME, "username", username)
            keyring.set_password(SERVICE_NAME, f"pass:{username}", password)
            return
        except Exception:
            pass
    # fallback sang ini + base64 (kém an toàn)
    cfg = configparser.ConfigParser()
    cfg['Credentials'] = {
        'user': base64.b64encode(username.encode('utf-8')).decode('utf-8'),
        'pass': base64.b64encode(password.encode('utf-8')).decode('utf-8')
    }
    with open(resource_path(CONFIG_FILE), 'w') as f:
        cfg.write(f)


def load_credentials() -> tuple[str | None, str | None]:
    if HAS_KEYRING:
        try:
            username = keyring.get_password(SERVICE_NAME, "username")
            if username:
                password = keyring.get_password(SERVICE_NAME, f"pass:{username}")
                return username, password
        except Exception:
            pass
    # fallback ini
    try:
        cfg = configparser.ConfigParser()
        cfg.read(resource_path(CONFIG_FILE))
        username = base64.b64decode(cfg.get('Credentials', 'user')).decode('utf-8')
        password = base64.b64decode(cfg.get('Credentials', 'pass')).decode('utf-8')
        return username, password
    except Exception:
        return None, None


def clear_credentials() -> None:
    if HAS_KEYRING:
        try:
            username = keyring.get_password(SERVICE_NAME, "username")
            if username:
                try:
                    keyring.delete_password(SERVICE_NAME, f"pass:{username}")
                except Exception:
                    pass
                try:
                    keyring.delete_password(SERVICE_NAME, "username")
                except Exception:
                    pass
        except Exception:
            pass
    ini_path = resource_path(CONFIG_FILE)
    if os.path.exists(ini_path):
        try:
            os.remove(ini_path)
        except Exception:
            pass

class GoogleSheetManager:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if not cls._instance:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self, spreadsheet_id: str, sheet_name: str):
        self.is_connected = False
        if not hasattr(self, 'spreadsheet_id'):
            self.spreadsheet_id = spreadsheet_id
            self.sheet_name = sheet_name
            self.scope = [
                "https://www.googleapis.com/auth/spreadsheets",
                "https://www.googleapis.com/auth/drive",
            ]
            # Cache cho user data (tối ưu)
            self._user_cache = {}
            self._cache_timestamp = 0
            self._cache_timeout = 30.0  # Cache 30 giây
            self._all_users_df = None  # Cache toàn bộ users
            self.connect()

    def connect(self) -> None:
        try:
            # --- THAY ĐỔI: SỬ DỤNG BIẾN NHÚNG THAY VÌ FILE ---
            if not SERVICE_ACCOUNT_INFO or "type" not in SERVICE_ACCOUNT_INFO:
                print("Lỗi: SERVICE_ACCOUNT_INFO đang trống hoặc không hợp lệ.")
                self.is_connected = False
                return
                
            self.creds = Credentials.from_service_account_info(SERVICE_ACCOUNT_INFO, scopes=self.scope)
            # --- KẾT THÚC THAY ĐỔI ---

            client = gspread.authorize(self.creds)
            spreadsheet = client.open_by_key(self.spreadsheet_id)
            self.sheet = spreadsheet.worksheet(self.sheet_name)
            self.is_connected = True
            # Clear cache khi kết nối lại
            self._user_cache.clear()
            self._all_users_df = None
        except Exception as e:
            self.is_connected = False
            if "invalid_grant" in str(e) or "access_denied" in str(e):
                 print(f"Lỗi kết nối GSheet: Lỗi xác thực. "
                       f"Hãy chắc chắn rằng bạn đã chia sẻ Sheet cho email: {SERVICE_ACCOUNT_INFO.get('client_email')}")
            else:
                print(f"Lỗi kết nối GSheet: {e}")

    def _refresh_user_cache(self):
        """Tải lại cache users nếu cần (tối ưu)"""
        current_time = time.time()
        if (self._all_users_df is None or 
            current_time - self._cache_timestamp > self._cache_timeout):
            try:
                self._all_users_df = pd.DataFrame(self.sheet.get_all_records(head=1))
                self._all_users_df['Username'] = self._all_users_df['Username'].astype(str)
                self._cache_timestamp = current_time
                self._user_cache.clear()  # Clear individual cache
            except Exception as e:
                print(f"Lỗi refresh cache: {e}")
                self._all_users_df = None

    def get_user_data(self, username: str):
        """Tối ưu: sử dụng cache và query nhanh hơn"""
        if not self.is_connected:
            return None
        
        # Kiểm tra cache trước
        if username in self._user_cache:
            cache_time = self._user_cache[username].get('_cache_time', 0)
            if time.time() - cache_time < self._cache_timeout:
                user_data = self._user_cache[username].copy()
                user_data.pop('_cache_time', None)
                return user_data
        
        try:
            # Refresh cache nếu cần
            self._refresh_user_cache()
            
            if self._all_users_df is None:
                return None
            
            # Query từ cached dataframe (nhanh hơn nhiều)
            row = self._all_users_df[self._all_users_df['Username'] == username]
            if not row.empty:
                user_dict = row.iloc[0].to_dict()
                # Cache kết quả
                user_dict['_cache_time'] = time.time()
                self._user_cache[username] = user_dict
                user_dict = user_dict.copy()
                user_dict.pop('_cache_time', None)
                return user_dict
            return None
        except Exception as e:
            print(f"Lỗi lấy dữ liệu người dùng: {e}")
            return None

    def update_hwid(self, username: str, hwid: str) -> bool:
        if not self.is_connected:
            return False
        try:
            user_cell = self.sheet.find(username)
            if not user_cell:
                return False
            headers = [h.strip() for h in self.sheet.row_values(1)]
            hwid_col = headers.index('HWID') + 1
            self.sheet.update_cell(user_cell.row, hwid_col, hwid)
            return True
        except Exception:
            return False

class LoginDialog:
    """Đây là CustomDialog từ login.py, đổi tên để tránh xung đột"""
    def __init__(self, parent, title: str, message: str, kind: str = "info"):
        self.dialog = tk.Toplevel(parent)
        self.dialog.title(title)
        self.dialog.attributes('-topmost', True)
        self.dialog.overrideredirect(True)

        # palette
        BG = "#121212"
        FG = "#ffffff"
        BORDER = "#2e8fff" if kind == "info" else ("#ffa500" if kind == "warn" else "#ff5e5e")
        BUTTON_BG = "#1f1f1f"
        BUTTON_HOVER = "#2a2a2a"

        # size
        lines = message.count('\n') + 1
        width = 400
        height = 150 + (lines * 8)

        # vị trí cố định (0,0)
        self.dialog.geometry(f"{width}x{height}+0+0")
        self.dialog.configure(bg=BG)

        # shadow fake
        shadow = tk.Frame(self.dialog, bg="#000000", highlightthickness=0)
        shadow.place(x=6, y=6, relwidth=1, relheight=1)

        card = tk.Frame(self.dialog, bg=BG, highlightbackground=BORDER, highlightthickness=1)
        card.place(x=0, y=0, relwidth=1, relheight=1)

        title_bar = tk.Frame(card, bg="#1b1b1b", height=32)
        title_bar.pack(fill="x")
        tk.Label(title_bar, text=title, fg=FG, bg="#1b1b1b", font=("Segoe UI", 10, "bold")).pack(pady=6)

        title_bar.bind("<ButtonPress-1>", self.start_move)
        title_bar.bind("<B1-Motion>", self.do_move)

        tk.Label(card, text=message, fg=FG, bg=BG, font=("Segoe UI", 10), wraplength=width-40).pack(pady=18, padx=18)

        ok = tk.Button(card, text="OK", command=self.dialog.destroy, bg=BUTTON_BG, fg=FG,
                       relief="flat", font=("Segoe UI", 10, "bold"), width=12,
                       activebackground=BUTTON_HOVER, activeforeground=FG, cursor="hand2")
        ok.pack(pady=12)

        self.dialog.transient(parent)
        self.dialog.grab_set()
        parent.wait_window(self.dialog)

    def start_move(self, event):
        self.x, self.y = event.x, event.y

    def do_move(self, event):
        dx, dy = event.x - self.x, event.y - self.y
        x, y = self.dialog.winfo_x() + dx, self.dialog.winfo_y() + dy
        self.dialog.geometry(f"+{x}+{y}")

class LoginWindow(tk.Tk):
    """Đây là LoginWindow từ login.py"""
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry("420x560")
        self.resizable(False, False)
        self.configure(bg="#0b0b0b")
        self.attributes('-alpha', 0.0)  # fade-in

        # Palette
        self.BG = "#0b0b0b"
        self.FG = "#ffffff"
        self.LABEL = "#b0b0b0"
        self.HL = "#2e8fff"
        self.INPUT_BG = "#171717"
        self.INPUT_FG = "#e6e6e6"
        self.BTN_BG = "#232323"
        self.BTN_HOVER = "#2e2e2e"
        self.LINK = "#00aaff"

        self.sheet = GoogleSheetManager(SPREADSHEET_ID, SHEET_NAME)

        self._build_ui()
        self._load_saved()
        self._fade_in()

    # ---------- Animations ----------
    def _fade_in(self, a: float = 0.0):
        target = 0.98
        if a < target:
            a = min(a + 0.04, target)
            self.attributes('-alpha', a)
            self.after(15, lambda: self._fade_in(a))

    # ---------- UI ----------
    def _build_ui(self):
        outer = tk.Frame(self, bg=self.BG)
        outer.pack(expand=True, fill="both", padx=24, pady=24)

        # gradient nhẹ (Canvas)
        canvas = tk.Canvas(outer, bg=self.BG, highlightthickness=0)
        canvas.pack(fill="both", expand=True)
        canvas.update()
        w, h = canvas.winfo_width(), canvas.winfo_height()
        for i in range(0, h, 3):  # dải gradient tối giản
            c = 11 + int(i / h * 20)
            canvas.create_line(0, i, w, i, fill=f"#{c:02x}{c:02x}{c:02x}")

        # card (đổ bóng giả)
        self.card = tk.Frame(canvas, bg="#111111", highlightbackground="#1f1f1f", highlightthickness=1)
        self.card.place(relx=0.5, rely=0.5, anchor="c", width=360, height=440)
        tk.Label(self.card, text="MEMBER LOGIN", font=('Segoe UI', 20, 'bold'), fg=self.FG, bg="#111111").pack(pady=(18, 6))
        tk.Label(self.card, text="Đăng nhập để tiếp tục", font=('Segoe UI', 10), fg=self.LABEL, bg="#111111").pack(pady=(0, 16))

        body = tk.Frame(self.card, bg="#111111")
        body.pack(fill="both", expand=True, padx=22)

        # Username
        tk.Label(body, text="Tài khoản", bg="#111111", fg=self.LABEL, font=('Segoe UI', 10)).pack(anchor='w')
        self.user_entry = tk.Entry(body, font=('Segoe UI', 12), bg=self.INPUT_BG, fg=self.INPUT_FG,
                                   insertbackground=self.FG, relief="flat", bd=0, highlightthickness=1,
                                   highlightbackground="#2b2b2b", highlightcolor=self.HL)
        self.user_entry.pack(fill="x", ipady=8, pady=(4, 14))

        # Password + toggle
        tk.Label(body, text="Mật khẩu", bg="#111111", fg=self.LABEL, font=('Segoe UI', 10)).pack(anchor='w')
        pw_wrap = tk.Frame(body, bg="#111111")
        pw_wrap.pack(fill="x", pady=(4, 4))
        self.pass_entry = tk.Entry(pw_wrap, show="●", font=('Segoe UI', 12), bg=self.INPUT_BG, fg=self.INPUT_FG,
                                   insertbackground=self.FG, relief="flat", bd=0, highlightthickness=1,
                                   highlightbackground="#2b2b2b", highlightcolor=self.HL)
        self.pass_entry.pack(side="left", fill="x", expand=True, ipady=8)

        self._pw_visible = False
        self.eye_btn = tk.Button(pw_wrap, text="👁", width=3, command=self._toggle_pw,
                                 bg=self.BTN_BG, fg=self.FG, relief="flat", cursor="hand2",
                                 activebackground=self.BTN_HOVER)
        self.eye_btn.pack(side="left", padx=(6, 0))

        # Remember
        self.remember_var = tk.IntVar(value=0)
        style = ttk.Style()
        style.configure("Dark.TCheckbutton", background="#111111", foreground=self.LABEL, font=('Segoe UI', 9))
        ttk.Checkbutton(body, text="Lưu thông tin đăng nhập", variable=self.remember_var, style="Dark.TCheckbutton").pack(anchor='w', pady=(6, 12))

        # Login button
        self.login_btn = tk.Button(body, text="ĐĂNG NHẬP", command=self._on_login,
                                   bg=self.BTN_BG, fg=self.FG, font=('Segoe UI', 12, 'bold'), relief="flat",
                                   bd=0, activebackground=self.BTN_HOVER, activeforeground=self.FG, cursor="hand2")
        self.login_btn.pack(pady=(6, 10), fill="x", ipady=10)
        self.login_btn.bind("<Enter>", lambda e: self.login_btn.config(bg=self.BTN_HOVER))
        self.login_btn.bind("<Leave>", lambda e: self.login_btn.config(bg=self.BTN_BG))

        # Loader
        self.progress = ttk.Progressbar(body, mode='indeterminate')
        self.progress.pack(fill="x")
        self.progress.stop()
        self.progress.place_forget()

        # Footer
        footer = tk.Frame(self.card, bg="#111111")
        footer.pack(side="bottom", fill="x", pady=(0, 10))
        tk.Label(footer, text=VERSION, font=('Segoe UI', 8), fg=self.LABEL, bg="#111111").pack()
        link_font = font.Font(family="Segoe UI", size=9, underline=True)
        contact = tk.Label(footer, text="Liên hệ: t.me/Hama848", font=link_font, fg=self.LINK, bg="#111111", cursor="hand2")
        contact.pack()
        contact.bind("<Button-1>", lambda e: webbrowser.open_new(TELEGRAM_LINK))

        # Bind phím
        self.bind('<Return>', lambda _: self._on_login())
        self.user_entry.focus()

    def _toggle_pw(self):
        self._pw_visible = not self._pw_visible
        self.pass_entry.config(show='' if self._pw_visible else '●')
        self.eye_btn.config(text="🙈" if self._pw_visible else "👁")

    def _load_saved(self):
        u, p = load_credentials()
        if u and p:
            self.user_entry.insert(0, u)
            self.pass_entry.insert(0, p)
            self.remember_var.set(1)

    # ---------- Logic ----------
    def _lock_ui(self, locked: bool):
        try:
            if not self.winfo_exists(): return
            state = tk.DISABLED if locked else tk.NORMAL
            self.user_entry.config(state=state)
            self.pass_entry.config(state=state)
            self.eye_btn.config(state=state)
            self.login_btn.config(state=state)
            if locked:
                self.progress.place(relx=0.5, rely=0.78, anchor='center', width=280)
                self.progress.start(12)
            else:
                self.progress.stop()
                self.progress.place_forget()
        except tk.TclError:
            pass # Cửa sổ đã bị hủy

    def _on_login(self):
        username = self.user_entry.get().strip()
        password = self.pass_entry.get()
        if not username or not password:
            LoginDialog(self, "Thiếu thông tin", "Vui lòng nhập đầy đủ tên đăng nhập và mật khẩu.")
            return
        self._lock_ui(True)
        # Sử dụng threading để không khóa UI
        threading.Thread(target=self._validate, args=(username, password), daemon=True).start()


    def _validate(self, username: str, password: str):
        """Tối ưu validation với batch UI updates"""
        error_msg = None
        error_kind = "error"
        user = None
        
        try:
            # Kiểm tra kết nối trước
            if not self.sheet.is_connected:
                error_msg = "Không thể kết nối tới máy chủ xác thực.\nVui lòng kiểm tra lại mạng."
                error_kind = "error"
            else:
                # Lấy user data (đã được cache)
                user = self.sheet.get_user_data(username)
                if not user:
                    error_msg = "Tên đăng nhập không tồn tại."
                    error_kind = "error"
                elif str(user.get("Password", "")) != password:
                    error_msg = "Mật khẩu không đúng."
                    error_kind = "error"
                elif user.get("Status") != "Active":
                    error_msg = "Tài khoản này đã bị khóa."
                    error_kind = "warn"
                else:
                    # Kiểm tra hạn dùng (tối ưu: kiểm tra nhanh trước)
                    try:
                        exp = user.get("ExpiryDate", "")
                        if exp:
                            expiry_date = datetime.strptime(exp, "%Y-%m-%d")
                            if datetime.now().date() > expiry_date.date():
                                webbrowser.open_new(TELEGRAM_LINK)
                                error_msg = "Tài khoản của bạn đã hết hạn. Vui lòng liên hệ admin."
                                error_kind = "warn"
                    except Exception:
                        error_msg = "Ngày hết hạn trên server không hợp lệ."
                        error_kind = "warn"
                    
                    # Kiểm tra HWID chỉ khi không có lỗi khác
                    if not error_msg:
                        current_hwid = get_machine_hwid()  # Đã được cache
                        if not current_hwid:
                            error_msg = "Không thể lấy thông tin định danh thiết bị."
                            error_kind = "error"
                        else:
                            stored_hwid = str(user.get("HWID", "")).strip()
                            if not stored_hwid:
                                # Đăng ký HWID mới
                                if not self.sheet.update_hwid(username, current_hwid):
                                    error_msg = "Không thể cập nhật HWID. Vui lòng liên hệ admin."
                                    error_kind = "error"
                                # Nếu thành công, tiếp tục đăng nhập
                            elif stored_hwid != current_hwid:
                                error_msg = f"Tài khoản đã đăng ký trên thiết bị khác.\nVui lòng liên hệ: {TELEGRAM_LINK}"
                                error_kind = "error"
            
            # Batch UI updates (tối ưu)
            if error_msg:
                self.after(0, lambda: LoginDialog(self, "Lỗi" if error_kind == "error" else "Thông báo", error_msg, kind=error_kind))
                self.after(0, self._lock_ui, False)
                return
            
            # Đăng nhập thành công - xử lý remember và notification
            if user:
                # Remember credentials
                if self.remember_var.get() == 1:
                    save_credentials(username, password)
                else:
                    clear_credentials()
                
                # Thông báo từ admin (nếu có)
                note = str(user.get("Notification", "")).strip()
                if note:
                    # Hiển thị notification trước, sau đó mới đăng nhập
                    def show_note_and_login():
                        LoginDialog(self, "Thông báo từ Admin", note)
                        self.login_successful(user)
                    self.after(0, show_note_and_login)
                else:
                    # Đăng nhập ngay
                    self.after(0, self.login_successful, user)
            
        except Exception as e:
            print(f"Lỗi validation: {e}")
            self.after(0, lambda: LoginDialog(self, "Lỗi", f"Có lỗi xảy ra khi đăng nhập: {e}", kind="error"))
        finally:
            # Chỉ unlock UI nếu chưa chuyển sang app chính
            if error_msg or not user:
                self.after(0, self._lock_ui, False)

    def login_successful(self, user_data):
        self.destroy() # Đóng cửa sổ login
        launch_main_app(user_data)


def attempt_auto_login():
    """Tối ưu auto login với validation nhanh hơn"""
    print("Đang thử đăng nhập tự động...")
    u, p = load_credentials()
    if not (u and p):
        print("Không tìm thấy thông tin đăng nhập đã lưu.")
        return None

    # Tái sử dụng GoogleSheetManager instance (tối ưu)
    gs = GoogleSheetManager(SPREADSHEET_ID, SHEET_NAME)
    if not gs.is_connected:
        tmp = tk.Tk()
        tmp.withdraw()
        LoginDialog(tmp, "Lỗi mạng", "Không thể kết nối tới máy chủ xác thực.\nVui lòng kiểm tra lại mạng.", kind="error")
        tmp.destroy()
        return "exit"

    # Lấy user data (đã được cache)
    user = gs.get_user_data(u)
    if not user:
        print("Tên đăng nhập không tồn tại.")
        clear_credentials()
        return None
    
    # Validation nhanh (kiểm tra password trước)
    if str(user.get("Password", "")) != p:
        print("Mật khẩu không đúng.")
        clear_credentials()
        return None
    
    if user.get("Status") != "Active":
        print("Tài khoản đã bị khóa.")
        clear_credentials()
        return None
    
    # Kiểm tra HWID (đã được cache)
    current_hwid = get_machine_hwid()
    stored_hwid = str(user.get("HWID", "")).strip()
    if stored_hwid and stored_hwid != (current_hwid or ""):
        print("HWID không khớp.")
        clear_credentials()
        return None
    
    # Kiểm tra hạn dùng
    try:
        exp = user.get("ExpiryDate", "")
        if exp:
            expiry = datetime.strptime(exp, "%Y-%m-%d")
            if datetime.now().date() > expiry.date():
                print("Tài khoản đã hết hạn.")
                clear_credentials()
                return None
    except Exception:
        print("Lỗi kiểm tra ngày hết hạn.")
        clear_credentials()
        return None
    
    # Đăng nhập thành công
    print("Đăng nhập tự động thành công!")
    
    # Hiển thị notification nếu có (non-blocking)
    note = str(user.get("Notification", "")).strip()
    if note:
        try:
            t = tk.Tk()
            t.withdraw()
            LoginDialog(t, "Thông báo từ Admin", note)
            t.destroy()
        except Exception:
            pass
    
    return user

# ==============================================================================
# --- BẮT ĐẦU CODE ỨNG DỤNG CHÍNH (TỪ TX14.PY) ---
# ==============================================================================
class ImageViewer(tk.Toplevel):
    """Window hiển thị ảnh với giao diện tối/ sáng tùy chỉnh, có thể kéo/đổi kích thước."""
    def __init__(self, parent, title="", x=0, y=0, theme="dark", geometry=None,
                 on_close=None, on_theme_change=None, on_geometry_change=None):
        super().__init__(parent)
        self.title(title)
        self.withdraw()
        self.overrideredirect(True)
        self.attributes('-topmost', True)
        self.minsize(360, 260)
        
        self.on_close_callback = on_close
        self.on_theme_change_callback = on_theme_change
        self.on_geometry_change_callback = on_geometry_change
        
        self.theme = theme if theme in WINDOW_THEMES else "dark"
        default_geometry = f"600x600+{x}+{y}"
        self.geometry(geometry or default_geometry)
        
        self.image_tk, self.pil_image, self.scale, self.image_id = None, None, 1.0, None
        self.pan_start_x, self.pan_start_y = 0, 0
        self._move_start_x = 0
        self._move_start_y = 0
        self._resize_start = None
        
        self._build_ui(title)
        self._apply_theme()
        
        self.bind("<Configure>", self._on_window_configure)
        self.deiconify()
    
    def _build_ui(self, title: str):
        palette = get_window_theme(self.theme)
        
        self.container = tk.Frame(self, bg=palette["surface"], bd=0, highlightthickness=0)
        self.container.pack(fill="both", expand=True)
        
        self.title_bar = tk.Frame(self.container, bg=palette["title_bg"], height=34)
        self.title_bar.pack(fill="x")
        self.title_bar.pack_propagate(False)
        
        self.title_label = tk.Label(
            self.title_bar,
            text=title,
            fg=palette["title_fg"],
            bg=palette["title_bg"],
            font=("Segoe UI", 9, "bold"),
            anchor="w"
        )
        self.title_label.pack(side="left", padx=10, fill="y")
        
        # Nút Pin cho artwork viewer
        self.pin_btn = tk.Button(
            self.title_bar,
            text="📌",
            command=self._reset_position,
            bg=palette["button_bg"],
            fg=palette["button_fg"],
            relief="flat",
            width=2,
            cursor="hand2",
            bd=0,
            font=("Segoe UI", 8)
        )
        self.pin_btn.pack(side="left", padx=(5, 0), pady=4)
        
        self.theme_btn = tk.Button(
            self.title_bar,
            text=self._theme_icon(),
            command=self._toggle_theme,
            bg=palette["button_bg"],
            fg=palette["button_fg"],
            relief="flat",
            width=3,
            cursor="hand2",
            bd=0
        )
        self.theme_btn.pack(side="right", padx=(0, 2), pady=4)
        
        self.close_btn = tk.Button(
            self.title_bar,
            text="✕",
            command=self._handle_close,
            bg=palette["button_bg"],
            fg=palette["button_fg"],
            relief="flat",
            width=3,
            cursor="hand2",
            bd=0
        )
        self.close_btn.pack(side="right", padx=(0, 4), pady=4)
        
        for widget in (self.title_bar, self.title_label):
            widget.bind("<ButtonPress-1>", self._start_move)
            widget.bind("<B1-Motion>", self._do_move)
        
        self.canvas = tk.Canvas(self.container, bg=palette["surface"], highlightthickness=0, bd=0)
        self.canvas.pack(fill="both", expand=True)
        
        # Bind events
        self.canvas.bind("<MouseWheel>", self._on_mouse_wheel)
        self.canvas.bind("<Button-4>", self._on_mouse_wheel)
        self.canvas.bind("<Button-5>", self._on_mouse_wheel)
        self.canvas.bind("<ButtonPress-1>", self._on_pan_start)
        self.canvas.bind("<B1-Motion>", self._on_pan_drag)
        self.canvas.bind("<ButtonRelease-1>", self._on_pan_end)
        self.canvas.bind("<Double-Button-1>", self._reset_zoom)
        
        # Resize handles - 4 góc và 4 cạnh
        handle_size = 8
        handle_bg = palette["surface"]
        
        # Góc dưới phải (SE) - resize cả 2 chiều
        self.size_handle_se = tk.Frame(
            self.container,
            bg=handle_bg,
            cursor="size_nw_se",
            width=handle_size,
            height=handle_size
        )
        self.size_handle_se.place(relx=1.0, rely=1.0, anchor="se", x=0, y=0)
        self.size_handle_se.bind("<ButtonPress-1>", lambda e: self._start_resize(e, "se"))
        self.size_handle_se.bind("<B1-Motion>", lambda e: self._perform_resize(e, "se"))
        self.size_handle_se.bind("<ButtonRelease-1>", self._end_resize)
        
        # Cạnh dưới (S) - resize chiều cao
        self.size_handle_s = tk.Frame(
            self.container,
            bg=handle_bg,
            cursor="sb_v_double_arrow",
            width=100,
            height=handle_size
        )
        self.size_handle_s.place(relx=0.5, rely=1.0, anchor="s", y=0)
        self.size_handle_s.bind("<ButtonPress-1>", lambda e: self._start_resize(e, "s"))
        self.size_handle_s.bind("<B1-Motion>", lambda e: self._perform_resize(e, "s"))
        self.size_handle_s.bind("<ButtonRelease-1>", self._end_resize)
        
        # Cạnh phải (E) - resize chiều rộng
        self.size_handle_e = tk.Frame(
            self.container,
            bg=handle_bg,
            cursor="sb_h_double_arrow",
            width=handle_size,
            height=100
        )
        self.size_handle_e.place(relx=1.0, rely=0.5, anchor="e", x=0)
        self.size_handle_e.bind("<ButtonPress-1>", lambda e: self._start_resize(e, "e"))
        self.size_handle_e.bind("<B1-Motion>", lambda e: self._perform_resize(e, "e"))
        self.size_handle_e.bind("<ButtonRelease-1>", self._end_resize)
        
        # Góc dưới trái (SW) - resize cả 2 chiều
        self.size_handle_sw = tk.Frame(
            self.container,
            bg=handle_bg,
            cursor="size_ne_sw",
            width=handle_size,
            height=handle_size
        )
        self.size_handle_sw.place(relx=0.0, rely=1.0, anchor="sw", x=0, y=0)
        self.size_handle_sw.bind("<ButtonPress-1>", lambda e: self._start_resize(e, "sw"))
        self.size_handle_sw.bind("<B1-Motion>", lambda e: self._perform_resize(e, "sw"))
        self.size_handle_sw.bind("<ButtonRelease-1>", self._end_resize)
        
        # Góc trên phải (NE) - resize cả 2 chiều
        self.size_handle_ne = tk.Frame(
            self.container,
            bg=handle_bg,
            cursor="size_nw_se",
            width=handle_size,
            height=handle_size
        )
        self.size_handle_ne.place(relx=1.0, rely=0.0, anchor="ne", x=0, y=0)
        self.size_handle_ne.bind("<ButtonPress-1>", lambda e: self._start_resize(e, "ne"))
        self.size_handle_ne.bind("<B1-Motion>", lambda e: self._perform_resize(e, "ne"))
        self.size_handle_ne.bind("<ButtonRelease-1>", self._end_resize)
    
    def _theme_icon(self) -> str:
        return "🌙" if self.theme == "light" else "☀"
    
    def _handle_close(self):
        if self.on_close_callback:
            try:
                self.on_close_callback()
            except Exception:
                pass
        self.destroy()
    
    def _toggle_theme(self):
        self.theme = "light" if self.theme == "dark" else "dark"
        self._apply_theme()
        if self.on_theme_change_callback:
            try:
                self.on_theme_change_callback(self.theme)
            except Exception:
                pass
    
    def _reset_position(self):
        """Reset artwork viewer về vị trí mặc định (top center)"""
        try:
            screen_width = self.winfo_screenwidth()
            x = (screen_width - 600) // 2
            y = 10
            self.geometry(f"600x600+{x}+{y}")
            if self.on_geometry_change_callback:
                try:
                    self.on_geometry_change_callback(self.geometry())
                except Exception:
                    pass
        except Exception as e:
            print(f"Lỗi reset artwork position: {e}")
    
    def set_theme(self, theme_name: str):
        if theme_name not in WINDOW_THEMES:
            return
        self.theme = theme_name
        self._apply_theme()
    
    def update_title(self, title: str):
        self.title_label.config(text=title)
        try:
            self.title(title)
        except Exception:
            pass
    
    def _apply_theme(self):
        palette = get_window_theme(self.theme)
        self.container.config(bg=palette["surface"])
        self.title_bar.config(bg=palette["title_bg"])
        self.title_label.config(bg=palette["title_bg"], fg=palette["title_fg"])
        self.theme_btn.config(
            bg=palette["button_bg"],
            fg=palette["button_fg"],
            activebackground=palette["button_bg"],
            activeforeground=palette["button_fg"],
            text=self._theme_icon()
        )
        self.close_btn.config(
            bg=palette["button_bg"],
            fg=palette["button_fg"],
            activebackground="#e81123",
            activeforeground="#ffffff"
        )
        self.canvas.config(bg=palette["surface"])
        handle_bg = palette["surface"]
        if hasattr(self, "size_handle_se") and self.size_handle_se:
            self.size_handle_se.config(bg=handle_bg)
        if hasattr(self, "size_handle_s") and self.size_handle_s:
            self.size_handle_s.config(bg=handle_bg)
        if hasattr(self, "size_handle_e") and self.size_handle_e:
            self.size_handle_e.config(bg=handle_bg)
        if hasattr(self, "size_handle_sw") and self.size_handle_sw:
            self.size_handle_sw.config(bg=handle_bg)
        if hasattr(self, "size_handle_ne") and self.size_handle_ne:
            self.size_handle_ne.config(bg=handle_bg)
        self.configure(bg=palette["surface"])
        self._display_image()
    
    def _start_move(self, event):
        self._move_start_x = event.x_root - self.winfo_x()
        self._move_start_y = event.y_root - self.winfo_y()
    
    def _do_move(self, event):
        new_x = event.x_root - self._move_start_x
        new_y = event.y_root - self._move_start_y
        self.geometry(f"+{new_x}+{new_y}")
    
    def _start_resize(self, event, direction="se"):
        self._resize_start = (
            event.x_root,
            event.y_root,
            self.winfo_x(),
            self.winfo_y(),
            self.winfo_width(),
            self.winfo_height(),
            direction
        )
    
    def _perform_resize(self, event, direction="se"):
        if not self._resize_start:
            return
        start_x_root, start_y_root, start_x, start_y, start_w, start_h, resize_dir = self._resize_start
        dx = event.x_root - start_x_root
        dy = event.y_root - start_y_root
        
        new_w = start_w
        new_h = start_h
        new_x = start_x
        new_y = start_y
        
        if resize_dir == "se":  # Góc dưới phải
            new_w = max(320, start_w + dx)
            new_h = max(240, start_h + dy)
        elif resize_dir == "s":  # Cạnh dưới
            new_h = max(240, start_h + dy)
        elif resize_dir == "e":  # Cạnh phải
            new_w = max(320, start_w + dx)
        elif resize_dir == "sw":  # Góc dưới trái
            new_w = max(320, start_w - dx)
            new_h = max(240, start_h + dy)
            new_x = start_x + dx
        elif resize_dir == "ne":  # Góc trên phải
            new_w = max(320, start_w + dx)
            new_h = max(240, start_h - dy)
            new_y = start_y + dy
        
        self.geometry(f"{int(new_w)}x{int(new_h)}+{int(new_x)}+{int(new_y)}")
        self._fit_image_to_canvas()
    
    def _end_resize(self, _event):
        self._resize_start = None
    
    def _reset_zoom(self, event):
        """Reset zoom về mặc định"""
        if self.pil_image:
            self.scale = 1.0
            self._fit_image_to_canvas()
    def show_image(self, image_data):
        """Tối ưu: Hiển thị ảnh không có overlay text"""
        try:
            self.pil_image = Image.open(io.BytesIO(image_data)).convert("RGBA")
            # Không vẽ text overlay nữa để ảnh đẹp hơn
            self._fit_image_to_canvas()
        except Exception as e:
            # Hiển thị lỗi đẹp hơn
            self.canvas.create_text(
                300, 300, 
                text=f"Lỗi tải ảnh:\n{e}", 
                fill="#ff6b6b", 
                font=("Segoe UI", 11),
                justify="center"
            )
    def _fit_image_to_canvas(self):
        canvas_width, canvas_height = self.winfo_width(), self.winfo_height()
        if canvas_width <= 1 or not self.pil_image:
            self.after(50, self._fit_image_to_canvas)
            return
        img_width, img_height = self.pil_image.size
        ratio = min(canvas_width / img_width, canvas_height / img_height)
        self.scale = ratio
        self._display_image()
    def _display_image(self):
        """Tối ưu: Hiển thị ảnh với chất lượng tốt hơn"""
        if not self.pil_image:
            return
        new_width = int(self.pil_image.width * self.scale)
        new_height = int(self.pil_image.height * self.scale)
        if new_width < 1 or new_height < 1:
            return
        
        # Resize với chất lượng tốt hơn
        resized_image = self.pil_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        self.image_tk = ImageTk.PhotoImage(resized_image)
        
        if self.image_id:
            self.canvas.delete(self.image_id)
        
        # Căn giữa ảnh
        canvas_width = self.winfo_width()
        canvas_height = self.winfo_height()
        x = (canvas_width - new_width) / 2
        y = (canvas_height - new_height) / 2
        self.image_id = self.canvas.create_image(x, y, anchor="nw", image=self.image_tk)
        self.canvas.tag_lower(self.image_id)
    def _on_mouse_wheel(self, event):
        """Tối ưu: Zoom mượt mà hơn"""
        if not self.image_id or not self.pil_image:
            return
        
        # Lấy vị trí chuột trên canvas
        x = self.canvas.canvasx(event.x)
        y = self.canvas.canvasy(event.y)
        
        # Tính scale factor
        scale_factor = 1.15 if (event.num == 4 or (hasattr(event, 'delta') and event.delta > 0)) else 0.85
        
        # Giới hạn zoom
        new_scale = self.scale * scale_factor
        if not (0.1 < new_scale < 10.0):
            return
        
        # Zoom tại vị trí chuột
        self.scale = new_scale
        self.canvas.scale("all", x, y, scale_factor, scale_factor)
        
        # Redraw để đảm bảo chất lượng
        self.after(50, self._display_image)
    def _on_pan_start(self, event):
        """Bắt đầu pan với cursor thay đổi"""
        self.canvas.scan_mark(event.x, event.y)
        self.canvas.config(cursor="hand2")
        self.pan_start_x = event.x
        self.pan_start_y = event.y
    
    def _on_pan_drag(self, event):
        """Pan image"""
        self.canvas.scan_dragto(event.x, event.y, gain=1)
    
    def _on_pan_end(self, event):
        """Kết thúc pan"""
        self.canvas.config(cursor="")
    def _on_window_configure(self, event):
        if event.widget != self:
            return
        self._fit_image_to_canvas()
        if self.on_geometry_change_callback:
            try:
                self.on_geometry_change_callback(self.geometry())
            except Exception:
                pass



class App(tk.Tk):
    def __init__(self, user_data):
        super().__init__()
        self.wm_attributes("-toolwindow", 1)
        self.user_data = user_data
        
        self.create_today_folder()

        width, height = 350, 580
        y_pos = self.winfo_screenheight() - height - 80
        x_pos = -8
        self.geometry(f"{width}x{height}+{x_pos}+{y_pos}")
        self.minsize(width, height)
        
        # Thêm event click vào title bar để thu nhỏ (thay vì nút minimize)
        self.after(200, self._setup_titlebar_minimize)
        
        self.df, self.current_row_index = None, -1
        self.cpnp_preview_window, self.artwork_preview_window = None, None
        
        self.active_toast = None
        self.running_tasks = set()
        
        # Cache cho file checking để tăng tốc độ (tối ưu)
        self._file_check_cache = {}  # Cache kết quả kiểm tra file
        self._file_check_cache_time = {}  # Thời gian cache
        self._cache_timeout = 3.0  # Cache hết hạn sau 3 giây (tăng từ 2s)
        self._last_file_check_time = 0
        self._file_check_debounce_time = 0.5  # Debounce 500ms (tăng từ 300ms để giảm tải)
        
        # Thread pool cho các tác vụ kiểm tra file (tối ưu)
        self._check_threads = []
        self._check_lock = threading.Lock()
        self._max_check_threads = 3  # Giới hạn số thread đồng thời
        
        # Notification queue để tránh spam thông báo
        self._notification_queue = []
        self._last_notification_time = {}
        self._notification_cooldown = 1.5  # Cooldown 1.5 giây (tăng từ 1s)
        
        # Cache cho PDF reading (tối ưu)
        self._pdf_cache = {}
        self._pdf_cache_time = {}
        self._pdf_cache_timeout = 5.0  # Cache PDF 5 giây
        
        # Cache cleanup timer (tối ưu memory)
        self._cache_cleanup_interval = 30.0  # Cleanup cache mỗi 30 giây
        self._last_cache_cleanup = time.time()
        self.after(int(self._cache_cleanup_interval * 1000), self._cleanup_cache)

        self.embroidery_specs = None
        
        self.page_info_var = tk.StringVar(value="...")
        self.final_filename_var = tk.StringVar()
        self.add_color_var = tk.BooleanVar(value=True)
        self.csv_folder_var = tk.StringVar()
        self.csv_display_var = tk.StringVar(value="Chưa chọn thư mục")
        self.stitches_status_var = tk.StringVar(value="...")
        self.file_check_status_var = tk.StringVar(value="...")
        self.layer_count_var = tk.StringVar(value="...")
        self.color_status_var = tk.StringVar(value="...")
        
        self.embroidery_check_status_var = tk.StringVar(value="...")

        self.marquee_display_var = tk.StringVar(value="...")
        
        self.task_vars = {
            "1": tk.BooleanVar(), "3": tk.BooleanVar(), "4": tk.BooleanVar(),
            "5": tk.BooleanVar(), "6": tk.BooleanVar(), "F": tk.BooleanVar()
        }
        self.task_checkboxes = {}
        self.monitoring_thread = None
        self.stop_monitoring = threading.Event()
        
        self.add_color_var.trace_add("write", lambda *args: self.update_final_filename())
        
        self.COLOR_ALIASES = {"999": "9", "888": "8"}
        self.PALETTE_M08 = {"9", "8", "1037", "1055", "1145", "1072", "1148", "1274"}
        self.PALETTE_M15 = self.PALETTE_M08.union({"1425", "1180", "1397", "1309", "1118", "1133", "1032"})
        self.PALETTE_DST = {
            "8", "9", "1072", "1055", "1344", "1148", "1131", "1309", "1278",
            "1018", "1053", "1032", "1118", "1044", "1274", "1432", "1133",
            "1373", "1425", "1394", "1098", "1696", "1397", "1157", "1180",
            "1145", "1374", "1037", "1477", "1412"
        }

        self.small_font = font.Font(family="Segoe UI", size=8)
        
        style = ttk.Style(self)
        style.configure("Small.TLabel", font=self.small_font)
        style.configure("Small.Error.TLabel", font=self.small_font, foreground="red")
        style.configure("Small.Success.TLabel", font=self.small_font, foreground="green")
        style.map("TEntry", fieldbackground=[("readonly", "#EBEBE4")])
        
        self.title_colors = ['#FF8C00', '#00CED1', '#2E8B57', '#DA70D6', '#FFD700', '#6495ED', '#FF69B4']
        self.util_button_colors = {
            "CreatePO": "#A9DFBF", "OpenFolder": "#A9CCE3", "CopyPath": "#F9E79F",
            "ZipFolder": "#D7BDE2", "Screenshot": "#F5B7B1", "OpenPDF": "#E74C3C",
            "OpenASIN": "#F39C12", "CopyItemID": "#85C1E9", "CheckPNG": "#2ECC71"
        }
        
        for i, color in enumerate(self.title_colors):
            style.configure(f"Title{i}.TLabel", background=color, padding=(3,2,3,2), font=("Segoe UI", 7, "bold"), anchor='e', foreground='white')
        
        for name, color in self.util_button_colors.items():
            style.configure(f"{name}.TButton", background=color, foreground='black', font=("Segoe UI", 8, "bold"), anchor='center', padding=(2))
            style.map(f"{name}.TButton", background=[('active', '#BFBFBF')])
        
        self.marquee_canvas = None
        self.marquee_text_id = None
        self.marquee_text_color = "green"
        self.settings_file = ""
        self.settings_data = self._default_settings()
        self._settings_save_job = None
        self.customize_row_widgets = []
        self.customize_canvas = None
        self.customize_rows_container = None
        self.customize_theme_btn = None
        self.customize_close_btn = None
        self.customize_header = None
        self.customize_title_label = None
        self.customize_content = None
        self.customize_size_handle = None
        self._customize_drag_offset = (0, 0)
        self._customize_resize_start = None
        
        self.create_widgets()
        try:
            self.bind_all("<Control-r>", lambda e: self.load_embroidery_specs())
            self.bind_all("<Control-Left>", lambda e: self.prev_row())
            self.bind_all("<Control-Right>", lambda e: self.next_row())
            # Phím tắt Ctrl+E để reload dữ liệu
            self.bind_all("<Control-e>", lambda e: self.start_csv_loading_thread())
            # Phím tắt Ctrl+Alt+Shift+P để đóng tool
            self.bind_all("<Control-Alt-Shift-P>", lambda e: self.on_closing())
        except Exception:
            pass
        self.load_settings()
        self.load_embroidery_specs()
        try:
            self._start_spec_watcher()
        except Exception:
            pass
        self.set_ui_state()
        self.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.start_background_tasks()
        
        self.after(100, self._animate_marquee)
        
        self.show_success_message("Chào mừng", f"Xin chào {self.user_data.get('Username', 'bạn')}!")
    
    def _setup_titlebar_minimize(self):
        """Thiết lập click vào title bar để thu nhỏ ứng dụng"""
        try:
            # Bind click vào title bar để thu nhỏ
            def on_titlebar_click(event):
                # Kiểm tra nếu click vào vùng title bar (y < 30) và không phải widget con
                # Chỉ xử lý khi click trực tiếp vào cửa sổ chính, không phải widget con
                widget_under_cursor = event.widget
                if widget_under_cursor == self or str(widget_under_cursor) == '.':
                    if event.y < 30:
                        self.iconify()
                        return "break"  # Ngăn event lan truyền
            
            # Bind cho cửa sổ chính
            self.bind('<Button-1>', on_titlebar_click)
        except Exception as e:
            print(f"Lỗi khi thiết lập title bar minimize: {e}")
    
    def create_widgets(self):
        # Nút Pin nhỏ ở góc trên phải (cạnh vị trí nút X)
        pin_btn = tk.Button(
            self,
            text="📌",
            command=self._reset_main_position,
            bg="#2b2b2b",
            fg="#ffffff",
            relief="flat",
            width=2,
            cursor="hand2",
            bd=0,
            font=("Segoe UI", 8)
        )
        pin_btn.place(x=320, y=2)  # Góc trên phải, cạnh nút X
        
        main_frame = ttk.Frame(self, padding=5)
        main_frame.pack(side="top", fill="both", expand=True)

        control_frame = ttk.Frame(main_frame)
        control_frame.pack(side="top", fill="x")

        load_area_frame = ttk.Frame(control_frame)
        load_area_frame.pack(fill="x", pady=2)
        load_area_frame.columnconfigure(0, weight=3)
        load_area_frame.columnconfigure(1, weight=2)

        csv_frame = ttk.LabelFrame(load_area_frame, text="Thư Mục CSV")
        csv_frame.grid(row=0, column=0, sticky="ew")
        csv_frame.columnconfigure(0, weight=1)

        self.csv_display_label = ttk.Label(csv_frame, textvariable=self.csv_display_var, anchor='w', wraplength=120)
        self.csv_display_label.grid(row=0, column=0, sticky='ew', padx=5, pady=2)
        self.btn_select_csv = ttk.Button(csv_frame, text="...", command=self.select_csv_folder, width=3)
        self.btn_select_csv.grid(row=0, column=1, sticky='e', padx=5, pady=2)
        self.btn_load_data = ttk.Button(load_area_frame, text="Tải Dữ Liệu", command=self.start_csv_loading_thread)
        self.btn_load_data.grid(row=0, column=1, sticky="nsew", ipady=2, padx=(5,0))

        action_area_frame = ttk.Frame(control_frame)
        action_area_frame.pack(fill="x", pady=2)
        action_area_frame.columnconfigure(0, weight=3)
        action_area_frame.columnconfigure(1, weight=2)

        action_frame = ttk.LabelFrame(action_area_frame, text="Tác Vụ & Tùy Chọn")
        action_frame.grid(row=0, column=0, sticky="ew")
        
        self.task_checkbox_frame = ttk.Frame(action_frame)
        self.task_checkbox_frame.pack(fill='x', padx=5, pady=(5,2))
        
        pdf_option_frame = ttk.Frame(action_frame)
        pdf_option_frame.pack(fill='x', padx=5, pady=2)
        
        self.add_color_cb = ttk.Checkbutton(pdf_option_frame, text="Thêm màu", variable=self.add_color_var)
        self.add_color_cb.pack(side='left')
        
        self.btn_update_filename = ttk.Button(pdf_option_frame, text="Cộng màu", command=self.update_filename_from_pdf_button_command)
        self.btn_update_filename.pack(side='left', padx=(5,0))
        
        filename_frame = ttk.Frame(action_frame)
        filename_frame.pack(fill='x', padx=5, pady=(5,0))
        ttk.Label(filename_frame, text="Tên file ảnh (xem trước):", style="Small.TLabel").pack(side='left', anchor='w')
        ttk.Label(filename_frame, textvariable=self.layer_count_var, font=(self.small_font.cget("family"), self.small_font.cget("size"), "italic")).pack(side='right', anchor='e')
        
        self.final_filename_entry = ttk.Entry(action_frame, textvariable=self.final_filename_var, font=self.small_font)
        self.final_filename_entry.pack(fill='x', padx=5, pady=(0, 5), ipady=0)
        
        self.btn_process = ttk.Button(action_area_frame, text="▶ Chạy\nTác Vụ", command=self.process_row_logic)
        self.btn_process.grid(row=0, column=1, sticky="nsew", ipady=3, padx=(5,0))
        
        details_container = ttk.Frame(self)
        details_container.pack(side="top", fill="both", expand=True, padx=5, pady=(5,0))
        details_container.columnconfigure(1, weight=1)
        
        # Frame tiện ích (không có nút toggle)
        self.utils_wrapper = ttk.LabelFrame(details_container, text="Tiện Ích")
        self.utils_wrapper.grid(row=0, column=0, sticky="ns", padx=(0,5))
        
        # Frame chứa nội dung tiện ích
        self.utils_content_frame = ttk.Frame(self.utils_wrapper)
        self.utils_content_frame.pack(fill="both", expand=True)
        btn_width = 12
        
        # Nút minimize đã chuyển xuống footer

        
        self.btn_create_po = ttk.Button(self.utils_content_frame, text="Tạo PO", command=self.create_po_folder_only, style="CreatePO.TButton", width=btn_width)
        self.btn_create_po.pack(fill='x', padx=2, pady=1)
        self.btn_open_folder = ttk.Button(self.utils_content_frame, text="Mở Folder", command=self.open_current_folder, style="OpenFolder.TButton", width=btn_width)
        self.btn_open_folder.pack(fill='x', padx=2, pady=1)
        self.btn_screenshot = ttk.Button(self.utils_content_frame, text="Chụp Ảnh", command=self.take_screenshot_command, style="Screenshot.TButton", width=btn_width)
        self.btn_screenshot.pack(fill='x', padx=2, pady=1)
        self.btn_zip_folder = ttk.Button(self.utils_content_frame, text="Nén Zip", command=self.zip_current_po_folder, style="ZipFolder.TButton", width=btn_width)
        self.btn_zip_folder.pack(fill='x', padx=2, pady=1)
        self.btn_copy_path = ttk.Button(self.utils_content_frame, text="Copy Path", command=lambda: self.copy_to_clipboard(self.prepare_paths_for_current_row(create_dirs=False)[0]), style="CopyPath.TButton", width=btn_width)
        self.btn_copy_path.pack(fill='x', padx=2, pady=1)
        self.btn_copy_item_id = ttk.Button(self.utils_content_frame, text="Copy ID + Task", command=self.copy_item_id_with_task, style="CopyItemID.TButton", width=btn_width)
        self.btn_copy_item_id.pack(fill='x', padx=2, pady=1)
        self.btn_check_png = ttk.Button(self.utils_content_frame, text="C-PNG", command=self.compare_images, style="CheckPNG.TButton", width=btn_width)
        self.btn_check_png.pack(fill='x', padx=2, pady=1)
        
        # Status indicator light (traffic light)
        self.status_indicator = tk.Canvas(self.utils_content_frame, width=80, height=80, bg="#2f2f2f", highlightthickness=0)
        self.status_indicator.pack(fill='x', padx=2, pady=5)
        self.status_light = self.status_indicator.create_rectangle(10, 10, 70, 70, fill="gray", outline="black", width=2)
        self.status_var = tk.StringVar(value="unknown")
        
        data_details_frame = ttk.Frame(details_container)
        data_details_frame.grid(row=0, column=1, sticky="nsew")
        
        title_frame = ttk.Frame(data_details_frame)
        title_frame.pack(fill="x")
        
        data_title_frame = ttk.Frame(title_frame)
        data_title_frame.pack(side="left", fill="x", expand=True)
        ttk.Label(data_title_frame, text="DATA", font=("Segoe UI", 10, "bold")).pack(side="left")
        self.btn_show_customize_table = ttk.Button(
            data_title_frame,
            text="Bảng",
            width=5,
            command=self.toggle_customize_panel
        )
        self.btn_show_customize_table.pack(side="left", padx=(5, 0))
        
        artwork_button_frame = ttk.Frame(title_frame)
        artwork_button_frame.pack(side="right")
        self.btn_preview_artwork = ttk.Button(artwork_button_frame, text="Xem", command=self.toggle_artwork_viewer)
        self.btn_preview_artwork.pack(side="left")
        self.btn_open_artwork = ttk.Button(artwork_button_frame, text="Mở Link", command=self.open_artwork_image)
        self.btn_open_artwork.pack(side="left", padx=(2,0))
        self.btn_download_artwork = ttk.Button(artwork_button_frame, text="↓", command=self.download_artwork_image, width=3)
        self.btn_download_artwork.pack(side="left", padx=(2,0))
        
        ttk.Separator(data_details_frame, orient='horizontal').pack(fill='x', pady=5)
        
        self.details_content_frame = ttk.Frame(data_details_frame)
        self.details_content_frame.pack(fill="both", expand=True)
        
        check_frame = ttk.LabelFrame(data_details_frame, text="Kiểm Tra Tự Động")
        check_frame.pack(fill='x', pady=(5,0))
        check_frame.columnconfigure(1, weight=1)
        
        ttk.Label(check_frame, text="File Status:", style="Small.TLabel").grid(row=0, column=0, sticky='w', padx=(5,2))
        self.file_check_label = ttk.Label(check_frame, textvariable=self.file_check_status_var, style="Small.TLabel")
        self.file_check_label.grid(row=0, column=1, sticky='w')
        
        ttk.Label(check_frame, text="Stitches:", style="Small.TLabel").grid(row=1, column=0, sticky='w', padx=(5,2))
        self.stitches_label = ttk.Label(check_frame, textvariable=self.stitches_status_var, style="Small.TLabel")
        self.stitches_label.grid(row=1, column=1, sticky='w')
        
        ttk.Label(check_frame, text="Màu sắc:", style="Small.TLabel").grid(row=2, column=0, sticky='w', padx=(5,2))
        self.color_status_label = ttk.Label(check_frame, textvariable=self.color_status_var, style="Small.TLabel")
        self.color_status_label.grid(row=2, column=1, sticky='w')

        ttk.Label(check_frame, text="Thêu:", style="Small.TLabel").grid(row=3, column=0, sticky='w', padx=(5,2), pady=(1,2))
        self.embroidery_check_label = ttk.Label(check_frame, textvariable=self.embroidery_check_status_var, style="Small.TLabel", wraplength=160)
        self.embroidery_check_label.grid(row=3, column=1, sticky='w', pady=(1,2))

        marquee_frame = tk.Frame(self, height=20, bg="green")
        marquee_frame.pack(side="bottom", fill="x", pady=(5,0))
        marquee_frame.pack_propagate(False)

        self.marquee_canvas = tk.Canvas(marquee_frame, bg="#2E8B57", highlightthickness=0)
        self.marquee_canvas.pack(fill="both", expand=True)

        self.marquee_text_id = self.marquee_canvas.create_text(
            0, 10, text="", font=("Segoe UI", 8, "bold"), anchor="w"
        )
        self.customize_window = None

        footer_frame = ttk.Frame(self, padding=(5,0,5,5))
        footer_frame.pack(side="bottom", fill="x")
        
        self.btn_prev = ttk.Button(footer_frame, text="◀ Trước", command=self.prev_row)
        self.btn_prev.pack(side="left")
        self.btn_next = ttk.Button(footer_frame, text="Sau ▶", command=self.next_row)
        self.btn_next.pack(side="right")
        
        # Container cho page info
        center_footer = ttk.Frame(footer_frame)
        center_footer.pack(side="top", fill="x", expand=True)
        
        self.page_label = ttk.Label(center_footer, textvariable=self.page_info_var, anchor="center")
        self.page_label.pack(side="left", fill="x", expand=True)
        
        # Đã xóa Clock và Minimize button ở footer theo yêu cầu mới



    def _animate_marquee(self):
        """Marquee 7 màu vui nhộn chạy liên tục"""
        try:
            canvas_width = self.marquee_canvas.winfo_width()
            if canvas_width < 20: 
                self.after(100, self._animate_marquee)
                return

            # Danh sách tin nhắn giải trí
            fun_messages = [
                "🚀 Làm việc hăng say, vận may sẽ đến!",
                "☕ Uống miếng nước, ăn miếng bánh rồi làm tiếp nào!",
                "💪 Cố lên! Sắp xong rồi (chắc thế)!",
                "🎵 Bật nhạc lên và quẩy cùng code!",
                "🌟 Hôm nay là một ngày tuyệt vời để fix bug!",
                "🐢 Chậm mà chắc, sai thì sửa (đừng sai nhiều quá)!",
                "🌈 Cuộc đời vẫn đẹp sao, tình yêu vẫn đẹp sao!",
                "💻 Code không bug là code... chưa chạy!",
                "🐱 Meow meow! Mèo thần tài chúc bạn may mắn!",
                "🎉 Party time! (Just kidding, keep working)"
            ]
            
            # Chọn tin nhắn ngẫu nhiên nếu chưa có hoặc đã chạy hết
            current_text = self.marquee_display_var.get()
            if not current_text or current_text == "..." or (hasattr(self, '_marquee_reset') and self._marquee_reset):
                import random
                new_msg = random.choice(fun_messages)
                self.marquee_display_var.set(new_msg)
                current_text = new_msg
                self._marquee_reset = False

            # Hiệu ứng 7 màu cầu vồng
            rainbow_colors = ['#FF0000', '#FF7F00', '#FFFF00', '#00FF00', '#0000FF', '#4B0082', '#9400D3']
            # Lấy màu dựa trên thời gian để tạo hiệu ứng nhấp nháy/chạy màu
            color_index = int(time.time() * 5) % len(rainbow_colors)
            current_color = rainbow_colors[color_index]

            if hasattr(self, '_last_marquee_text') and self._last_marquee_text == current_text:
                # Text không đổi, chỉ di chuyển
                x1, y1, x2, y2 = self.marquee_canvas.bbox(self.marquee_text_id)
                if x1 is not None and x2 is not None:
                    text_width = x2 - x1
                    new_x = x1 - 2  # Tốc độ di chuyển
                    if new_x + text_width < 0:
                        new_x = canvas_width
                        self._marquee_reset = True # Đánh dấu để đổi tin nhắn mới
                    self.marquee_canvas.move(self.marquee_text_id, new_x - x1, 0)
                    self.marquee_canvas.itemconfig(self.marquee_text_id, fill=current_color) # Update màu
            else:
                # Text thay đổi, reset vị trí
                self.marquee_canvas.itemconfig(self.marquee_text_id, text=current_text, fill=current_color)
                self.marquee_canvas.coords(self.marquee_text_id, canvas_width, 10)
                self._last_marquee_text = current_text
            
            self.after(30, self._animate_marquee) # Tăng tốc độ update để màu mượt hơn
        except Exception:
            pass
            
    def _update_clock(self):
        # Đã bỏ đồng hồ theo yêu cầu
        pass
    # ==============================================================================
    # --- HELPER METHODS: UI Updates & Task Management (Tối ưu) ---
    # ==============================================================================
    
    def _safe_ui_update(self, func, *args, **kwargs):
        """Helper method để update UI từ thread một cách an toàn"""
        if self.winfo_exists():
            self.after(0, lambda: func(*args, **kwargs) if self.winfo_exists() else None)
    
    def start_task(self, task_name, worker_function, *args, **kwargs):
        """Tối ưu: Quản lý task với thread pool và error handling"""
        if task_name in self.running_tasks:
            self._safe_ui_update(self.show_success_message, "Thông báo", "Một tác vụ khác đang chạy, vui lòng đợi.")
            return

        def task_wrapper():
            self.running_tasks.add(task_name)
            try:
                worker_function(*args, **kwargs)
            except Exception as e:
                # Error handling tự động
                error_msg = f"Lỗi trong tác vụ '{task_name}': {e}"
                print(error_msg)
                self._safe_ui_update(self.show_error_message, "Lỗi", error_msg)
            finally:
                self.running_tasks.discard(task_name)
        
        threading.Thread(target=task_wrapper, daemon=True).start()

    def _execute_screenshot_task(self):
        """Tối ưu: Chụp ảnh với error handling tốt hơn"""
        try:
            row = self.df.iloc[self.current_row_index]
            item_id = str(row.get('Item ID', ''))
            po_value = str(row.get('PO', ''))
            output_folder, _ = self.prepare_paths_for_current_row()
            
            # Xử lý color suffix
            color_suffix = ""
            if self.add_color_var.get():
                pdf_path = self._find_pdf_for_item_id(output_folder, item_id)
                if pdf_path:
                    color_suffix = self._extract_colors_from_pdf(pdf_path, po_value)
            
            # Update filename
            self._safe_ui_update(self.update_final_filename, color_suffix)
            time.sleep(0.1)
            screenshot_filename = self.final_filename_var.get()

            if not screenshot_filename:
                self._safe_ui_update(self.show_error_message, "Lỗi", "Không thể tạo tên file để lưu ảnh.")
                return
            
            # Chụp ảnh
            screenshot_path = os.path.join(output_folder, screenshot_filename)
            auto.take_app_screenshot("Ultimate Special Edition", screenshot_path)
            
            self._safe_ui_update(self.show_success_message, "Thành Công", "Đã chụp và lưu ảnh thành công.")

        except Exception as e:
            print(f"Lỗi Chụp Ảnh: {e}")
            self._safe_ui_update(self.show_error_message, "Lỗi Chụp Ảnh", str(e))

    def take_screenshot_command(self):
        self.start_task("screenshot", self._execute_screenshot_task)
    
    def _execute_zip_task(self):
        """Tối ưu: Nén thư mục với error handling"""
        try:
            folder_to_zip, _ = self.prepare_paths_for_current_row(create_dirs=False)
            if not os.path.isdir(folder_to_zip):
                self._safe_ui_update(self.show_error_message, "Lỗi", "Chưa có thư mục PO để nén.")
                return
            
            po_name = os.path.basename(folder_to_zip)
            zip_path = os.path.join(os.path.dirname(folder_to_zip), f"{po_name}.zip")
            
            # Nén thư mục
            with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
                for root, dirs, files in os.walk(folder_to_zip):
                    for file in files:
                        file_path = os.path.join(root, file)
                        arcname = os.path.relpath(file_path, folder_to_zip)
                        zf.write(file_path, arcname)
            
            # Copy PO base name to clipboard
            po_base_copy = re.sub(r'-\d+$', '', po_name)
            self._safe_ui_update(self.copy_to_clipboard, po_base_copy)
            self._safe_ui_update(self.show_success_message, "Thành công", f"Đã nén thư mục {po_name} thành công.")

        except Exception as e:
            self._safe_ui_update(self.show_error_message, "Lỗi", f"Không thể nén thư mục: {e}")

    def zip_current_po_folder(self):
        self.start_task("zip", self._execute_zip_task)

    def _execute_create_po_task(self):
        """Tối ưu: Tạo thư mục PO với error handling"""
        try:
            folder_path, _ = self.prepare_paths_for_current_row()
            self._safe_ui_update(self.perform_checks)
        except Exception as e:
            self._safe_ui_update(self.show_error_message, "Lỗi", f"Không thể tạo thư mục: {e}")

    def create_po_folder_only(self):
        self.start_task("create_po", self._execute_create_po_task)

    def on_closing(self):
        self.stop_monitoring.set()
        if self.monitoring_thread and self.monitoring_thread.is_alive():
            self.monitoring_thread.join()
        self.save_settings()
        self.close_all_previews()
        self.destroy()

    def _execute_task(self):
        """Tối ưu: Chạy tác vụ với error handling"""
        try:
            selected_tasks = [task for task, var in self.task_vars.items() if var.get()]
            if not selected_tasks:
                self._safe_ui_update(self.show_error_message, "Lỗi", "Vui lòng chọn một tác vụ để chạy.")
                return
            
            output_folder, _ = self.prepare_paths_for_current_row()
            filename_base = self.get_current_filename_base()
            exe_file_name = resource_path("1.exe")
            
            if not os.path.exists(exe_file_name):
                self._safe_ui_update(self.show_error_message, "Lỗi", "Không tìm thấy file thực thi '1.exe'.")
                return
            
            # Chạy các tác vụ đã chọn
            for task in selected_tasks:
                subprocess.run(
                    [exe_file_name, task, filename_base, output_folder], 
                    check=True, 
                    creationflags=subprocess.CREATE_NO_WINDOW
                )
        except Exception as e:
            self._safe_ui_update(self.show_error_message, "Lỗi", f"Có lỗi xảy ra khi chạy tác vụ:\n{e}")
    
    def process_row_logic(self):
        self.start_task("process", self._execute_task)

    def _execute_update_filename_task(self):
        try:
            row = self.df.iloc[self.current_row_index]
            item_id = str(row.get('Item ID', ''))
            po_value = str(row.get('PO', ''))
            output_folder, _ = self.prepare_paths_for_current_row(create_dirs=False)
            if not os.path.isdir(output_folder):
                self._safe_ui_update(self.show_error_message, "Lỗi", f"Thư mục PO không tồn tại:\n{output_folder}")
                return
            
            new_filename = ""
            base_name_with_task = self.get_current_filename_base()

            if self.add_color_var.get():
                base_image_path = self._find_png_for_item_id(output_folder, item_id, require_color=False)
                if not base_image_path:
                    self._safe_ui_update(self.show_error_message, "Cảnh báo", f"Không tìm thấy ảnh gốc (không màu).")
                    return
                pdf_path = self._find_pdf_for_item_id(output_folder, item_id)
                if not pdf_path:
                    self._safe_ui_update(self.show_error_message, "Cảnh báo", f"Không tìm thấy file PDF.")
                    return
                color_suffix = self._extract_colors_from_pdf(pdf_path, po_value)
                new_filename = os.path.basename(base_image_path).replace('.png', f'{color_suffix}.png')
                new_image_path = os.path.join(output_folder, new_filename)
                os.rename(base_image_path, new_image_path)
            else:
                colored_image_path = self._find_png_for_item_id(output_folder, item_id, require_color=True)
                if not colored_image_path:
                    self._safe_ui_update(self.show_error_message, "Cảnh báo", f"Không tìm thấy ảnh có màu để xóa.")
                    return
                old_filename = os.path.basename(colored_image_path)
                new_filename = re.sub(r'\+[0-9+]+(\.png)$', r'\1', old_filename, flags=re.IGNORECASE)
                new_image_path = os.path.join(output_folder, new_filename)
                os.rename(colored_image_path, new_image_path)
            
            if new_filename:
                self._safe_ui_update(self.final_filename_var.set, new_filename)
            self._safe_ui_update(self.perform_checks)
        except Exception as e:
            self._safe_ui_update(self.show_error_message, "Lỗi", f"Lỗi khi cập nhật tên file: {e}")

    def update_filename_from_pdf_button_command(self):
        self.start_task("update_filename", self._execute_update_filename_task)
        
    def _execute_download_artwork(self):
        try:
            if self.df is None or not (0 <= self.current_row_index < len(self.df)):
                self._safe_ui_update(self.show_error_message, "Lỗi", "Chưa có dữ liệu để tải ảnh.")
                return

            row = self.df.iloc[self.current_row_index]
            image_url = str(row.get('Artwork Front', ''))
            if not image_url.startswith('http'):
                self._safe_ui_update(self.show_error_message, "Lỗi", "Link ảnh artwork không hợp lệ.")
                return

            filename = self.final_filename_var.get()
            if not filename:
                self._safe_ui_update(self.show_error_message, "Lỗi", "Không thể xác định tên file để lưu.")
                return

            if not filename.lower().endswith(('.png', '.jpg', '.jpeg')):
                base, _ = os.path.splitext(filename)
                filename = base + ".png"

            desktop_path = os.path.join(os.path.expanduser('~'), 'Desktop')
            save_path = os.path.join(desktop_path, filename)

            response = requests.get(image_url, stream=True, timeout=20)
            response.raise_for_status()

            with open(save_path, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)

        except requests.exceptions.RequestException as e:
            self._safe_ui_update(self.show_error_message, "Lỗi Mạng", f"Không thể tải ảnh: {e}")
        except Exception as e:
            self._safe_ui_update(self.show_error_message, "Lỗi", f"Không thể tải ảnh: {e}")

    def download_artwork_image(self):
        self.start_task("download", self._execute_download_artwork)

    def _execute_download_all_artworks(self):
        """Tối ưu: Tải tất cả ảnh với tên file PO_Item ID"""
        try:
            if self.df is None:
                self._safe_ui_update(self.show_error_message, "Lỗi", "Chưa có dữ liệu để tải ảnh.")
                return

            desktop_path = os.path.join(os.path.expanduser('~'), 'Desktop')
            downloaded_count = 0
            failed_count = 0
            today_folder = os.path.join(desktop_path, datetime.now().strftime('%Y-%m-%d'))
            os.makedirs(today_folder, exist_ok=True)
            
            # Tạo thư mục IMG trong thư mục ngày hôm nay
            img_folder = os.path.join(today_folder, "IMG")
            os.makedirs(img_folder, exist_ok=True)

            # Tìm cột Artwork Front (có thể có tên khác)
            artwork_col = None
            for col in self.df.columns:
                if 'artwork' in str(col).lower() or 'print side' in str(col).lower():
                    artwork_col = col
                    break
            
            if not artwork_col:
                # Fallback về Artwork Front
                artwork_col = 'Artwork Front' if 'Artwork Front' in self.df.columns else None
                if not artwork_col:
                    self._safe_ui_update(self.show_error_message, "Lỗi", "Không tìm thấy cột chứa link ảnh (Artwork Front).")
                    return

            # Tải tất cả ảnh
            for index, row in self.df.iterrows():
                try:
                    image_url = str(row.get(artwork_col, '')).strip()
                    po_value = str(row.get('PO', '')).strip()
                    item_id = str(row.get('Item ID', '')).strip()

                    if not image_url.startswith('http'):
                        continue
                    
                    if not po_value or not item_id:
                        failed_count += 1
                        continue

                    # Tên file: PO_Item ID
                    filename = f"{po_value}_{item_id}.png"
                    save_path = os.path.join(img_folder, filename)
                    
                    # Bỏ qua nếu file đã tồn tại
                    if os.path.exists(save_path):
                        continue

                    response = requests.get(image_url, stream=True, timeout=20)
                    response.raise_for_status()

                    with open(save_path, 'wb') as f:
                        for chunk in response.iter_content(chunk_size=8192):
                            f.write(chunk)

                    downloaded_count += 1
                except Exception as e:
                    failed_count += 1
                    print(f"Lỗi tải ảnh cho dòng {index}: {e}")
                    continue

            msg = f"Đã tải {downloaded_count} ảnh về Desktop/{datetime.now().strftime('%Y-%m-%d')}/IMG"
            if failed_count > 0:
                msg += f"\n({failed_count} ảnh lỗi/bỏ qua)"
            self._safe_ui_update(self.show_success_message, "Thành công", msg)

        except Exception as e:
            self._safe_ui_update(self.show_error_message, "Lỗi", f"Không thể tải ảnh: {e}")

    def download_all_artworks(self):
        self.start_task("download_all", self._execute_download_all_artworks)

    # ==============================================================================
    # --- HELPER METHODS: UI Updates & Notifications (Tối ưu) ---
    # ==============================================================================
    
    def _get_current_filename_context(self):
        """Tối ưu: Lấy thông tin file hiện tại để thêm vào message"""
        if self.df is not None and self.current_row_index != -1:
            current_filename = self.final_filename_var.get()
            if current_filename:
                return f"\n\nFile: {current_filename}"
        return ""
    
    def show_error_message(self, title, message):
        """Hiển thị error message dạng toast 1 giây"""
        full_message = message + self._get_current_filename_context()
        ToastNotification(self, title, full_message, duration=1000, notification_type="error")
    
    def show_success_message(self, title, message):
        """Tối ưu: Hiển thị thông báo thành công với cooldown và toast notification"""
        notification_key = f"{title}|{message}"
        current_time = time.time()
        
        # Kiểm tra cooldown
        if notification_key in self._last_notification_time:
            if current_time - self._last_notification_time[notification_key] < self._notification_cooldown:
                return  # Bỏ qua nếu chưa đủ thời gian
        
        self._last_notification_time[notification_key] = current_time
        
        # Đóng toast cũ nếu có
        if self.active_toast and self.active_toast.toast.winfo_exists():
            self.active_toast.toast.destroy()

        # Thêm context file nếu có
        full_message = message
        filename_context = self._get_current_filename_context().replace("\n\n", "\n")
        if filename_context:
            full_message += filename_context
        
        # Hiển thị toast notification mới
        self.active_toast = ToastNotification(self, title, full_message, duration=1000, notification_type="success")

    def _sanitize_customize_value(self, value):
        if value is None: return ""
        if isinstance(value, float) and pd.isna(value): return ""
        clean_value = re.sub(r'https?://\S+', '', str(value))
        return clean_value.strip()

    def _collect_customize_values(self):
        if self.df is None or not (0 <= self.current_row_index < len(self.df)):
            return []
        row = self.df.iloc[self.current_row_index]
        data = []
        for i in range(1, 21):
            column_name = f"Customize {i}"
            raw_value = row.get(column_name, "")
            if isinstance(raw_value, float) and pd.isna(raw_value):
                continue
            raw_text = str(raw_value).strip()
            if not raw_text:
                continue
            lowered = raw_text.lower()
            if "http://" in lowered or "https://" in lowered:
                continue
            sanitized = self._sanitize_customize_value(raw_value)
            if sanitized:
                data.append((column_name, sanitized))
        return data

    def update_customize_table(self):
        if not self.customize_window or not self.customize_window.winfo_exists():
            return
        if not self.customize_rows_container:
            return
        palette = get_window_theme(self.settings_data["customize_panel"].get("theme", "dark"))
        for child in self.customize_rows_container.winfo_children():
            child.destroy()
        self.customize_row_widgets = []
        customize_data = self._collect_customize_values()
        if not customize_data:
            empty_label = tk.Label(
                self.customize_rows_container,
                text="Không có dữ liệu để hiển thị.",
                bg=palette["surface"],
                fg=palette["muted"],
                font=("Segoe UI", 9, "italic")
            )
            empty_label.pack(fill="x", pady=12, padx=8)
            self.customize_row_widgets.append({"frame": self.customize_rows_container, "label": empty_label,
                                               "entry": None, "copy_btn": None, "var": None})
            return
        for field, value in customize_data:
            row_frame = tk.Frame(self.customize_rows_container, bg=palette["surface"])
            row_frame.pack(fill="x", pady=2, padx=4)
            label = tk.Label(
                row_frame,
                text=f"{field}:",
                width=12,
                anchor="w",
                bg=palette["surface"],
                fg=palette["fg"],
                font=("Segoe UI", 9, "bold")
            )
            label.pack(side="left")
            value_var = tk.StringVar(value=value)
            entry = tk.Entry(
                row_frame,
                textvariable=value_var,
                relief="flat",
                bd=0,
                state="readonly",
                font=("Segoe UI", 9),
                readonlybackground=palette["entry_bg"],
                fg=palette["entry_fg"],
                highlightthickness=0,
                insertbackground=palette["entry_fg"]
            )
            entry.pack(side="left", fill="x", expand=True, padx=(4, 4))
            entry.bind("<Control-a>", lambda e, widget=entry: self._select_all_in_entry(widget))
            entry.bind("<Button-1>", lambda e, widget=entry: widget.focus_force())
            copy_btn = tk.Button(
                row_frame,
                text="⧉",
                command=lambda text=value: self.copy_to_clipboard(text),
                relief="flat",
                bg=palette["surface"],
                fg=palette["fg"],
                width=2,
                cursor="hand2",
                bd=0
            )
            copy_btn.pack(side="right", padx=(2, 0))
            self.customize_row_widgets.append(
                {"frame": row_frame, "label": label, "entry": entry, "copy_btn": copy_btn, "var": value_var}
            )

    def _select_all_in_entry(self, entry_widget):
        try:
            entry_widget.selection_range(0, tk.END)
        except Exception:
            pass
        return "break"

    def toggle_customize_panel(self):
        current = self.settings_data["customize_panel"].get("enabled", False)
        new_state = not current
        self.settings_data["customize_panel"]["enabled"] = new_state
        if new_state:
            self.open_customize_window(auto=False)
        else:
            self._close_customize_window(persist_state=True)
        self._refresh_toggle_buttons()
        self._schedule_settings_save()

    def show_customize_table(self):
        self.toggle_customize_panel()

    def _ensure_customize_panel(self):
        if self.settings_data["customize_panel"].get("enabled"):
            self.open_customize_window(auto=True)

    def open_customize_window(self, auto=False):
        if self.df is None or not len(self.df):
            if not auto:
                self.show_error_message("Thông báo", "Chưa có dữ liệu để hiển thị.")
                self.settings_data["customize_panel"]["enabled"] = False
                self._refresh_toggle_buttons()
                self._schedule_settings_save()
            return
        if self.customize_window and self.customize_window.winfo_exists():
            self.customize_window.lift()
            self.customize_window.focus_force()
            self.update_customize_table()
            return
        theme_name = self.settings_data["customize_panel"].get("theme", "dark")
        palette = get_window_theme(theme_name)
        self.customize_window = tk.Toplevel(self)
        self.customize_window.overrideredirect(True)
        self.customize_window.attributes("-topmost", False)
        self.customize_window.minsize(360, 260)
        geometry = self.settings_data["customize_panel"].get("geometry") or "300x700+1050+50"
        try:
            self.customize_window.geometry(geometry)
        except Exception:
            self.customize_window.geometry("300x700+1050+50")
        self.customize_window.configure(bg=palette["surface"], highlightthickness=0, bd=0)
        self.customize_window.protocol("WM_DELETE_WINDOW", self._on_customize_close_requested)
        self.customize_window.bind("<Configure>", self._on_customize_window_configure)
        
        self.customize_container = tk.Frame(self.customize_window, bg=palette["surface"], bd=0, highlightthickness=0)
        self.customize_container.pack(fill="both", expand=True)
        
        self.customize_header = tk.Frame(self.customize_container, bg=palette["title_bg"], height=34)
        self.customize_header.pack(fill="x")
        self.customize_header.pack_propagate(False)
        
        self.customize_title_label = tk.Label(
            self.customize_header,
            text="Customize 1 → 20",
            fg=palette["title_fg"],
            bg=palette["title_bg"],
            font=("Segoe UI", 10, "bold")
        )
        self.customize_title_label.pack(side="left", padx=10)
        
        # Nút Pin ở góc trái (sau title)
        self.customize_pin_btn = tk.Button(
            self.customize_header,
            text="📌",
            command=self._reset_customize_position,
            bg=palette["button_bg"],
            fg=palette["button_fg"],
            relief="flat",
            width=2,
            cursor="hand2",
            bd=0,
            font=("Segoe UI", 8)
        )
        self.customize_pin_btn.pack(side="left", padx=(5, 0), pady=4)
        
        self.customize_theme_btn = tk.Button(
            self.customize_header,
            text=self._theme_icon(theme_name),
            command=self._toggle_customize_theme,
            bg=palette["button_bg"],
            fg=palette["button_fg"],
            relief="flat",
            width=3,
            cursor="hand2",
            bd=0
        )
        self.customize_theme_btn.pack(side="right", padx=(0, 4), pady=4)
        
        self.customize_close_btn = tk.Button(
            self.customize_header,
            text="✕",
            command=self._on_customize_close_requested,
            bg=palette["button_bg"],
            fg=palette["button_fg"],
            relief="flat",
            width=3,
            cursor="hand2",
            bd=0
        )
        self.customize_close_btn.pack(side="right", padx=(0, 4), pady=4)
        
        for widget in (self.customize_header, self.customize_title_label):
            widget.bind("<ButtonPress-1>", self._start_customize_drag)
            widget.bind("<B1-Motion>", self._perform_customize_drag)
        
        self.customize_content = tk.Frame(self.customize_container, bg=palette["bg"])
        self.customize_content.pack(fill="both", expand=True, padx=6, pady=(0, 6))
        
        self.customize_canvas = tk.Canvas(
            self.customize_content,
            bg=palette["surface"],
            highlightthickness=0,
            bd=0
        )
        self.customize_canvas.pack(side="left", fill="both", expand=True)
        self.customize_canvas.bind("<MouseWheel>", self._customize_mousewheel)
        self.customize_canvas.bind("<Button-4>", self._customize_mousewheel)
        self.customize_canvas.bind("<Button-5>", self._customize_mousewheel)
        
        scrollbar = ttk.Scrollbar(self.customize_content, orient="vertical", command=self.customize_canvas.yview)
        scrollbar.pack(side="right", fill="y")
        self.customize_canvas.configure(yscrollcommand=scrollbar.set)
        
        self.customize_rows_container = tk.Frame(self.customize_canvas, bg=palette["surface"])
        self.customize_canvas.create_window((0, 0), window=self.customize_rows_container, anchor="nw")
        self.customize_rows_container.bind(
            "<Configure>",
            lambda e: self.customize_canvas.configure(scrollregion=self.customize_canvas.bbox("all"))
        )
        
        # Resize handles - 4 góc và 4 cạnh
        handle_size = 8
        handle_bg = palette["surface"]
        
        # Góc dưới phải (SE) - resize cả 2 chiều
        self.customize_size_handle_se = tk.Frame(
            self.customize_container,
            bg=handle_bg,
            cursor="size_nw_se",
            width=handle_size,
            height=handle_size
        )
        self.customize_size_handle_se.place(relx=1.0, rely=1.0, anchor="se", x=0, y=0)
        self.customize_size_handle_se.bind("<ButtonPress-1>", lambda e: self._start_customize_resize(e, "se"))
        self.customize_size_handle_se.bind("<B1-Motion>", lambda e: self._perform_customize_resize(e, "se"))
        self.customize_size_handle_se.bind("<ButtonRelease-1>", self._end_customize_resize)
        
        # Cạnh dưới (S) - resize chiều cao
        self.customize_size_handle_s = tk.Frame(
            self.customize_container,
            bg=handle_bg,
            cursor="sb_v_double_arrow",
            width=100,
            height=handle_size
        )
        self.customize_size_handle_s.place(relx=0.5, rely=1.0, anchor="s", y=0)
        self.customize_size_handle_s.bind("<ButtonPress-1>", lambda e: self._start_customize_resize(e, "s"))
        self.customize_size_handle_s.bind("<B1-Motion>", lambda e: self._perform_customize_resize(e, "s"))
        self.customize_size_handle_s.bind("<ButtonRelease-1>", self._end_customize_resize)
        
        # Cạnh phải (E) - resize chiều rộng
        self.customize_size_handle_e = tk.Frame(
            self.customize_container,
            bg=handle_bg,
            cursor="sb_h_double_arrow",
            width=handle_size,
            height=100
        )
        self.customize_size_handle_e.place(relx=1.0, rely=0.5, anchor="e", x=0)
        self.customize_size_handle_e.bind("<ButtonPress-1>", lambda e: self._start_customize_resize(e, "e"))
        self.customize_size_handle_e.bind("<B1-Motion>", lambda e: self._perform_customize_resize(e, "e"))
        self.customize_size_handle_e.bind("<ButtonRelease-1>", self._end_customize_resize)
        
        # Góc dưới trái (SW) - resize cả 2 chiều
        self.customize_size_handle_sw = tk.Frame(
            self.customize_container,
            bg=handle_bg,
            cursor="size_ne_sw",
            width=handle_size,
            height=handle_size
        )
        self.customize_size_handle_sw.place(relx=0.0, rely=1.0, anchor="sw", x=0, y=0)
        self.customize_size_handle_sw.bind("<ButtonPress-1>", lambda e: self._start_customize_resize(e, "sw"))
        self.customize_size_handle_sw.bind("<B1-Motion>", lambda e: self._perform_customize_resize(e, "sw"))
        self.customize_size_handle_sw.bind("<ButtonRelease-1>", self._end_customize_resize)
        
        # Góc trên phải (NE) - resize cả 2 chiều
        self.customize_size_handle_ne = tk.Frame(
            self.customize_container,
            bg=handle_bg,
            cursor="size_nw_se",
            width=handle_size,
            height=handle_size
        )
        self.customize_size_handle_ne.place(relx=1.0, rely=0.0, anchor="ne", x=0, y=0)
        self.customize_size_handle_ne.bind("<ButtonPress-1>", lambda e: self._start_customize_resize(e, "ne"))
        self.customize_size_handle_ne.bind("<B1-Motion>", lambda e: self._perform_customize_resize(e, "ne"))
        self.customize_size_handle_ne.bind("<ButtonRelease-1>", self._end_customize_resize)
        
        self.update_customize_table()
        self._apply_customize_theme()

    def _theme_icon(self, theme_name: str) -> str:
        return "🌙" if theme_name == "light" else "☀"

    def _customize_mousewheel(self, event):
        if not self.customize_canvas:
            return
        delta = 0
        if hasattr(event, "delta") and event.delta:
            delta = int(-1 * (event.delta / 120))
        elif event.num == 4:
            delta = -1
        elif event.num == 5:
            delta = 1
        if delta:
            self.customize_canvas.yview_scroll(delta, "units")

    def _start_customize_drag(self, event):
        if not self.customize_window:
            return
        self._customize_drag_offset = (event.x_root - self.customize_window.winfo_x(),
                                       event.y_root - self.customize_window.winfo_y())

    def _perform_customize_drag(self, event):
        if not self.customize_window:
            return
        new_x = event.x_root - self._customize_drag_offset[0]
        new_y = event.y_root - self._customize_drag_offset[1]
        self.customize_window.geometry(f"+{new_x}+{new_y}")

    def _start_customize_resize(self, event, direction="se"):
        if not self.customize_window:
            return
        self._customize_resize_start = (
            event.x_root,
            event.y_root,
            self.customize_window.winfo_x(),
            self.customize_window.winfo_y(),
            self.customize_window.winfo_width(),
            self.customize_window.winfo_height(),
            direction
        )

    def _perform_customize_resize(self, event, direction="se"):
        if not self.customize_window or not self._customize_resize_start:
            return
        start_x_root, start_y_root, start_x, start_y, start_w, start_h, resize_dir = self._customize_resize_start
        dx = event.x_root - start_x_root
        dy = event.y_root - start_y_root
        
        new_w = start_w
        new_h = start_h
        new_x = start_x
        new_y = start_y
        
        if resize_dir == "se":  # Góc dưới phải
            new_w = max(360, start_w + dx)
            new_h = max(240, start_h + dy)
        elif resize_dir == "s":  # Cạnh dưới
            new_h = max(240, start_h + dy)
        elif resize_dir == "e":  # Cạnh phải
            new_w = max(360, start_w + dx)
        elif resize_dir == "sw":  # Góc dưới trái
            new_w = max(360, start_w - dx)
            new_h = max(240, start_h + dy)
            new_x = start_x + dx
        elif resize_dir == "ne":  # Góc trên phải
            new_w = max(360, start_w + dx)
            new_h = max(240, start_h - dy)
            new_y = start_y + dy
        
        self.customize_window.geometry(f"{int(new_w)}x{int(new_h)}+{int(new_x)}+{int(new_y)}")

    def _end_customize_resize(self, _event):
        self._customize_resize_start = None

    def _apply_customize_theme(self):
        if not self.customize_window or not self.customize_window.winfo_exists():
            return
        theme_name = self.settings_data["customize_panel"].get("theme", "dark")
        palette = get_window_theme(theme_name)
        self.customize_window.configure(bg=palette["surface"], highlightthickness=0, bd=0)
        if self.customize_container:
            self.customize_container.config(bg=palette["surface"], bd=0, highlightthickness=0)
        if self.customize_header:
            self.customize_header.config(bg=palette["title_bg"])
        if self.customize_title_label:
            self.customize_title_label.config(bg=palette["title_bg"], fg=palette["title_fg"])
        if self.customize_theme_btn:
            self.customize_theme_btn.config(
                bg=palette["button_bg"],
                fg=palette["button_fg"],
                text=self._theme_icon(theme_name),
                activebackground=palette["button_bg"],
                activeforeground=palette["button_fg"]
            )
        if self.customize_close_btn:
            self.customize_close_btn.config(
                bg=palette["button_bg"],
                fg=palette["button_fg"],
                activebackground="#e81123",
                activeforeground="#ffffff"
            )
        if self.customize_content:
            self.customize_content.config(bg=palette["bg"])
        if self.customize_canvas:
            self.customize_canvas.config(bg=palette["surface"])
        if self.customize_rows_container:
            self.customize_rows_container.config(bg=palette["surface"])
        handle_bg = palette["surface"]
        if hasattr(self, "customize_size_handle_se") and self.customize_size_handle_se:
            self.customize_size_handle_se.config(bg=handle_bg)
        if hasattr(self, "customize_size_handle_s") and self.customize_size_handle_s:
            self.customize_size_handle_s.config(bg=handle_bg)
        if hasattr(self, "customize_size_handle_e") and self.customize_size_handle_e:
            self.customize_size_handle_e.config(bg=handle_bg)
        if hasattr(self, "customize_size_handle_sw") and self.customize_size_handle_sw:
            self.customize_size_handle_sw.config(bg=handle_bg)
        if hasattr(self, "customize_size_handle_ne") and self.customize_size_handle_ne:
            self.customize_size_handle_ne.config(bg=handle_bg)
        for row in self.customize_row_widgets:
            frame = row.get("frame")
            label = row.get("label")
            entry = row.get("entry")
            copy_btn = row.get("copy_btn")
            if frame and frame is not self.customize_rows_container:
                frame.config(bg=palette["surface"])
            if label:
                label.config(bg=palette["surface"], fg=palette["fg"])
            if entry:
                entry.config(
                    readonlybackground=palette["entry_bg"],
                    fg=palette["entry_fg"],
                    insertbackground=palette["entry_fg"]
                )
            if copy_btn:
                copy_btn.config(bg=palette["surface"], fg=palette["fg"])

    def _refresh_toggle_buttons(self):
        if hasattr(self, "btn_show_customize_table"):
            state = self.settings_data["customize_panel"].get("enabled", False)
            self.btn_show_customize_table.config(text="Bảng●" if state else "Bảng○")
        if hasattr(self, "btn_preview_artwork"):
            viewer_state = self.settings_data["artwork_viewer"].get("enabled", False)
            self.btn_preview_artwork.config(text="Xem●" if viewer_state else "Xem○")
    
    def _reset_customize_position(self):
        """Reset customize panel về vị trí mặc định"""
        try:
            if self.customize_window and self.customize_window.winfo_exists():
                self.customize_window.geometry("300x700+1050+50")
                self.settings_data["customize_panel"]["geometry"] = "300x700+1050+50"
                self._schedule_settings_save()
        except Exception as e:
            print(f"Lỗi reset customize position: {e}")
    
    def _reset_main_position(self):
        """Reset main tool về vị trí mặc định (bottom left)"""
        try:
            width, height = 350, 580
            y_pos = self.winfo_screenheight() - height - 80
            x_pos = -8
            self.geometry(f"{width}x{height}+{x_pos}+{y_pos}")
        except Exception as e:
            print(f"Lỗi reset main position: {e}")

    def _toggle_customize_theme(self):
        current = self.settings_data["customize_panel"].get("theme", "dark")
        self.settings_data["customize_panel"]["theme"] = "light" if current == "dark" else "dark"
        self._apply_customize_theme()
        self._schedule_settings_save()

    def _on_customize_close_requested(self):
        self._close_customize_window(persist_state=True)

    def _close_customize_window(self, persist_state=True):
        if self.customize_window and self.customize_window.winfo_exists():
            self.customize_window.destroy()
        self.customize_window = None
        self.customize_canvas = None
        self.customize_rows_container = None
        self.customize_theme_btn = None
        self.customize_close_btn = None
        self.customize_header = None
        self.customize_title_label = None
        self.customize_content = None
        self.customize_size_handle = None
        self.customize_row_widgets = []
        if persist_state:
            self.settings_data["customize_panel"]["enabled"] = False
            self._refresh_toggle_buttons()
            self._schedule_settings_save()

    def _on_customize_window_configure(self, event):
        if not self.customize_window or event.widget is not self.customize_window:
            return
        self.settings_data["customize_panel"]["geometry"] = self.customize_window.geometry()
        self._schedule_settings_save()
        self.update_customize_table()

    def create_today_folder(self):
        try:
            today_str = datetime.now().strftime('%Y-%m-%d')
            today_folder_path = os.path.join(os.path.expanduser('~'), 'Desktop', today_str)
            if not os.path.exists(today_folder_path):
                os.makedirs(today_folder_path)
        except Exception as e:
            print(f"Không thể tự động tạo thư mục ngày hôm nay: {e}")

    def update_window_title(self):
        vietnamese_days = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ Nhật"]
        while True:
            try:
                if self.winfo_exists():
                    now = datetime.now()
                    day_of_week = vietnamese_days[now.weekday()]
                    title_str = f"{day_of_week} | {now.day:02d}/{now.month:02d}/{now.year} | {now.hour:02d}:{now.minute:02d}"
                    self.title(title_str)
            except tk.TclError:
                break
            time.sleep(1)
    
    def _extract_colors_from_pdf(self, pdf_path, po_value):
        if not pdf_path or not os.path.exists(pdf_path): return ""
        palette, _, _ = self.get_palette_info(po_value.upper())
        if not palette: return ""
        try:
            with fitz.open(pdf_path) as doc:
                text = "".join(page.get_text("text") for page in doc)
            sequence_block = text
            start_index = text.lower().rfind("stop sequence:")
            if start_index != -1:
                sequence_block = text[start_index:]
            pdf_layers_raw = re.findall(r'^\s*(\d+)\.\s+(\d{1,4})\s+([A-Za-z/].*)', sequence_block, re.MULTILINE)
            codes_only = [item[1] for item in pdf_layers_raw]
            
            ordered_valid_codes = []
            
            for code in codes_only:
                processed_code = self.COLOR_ALIASES.get(code, code)
                if processed_code in palette:
                    ordered_valid_codes.append(processed_code)

            if ordered_valid_codes:
                return "+" + "+".join(ordered_valid_codes)
            return ""
        except Exception as e:
            print(f"Lỗi khi trích xuất màu từ PDF: {e}")
            return ""
            
    def check_pdf_layers_and_colors(self):
        """Tối ưu kiểm tra PDF layers và colors với cache"""
        self.layer_count_var.set("(...)")
        self.color_status_var.set("...")
        self.color_status_label.config(style="Small.TLabel")
        try:
            row = self.df.iloc[self.current_row_index]
            item_id, po_value = str(row.get('Item ID', '')), str(row.get('PO', ''))
            folder_path, _ = self.prepare_paths_for_current_row(create_dirs=False)
            pdf_path = self._find_pdf_for_item_id(folder_path, item_id)
            if not pdf_path:
                self.layer_count_var.set("(No PDF)")
                self.color_status_var.set("Thiếu file PDF")
                self.color_status_label.config(style="Small.Error.TLabel")
                return
            palette, limit, name = self.get_palette_info(po_value.upper())
            if not palette:
                self.color_status_var.set(f"Không rõ loại PO ({name})")
                self.color_status_label.config(style="Small.Error.TLabel")
                return
            
            # Cache PDF text (tối ưu)
            try:
                pdf_mtime = os.path.getmtime(pdf_path) if os.path.exists(pdf_path) else 0
            except Exception:
                pdf_mtime = 0
            
            pdf_text_cache_key = f"pdf_text_full|{pdf_path}|{pdf_mtime}"
            current_time = time.time()
            
            if pdf_text_cache_key in self._pdf_cache:
                cache_time = self._pdf_cache_time.get(pdf_text_cache_key, 0)
                if current_time - cache_time < self._pdf_cache_timeout:
                    text = self._pdf_cache[pdf_text_cache_key]
                else:
                    # Cache hết hạn, đọc lại
                    with fitz.open(pdf_path) as doc:
                        text = "".join(page.get_text("text") for page in doc)
                    self._pdf_cache[pdf_text_cache_key] = text
                    self._pdf_cache_time[pdf_text_cache_key] = current_time
            else:
                # Chưa có cache, đọc PDF
                with fitz.open(pdf_path) as doc:
                    text = "".join(page.get_text("text") for page in doc)
                self._pdf_cache[pdf_text_cache_key] = text
                self._pdf_cache_time[pdf_text_cache_key] = current_time
            declared_colors_match = re.search(r'Colors\s*:\s*(\d+)', text, re.IGNORECASE) or re.search(r'Colors\s+(\d+)', text, re.IGNORECASE)
            sequence_block = text
            start_index = text.lower().rfind("stop sequence:")
            if start_index != -1: sequence_block = text[start_index:]
            pdf_layers_raw = re.findall(r'^\s*(\d+)\.\s+(\d{1,4})\s+([A-Za-z/].*)', sequence_block, re.MULTILINE)
            if declared_colors_match: self.layer_count_var.set(f"({declared_colors_match.group(1)} layers)")
            else: self.layer_count_var.set(f"({len(pdf_layers_raw)} layers)")
            
            pdf_colors_processed = []
            codes_only = [item[1] for item in pdf_layers_raw]
            
            for i, code in enumerate(codes_only):
                processed = self.COLOR_ALIASES.get(code, code)
                layer_num = pdf_layers_raw[i][0]
                if processed not in palette:
                    self.color_status_var.set(f"Lỗi PDF Layer {layer_num}: Màu '{code}' sai (bảng {name})"); self.color_status_label.config(style="Small.Error.TLabel")
                    return
                pdf_colors_processed.append(processed)

            if len(set(pdf_colors_processed)) > limit:
                self.color_status_var.set(f"Lỗi PDF: Vượt quá {len(set(pdf_colors_processed))}/{limit} màu duy nhất"); self.color_status_label.config(style="Small.Error.TLabel")
                return
                
            png_path = self._find_png_for_item_id(folder_path, item_id)
            if not png_path:
                self.color_status_var.set(f"PDF hợp lệ ({len(set(pdf_colors_processed))}/{limit} duy nhất), chưa có ảnh"); self.color_status_label.config(style="Small.TLabel")
                return
            match = re.search(r'\+([0-9+]+)\.png', os.path.basename(png_path), re.IGNORECASE)
            if not match:
                msg = "Khớp (không màu)" if not pdf_colors_processed else "Lỗi: Ảnh thiếu mã màu"
                style = "Small.Success.TLabel" if not pdf_colors_processed else "Small.Error.TLabel"
                self.color_status_var.set(msg); self.color_status_label.config(style=style)
                return
                
            filename_colors = match.group(1).split('+')
            
            if filename_colors == pdf_colors_processed:
                self.color_status_var.set(f"Khớp: {len(set(pdf_colors_processed))}/{limit} màu duy nhất"); self.color_status_label.config(style="Small.Success.TLabel")
            else:
                self.color_status_var.set("Lỗi: Màu/Thứ tự ảnh và PDF không khớp"); self.color_status_label.config(style="Small.Error.TLabel")
        except Exception as e:
            self.layer_count_var.set("(PDF Error)"); self.color_status_var.set("Lỗi đọc PDF"); self.color_status_label.config(style="Small.Error.TLabel")
            print(f"Lỗi kiểm tra PDF: {e}")
            
    def perform_checks(self): 
        """Kiểm tra đồng bộ (giữ nguyên để tương thích)"""
        self.check_required_files()
        self.check_stitches_in_pdf()
        self.check_pdf_layers_and_colors() 
        self.check_embroidery_size_and_location()
        self.update_marquee_text()
    
    def perform_checks_async(self):
        """Kiểm tra bất đồng bộ để không block UI (tối ưu)"""
        current_time = time.time()
        # Debounce: chỉ chạy nếu đã qua đủ thời gian
        if current_time - self._last_file_check_time < self._file_check_debounce_time:
            return
        self._last_file_check_time = current_time
        
        # Giới hạn số thread đồng thời
        with self._check_lock:
            active_threads = [t for t in self._check_threads if t.is_alive()]
            if len(active_threads) >= self._max_check_threads:
                return  # Bỏ qua nếu đã có quá nhiều thread đang chạy
        
        # Chạy các kiểm tra trong thread riêng (tối ưu)
        def run_checks():
            try:
                # Chạy các kiểm tra tuần tự trong thread để tận dụng cache
                self.check_required_files()
                # Các kiểm tra khác chạy trên UI thread để cập nhật giao diện
                self.after(0, self.check_stitches_in_pdf)
                self.after(0, self.check_pdf_layers_and_colors)
                self.after(0, self.check_embroidery_size_and_location)
                self.after(0, self.update_marquee_text)
            except Exception as e:
                print(f"Lỗi trong perform_checks_async: {e}")
            finally:
                # Xóa thread khỏi danh sách khi hoàn thành
                with self._check_lock:
                    if threading.current_thread() in self._check_threads:
                        self._check_threads.remove(threading.current_thread())
        
        thread = threading.Thread(target=run_checks, daemon=True)
        with self._check_lock:
            self._check_threads.append(thread)
        thread.start()

    def load_embroidery_specs(self, xlsx_path=None):
        try:
            import pandas as pd
        except Exception:
            self.embroidery_specs = None
            return
        import os, json
        def _is_num(v):
            try: float(str(v).strip()); return True
            except Exception: return False
        if xlsx_path is None:
            xlsx_path = resource_path("ChecksizeEmbroidered.xlsx")
        legacy_csv = resource_path("ChecksizeEmbroidered.xlsx - Thông số theo vị trí thêu.csv")
        cache_file = resource_path("spec_cache.json")
        self.embroidery_specs = None
        try:
            if os.path.exists(cache_file) and os.path.exists(xlsx_path):
                if os.path.getmtime(cache_file) >= os.path.getmtime(xlsx_path):
                    with open(cache_file, "r", encoding="utf-8") as f:
                        self.embroidery_specs = json.load(f)
                        try:
                            self._spec_xlsx_path = xlsx_path
                            self._spec_last_mtime = os.path.getmtime(xlsx_path)
                        except Exception:
                            pass
                        return
        except Exception:
            pass
        try:
            if os.path.exists(xlsx_path):
                all_sheets = pd.read_excel(xlsx_path, sheet_name=None, header=None, dtype=str)
                specs = {}; active_products = []; current_location = ""
                def push_row(row_list):
                    nonlocal active_products, current_location
                    if not any(str(x or '').strip() for x in row_list): return
                    if len(row_list) > 1 and 'Embroidered' in str(row_list[1]) and '+' in str(row_list[1]):
                        active_products[:] = [p.strip() for p in str(row_list[1]).split('+') if p.strip()]; return
                    if len(row_list) > 0 and str(row_list[0]).strip() == 'Vị trí':
                        current_location = ""; return
                    if active_products and len(row_list) > 4:
                        loc = str(row_list[0] or '').strip()
                        size_str = str(row_list[2] or '').strip()
                        h = str(row_list[3] or '').strip(); w = str(row_list[4] or '').strip()
                        if loc: current_location = loc
                        if size_str and _is_num(h) and _is_num(w):
                            for prod in active_products:
                                prod_spec = specs.setdefault(prod, {})
                                loc_spec = prod_spec.setdefault(current_location, {})
                                loc_spec[size_str] = {"height": str(float(h)).rstrip('0').rstrip('.'),
                                                      "width":  str(float(w)).rstrip('0').rstrip('.')}
                for _, df in (all_sheets or {}).items():
                    df = df.fillna("")
                    for _, row in df.iterrows():
                        push_row(list(row))
                if specs:
                    self.embroidery_specs = specs
                    try:
                        with open(cache_file, "w", encoding="utf-8") as f:
                            json.dump(self.embroidery_specs, f, ensure_ascii=False)
                    except Exception:
                        pass
                    try:
                        self._spec_xlsx_path = xlsx_path
                        self._spec_last_mtime = os.path.getmtime(xlsx_path)
                    except Exception:
                        pass
                    return
        except Exception as e:
            print(f"[Spec] Lỗi Excel: {e}")
        try:
            if os.path.exists(legacy_csv):
                df = pd.read_csv(legacy_csv, header=None, dtype=str).fillna('')
                specs = {}; active_products = []; current_location = ''
                def _is_num2(v):
                    try: float(str(v).strip()); return True
                    except Exception: return False
                for _, row in df.iterrows():
                    row_list = list(row)
                    if not any(field.strip() for field in row_list): continue
                    if len(row_list) > 1 and '+' in row_list[1] and 'Embroidered' in row_list[1]:
                        active_products[:] = [p.strip() for p in row_list[1].split('+') if p.strip()]; continue
                    if len(row_list) > 0 and row_list[0] == 'Vị trí':
                        current_location = ''; continue
                    if active_products and len(row_list) > 4:
                        location, size_str, height, width = row_list[0], row_list[2], row_list[3], row_list[4]
                        if str(location).strip(): current_location = str(location).strip()
                        if str(size_str).strip() and _is_num2(height) and _is_num2(width):
                            for prod in active_products:
                                prod_spec = specs.setdefault(prod, {})
                                loc_spec = prod_spec.setdefault(current_location, {})
                                loc_spec[str(size_str).strip()] = {"height": str(float(height)).rstrip('0').rstrip('.'),
                                                                    "width":  str(float(width)).rstrip('0').rstrip('.')}
                if specs:
                    self.embroidery_specs = specs
                    try:
                        with open(cache_file, "w", encoding="utf-8") as f:
                            json.dump(self.embroidery_specs, f, ensure_ascii=False)
                    except Exception:
                        pass
                    return
            self.embroidery_specs = None
            print("Embroidery spec file not found.")
        except Exception as e:
            print(f"Error loading or parsing embroidery specs: {e}")
            self.embroidery_specs = None



    def get_embroidery_spec_string(self):
        if self.embroidery_specs is None:
            return "Lỗi file spec"

        try:
            row = self.df.iloc[self.current_row_index]
            product_name_from_csv = str(row.get('Product Name', '')).strip()
            size_from_csv = str(row.get('Size', '')).strip()

            if not product_name_from_csv or not size_from_csv:
                return "Thiếu Tên/Size SP"

            found_spec_data = None
            if product_name_from_csv in self.embroidery_specs:
                found_spec_data = self.embroidery_specs[product_name_from_csv]
            else:
                for spec_key, spec_data in self.embroidery_specs.items():
                    if spec_key in product_name_from_csv:
                        found_spec_data = spec_data
                        break
            
            if not found_spec_data:
                return "SP không có trong spec"

            results = []
            for location, all_size_data in found_spec_data.items():
                spec_for_size = None
                if 'All' in all_size_data:
                    spec_for_size = all_size_data['All']
                else:
                    for raw_size_key, spec in all_size_data.items():
                        individual_sizes = [s.strip() for s in re.split(r'\s*-\s*', raw_size_key)]
                        if size_from_csv in individual_sizes:
                            spec_for_size = spec
                            break
                
                if spec_for_size:
                    h, w = spec_for_size['height'], spec_for_size['width']
                    results.append(f"{location}: {h}x{w}mm")

            if results:
                return " | ".join(results)
            else:
                return f"Size '{size_from_csv}' không có trong spec"

        except Exception:
            return "Lỗi check thêu"

    def check_embroidery_size_and_location(self):
        self.embroidery_check_label.config(style="Small.TLabel")
        
        # Lấy mã màu từ PDF
        try:
            row = self.df.iloc[self.current_row_index]
            item_id = str(row.get('Item ID', ''))
            po_value = str(row.get('PO', ''))
            folder_path, _ = self.prepare_paths_for_current_row(create_dirs=False)
            pdf_path = self._find_pdf_for_item_id(folder_path, item_id)
            
            if pdf_path:
                color_suffix = self._extract_colors_from_pdf(pdf_path, po_value)
                if color_suffix:
                    # Hiển thị mã màu thay vì spec
                    color_codes = color_suffix.replace('+', ', ').lstrip(', ')
                    spec_string = f"Màu: {color_codes}"
                    self.embroidery_check_status_var.set(spec_string)
                    self.embroidery_check_label.config(style="Small.Success.TLabel")
                    return
            
            # Fallback về spec cũ nếu không có PDF
            spec_string = self.get_embroidery_spec_string()
            self.embroidery_check_status_var.set(spec_string)
            
            if "Lỗi" in spec_string or "không có" in spec_string:
                self.embroidery_check_label.config(style="Small.Error.TLabel")
            else:
                self.embroidery_check_label.config(style="Small.Success.TLabel")
        except Exception:
            spec_string = self.get_embroidery_spec_string()
            self.embroidery_check_status_var.set(spec_string)
            if "Lỗi" in spec_string or "không có" in spec_string:
                self.embroidery_check_label.config(style="Small.Error.TLabel")
            else:
                self.embroidery_check_label.config(style="Small.Success.TLabel")

    def get_palette_info(self, po_value_upper):
        if 'DST' in po_value_upper: return self.PALETTE_DST, 30, "DST (keyword)"
        if '15' in po_value_upper: return self.PALETTE_M15, 15, "15 (keyword)"
        if '08' in po_value_upper: return self.PALETTE_M08, 8, "08 (keyword)"
        if po_value_upper.startswith('M') or po_value_upper.startswith('AM'): return self.PALETTE_M15, 15, "M/AM (Default M15)"
        return None, 0, "Không xác định"

    def _find_pdf_for_item_id(self, folder_path, item_id):
        if not os.path.isdir(folder_path) or not item_id: return None
        base_name_with_task = self.get_current_filename_base()
        pdf_files = [f for f in os.listdir(folder_path) if f.lower().endswith('.pdf')]
        for pdf_file in pdf_files:
            try:
                pdf_path = os.path.join(folder_path, pdf_file)
                with fitz.open(pdf_path) as doc:
                    text = doc[0].get_text("text")
                    match = re.search(r'Design:\s*(.*)', text)
                    if match:
                        design_name_in_pdf = match.group(1).strip()
                        if design_name_in_pdf == base_name_with_task: return pdf_path
            except Exception as e:
                print(f"Lỗi khi đọc file {pdf_file}: {e}")
        return None
        
    def _find_png_for_item_id(self, folder_path, item_id, require_color=None):
        if not os.path.isdir(folder_path): return None
        base_name = self.get_current_filename_base()
        if not base_name: return None
        for filename in os.listdir(folder_path):
            if filename.lower().startswith(base_name.lower()) and filename.lower().endswith('.png'):
                has_color = '+' in filename
                if require_color is None: return os.path.join(folder_path, filename) 
                if require_color and has_color: return os.path.join(folder_path, filename)
                if not require_color and not has_color: return os.path.join(folder_path, filename)
        return None

    def start_background_tasks(self):
        try:
            expiry_date_str = self.user_data.get("ExpiryDate", "")
            if not expiry_date_str: self.handle_expiration(); return
            expiry_date = datetime.strptime(expiry_date_str, "%Y-%m-%d")
            if (expiry_date.replace(hour=23, minute=59, second=59) - datetime.now()).total_seconds() <= 0: self.handle_expiration()
            else: threading.Thread(target=self.update_window_title, daemon=True).start()
        except (ValueError, TypeError): self.handle_expiration()

    def handle_expiration(self):
        webbrowser.open_new(TELEGRAM_LINK)
        self.show_error_message("Hết hạn", "Tài khoản của bạn đã hết hạn hoặc bị khóa. Ứng dụng sẽ đóng.")
        self.destroy(); sys.exit()

    def get_current_filename_base(self):
        if self.df is None or not (0 <= self.current_row_index < len(self.df)): return ""
        row = self.df.iloc[self.current_row_index]
        item_id = str(row.get('Item ID', ''))
        selected_tasks = [task for task, var in self.task_vars.items() if var.get()]
        task_suffix = f"_({selected_tasks[0]})" if selected_tasks else ""
        return f"{item_id}{task_suffix}"

    def display_row(self, index):
        """Hiển thị dòng dữ liệu và tự động xử lý PO (tối ưu với batch updates)"""
        if self.df is None or not (0 <= index < len(self.df)): return
        
        # Dừng monitoring cũ
        self.stop_monitoring.set()
        if self.monitoring_thread and self.monitoring_thread.is_alive():
            self.monitoring_thread.join(timeout=0.5)  # Timeout để tránh block
        
        # Clear UI (tối ưu: batch destroy)
        for widget in self.details_content_frame.winfo_children():
            widget.destroy()
        
        content_grid = self.details_content_frame
        content_grid.columnconfigure(1, weight=1)
        
        # Thêm cả Print Side nếu có trong CSV, nếu không thì dùng Artwork Front
        fields_to_show = {'PO': 'PO:', 'Item ID': 'Item ID:', 'Product Name': 'Sản phẩm:', 'ASIN': 'ASIN:', 'Size': 'Size:', 'Color': 'Màu:'}
        
        # Kiểm tra và thêm Print Side hoặc Artwork Front
        row = self.df.iloc[self.current_row_index]
        if 'Print Side' in row and pd.notna(row['Print Side']) and str(row['Print Side']).strip():
            fields_to_show['Print Side'] = 'Print Side:'
        elif 'Artwork Front' in row and pd.notna(row['Artwork Front']) and str(row['Artwork Front']).strip():
            fields_to_show['Artwork Front'] = 'Print Side:'
        
        r = 0
        
        # Batch create widgets (tối ưu)
        widgets_to_create = []
        for key, name in fields_to_show.items():
            if key in row and pd.notna(row[key]) and str(row[key]).strip():
                value = str(row[key])
                # Hiển thị đầy đủ cho Print Side/Artwork Front (URL dài)
                if key in ('Print Side', 'Artwork Front'):
                    display_value = value  # Hiển thị đầy đủ URL
                else:
                    display_value = (value[:20] + '...') if len(value) > 20 else value
                style_name = f"Title{r % len(self.title_colors)}.TLabel"
                widgets_to_create.append((r, name, display_value, value, style_name))
                r += 1
        
        # Tạo widgets trong một batch
        for r, name, display_value, value, style_name in widgets_to_create:
            key_label = ttk.Label(content_grid, text=name, style=style_name)
            key_label.grid(row=r, column=0, sticky='e', padx=(0, 5), pady=1)
            value_label = ttk.Label(content_grid, text=display_value, cursor="hand2")
            value_label.grid(row=r, column=1, sticky='ew', pady=1)
            value_label.bind("<Button-1>", lambda e, text=value: self.copy_to_clipboard(text))
        
        # Batch update variables (tối ưu)
        self.page_info_var.set(f"Dòng {self.current_row_index + 1} / {len(self.df)}")
        
        # Chạy các updates (tối ưu: không block)
        self.update_dynamic_tasks()
        self.update_final_filename()
        self.perform_checks_async()  # Dùng async thay vì sync
        self.set_ui_state()
        self.update_customize_table()
        self._ensure_customize_panel()
        self._ensure_artwork_viewer(auto=True)
        
        # Khởi động monitoring mới
        self.stop_monitoring.clear()
        self.monitoring_thread = threading.Thread(target=self._monitor_po_folder, daemon=True)
        self.monitoring_thread.start()
    
        # Toast notification (non-blocking)
        try:
            self._toast_current_size()
        except Exception:
            pass
    def _monitor_po_folder(self):
        """Tối ưu file monitoring với cache và debounce"""
        last_state = set()
        last_mtime = {}  # Track file modification times
        last_check_time = 0
        check_interval = 2.5  # Kiểm tra mỗi 2.5 giây (tối ưu)
        
        while not self.stop_monitoring.is_set():
            try:
                folder_path, _ = self.prepare_paths_for_current_row(create_dirs=False)
                if not os.path.isdir(folder_path):
                    time.sleep(check_interval)
                    continue
                
                current_time = time.time()
                # Chỉ kiểm tra nếu đã qua đủ thời gian
                if current_time - last_check_time < check_interval:
                    time.sleep(0.5)
                    continue
                
                last_check_time = current_time
                
                # Sử dụng mtime để phát hiện thay đổi chính xác hơn
                try:
                    files = os.listdir(folder_path)
                    current_mtime = {}
                    for f in files:
                        file_path = os.path.join(folder_path, f)
                        if os.path.isfile(file_path):
                            try:
                                current_mtime[f] = os.path.getmtime(file_path)
                            except (OSError, IOError):
                                continue
                    
                    if current_mtime != last_mtime:
                        last_mtime = current_mtime
                        # Chỉ clear cache liên quan đến folder này
                        cache_keys_to_remove = [k for k in self._file_check_cache.keys() if folder_path in str(k)]
                        for k in cache_keys_to_remove:
                            self._file_check_cache.pop(k, None)
                            self._file_check_cache_time.pop(k, None)
                        # Debounce: chỉ gọi sau 0.3s
                        self.after(300, self.perform_checks_async)
                except (PermissionError, OSError):
                    # Fallback về phương pháp cũ nếu không có quyền
                    try:
                        current_state = set(os.listdir(folder_path))
                        if current_state != last_state:
                            last_state = current_state
                            cache_keys_to_remove = [k for k in self._file_check_cache.keys() if folder_path in str(k)]
                            for k in cache_keys_to_remove:
                                self._file_check_cache.pop(k, None)
                                self._file_check_cache_time.pop(k, None)
                            self.after(300, self.perform_checks_async)
                    except Exception:
                        pass
            except Exception:
                pass
            time.sleep(0.5)  # Sleep ngắn hơn để phản hồi nhanh hơn

    def _get_file_status_for_id(self, item_id, po_value, product_name):
        try:
            if not po_value or not item_id:
                return False, "Thiếu PO/ItemID"

            po_base_name = re.sub(r'-\d+$', '', po_value)
            folder_path = os.path.join(os.path.expanduser('~'), 'Desktop', datetime.now().strftime('%Y-%m-%d'), "1, Embroider", po_base_name)

            if not os.path.isdir(folder_path):
                return False, "Thư mục PO chưa tồn tại."

            product_name_lower = str(product_name).lower()
            required_exts = set()
            _, _, po_type = self.get_palette_info(po_value.upper())

            if "M08" in po_type or "M15" in po_type or "08" in po_type or "15" in po_type:
                required_exts.update(['.tbf', '.emb', '.pdf', '.png', '.ct0', '.dgf', '.lt0'])
            elif "DST" in po_type:
                required_exts.update(['.emb', '.pdf', '.png', '.dst'])

            if 'patches' in product_name_lower:
                required_exts.add('.dxf')

            # Tối ưu: chỉ listdir một lần và lưu vào biến
            try:
                files_in_dir = os.listdir(folder_path)
            except PermissionError:
                return False, "Không có quyền truy cập thư mục."
            except Exception as e:
                return False, f"Lỗi đọc thư mục: {str(e)[:30]}"
            
            current_filename_base = self.get_current_filename_base()
            current_item_id = str(self.df.iloc[self.current_row_index].get('Item ID', ''))
            
            filename_base_for_this_id_upper = current_filename_base.upper().replace(current_item_id.upper(), item_id.upper())

            found_exts = set()
            item_id_lower = item_id.lower()
            
            # Tối ưu: duyệt một lần thay vì nhiều lần
            for f in files_in_dir:
                f_upper = f.upper()
                f_lower = f.lower()
                ext = os.path.splitext(f)[1].lower()
                
                if filename_base_for_this_id_upper and f_upper.startswith(filename_base_for_this_id_upper):
                    found_exts.add(ext)
                elif '.dxf' in required_exts and f_lower.startswith(item_id_lower) and f_lower.endswith('.dxf'):
                    found_exts.add('.dxf')
            
            missing_exts = required_exts - found_exts
            if not missing_exts:
                return True, "Đầy đủ file."
            else:
                return False, f"Thiếu: {', '.join(sorted(list(missing_exts))).upper()}"

        except Exception as e:
            return False, f"Lỗi kiểm tra file: {e}"

    def update_marquee_text(self):
        """Tối ưu update marquee text"""
        try:
            file_status = self.file_check_status_var.get()
            embroidery_text = self.get_embroidery_spec_string()
            final_text = f"{file_status} | Kích thước: {embroidery_text}"
            
            # Chỉ update nếu text thay đổi (tối ưu)
            current_text = self.marquee_display_var.get()
            if current_text == final_text:
                return  # Không cần update nếu text không đổi
            
            self.marquee_display_var.set(final_text)
            
            # Update canvas height nếu cần (chỉ khi text thay đổi)
            try:
                self.marquee_canvas.update_idletasks()
                bbox = self.marquee_canvas.bbox(self.marquee_text_id)
                if bbox:
                    y1, y2 = bbox[1], bbox[3]
                    h = max(18, (y2 - y1) + 6)
                    current_h = self.marquee_canvas.winfo_height()
                    if abs(h - current_h) > 2:  # Chỉ update nếu khác biệt đáng kể
                        self.marquee_canvas.configure(height=h)
            except Exception:
                pass
                
        except Exception as e:
            self.marquee_display_var.set("Lỗi khi kiểm tra tiến độ PO hoặc thông số.")
            self.marquee_text_color = "red"
            print(f"Lỗi update_marquee_text: {e}")

    def check_required_files(self):
        try:
            row = self.df.iloc[self.current_row_index]
            folder_path, item_id_only = self.prepare_paths_for_current_row(create_dirs=False)
            
            if not os.path.isdir(folder_path):
                self.file_check_status_var.set("Thư mục PO chưa tồn tại.")
                self._update_status_light("yellow")
                return

            po_value = str(row.get('PO', ''))
            product_name = str(row.get('Product Name', ''))
            po_value_upper = po_value.upper()
            
            # Kiểm tra và xử lý file sai loại
            has_error = False
            
            # PO có M (M08/M15/AM08/AM15) không được có .dst/.DST
            if any(prefix in po_value_upper for prefix in ['M08', 'M15', 'AM08', 'AM15', 'M', 'AM']):
                if 'DST' not in po_value_upper:  # Chỉ xóa nếu không phải DST PO
                    dst_files = self._find_wrong_files(folder_path, ['.dst'])
                    if dst_files:
                        has_error = True
                        for f in dst_files:
                            try:
                                os.remove(f)
                                print(f"Đã xóa file sai: {f}")
                            except Exception as e:
                                print(f"Lỗi xóa {f}: {e}")
            
            # PO có DST không được có .tbf/.TBF
            if 'DST' in po_value_upper:
                tbf_files = self._find_wrong_files(folder_path, ['.tbf'])
                if tbf_files:
                    has_error = True
                    for f in tbf_files:
                        try:
                            os.remove(f)
                            print(f"Đã xóa file sai: {f}")
                        except Exception as e:
                            print(f"Lỗi xóa {f}: {e}")
            
            # Tự động tích/bỏ tích "thêm màu" dựa trên PO
            self._auto_toggle_add_color(po_value_upper)
            
            # Kiểm tra cache trước
            cache_key = f"{item_id_only}|{po_value}|{product_name}|{folder_path}"
            current_time = time.time()
            
            if cache_key in self._file_check_cache:
                cache_time = self._file_check_cache_time.get(cache_key, 0)
                if current_time - cache_time < self._cache_timeout:
                    # Sử dụng kết quả từ cache
                    cached_result = self._file_check_cache[cache_key]
                    self.file_check_status_var.set(cached_result[1])
                    # Update status light
                    if has_error:
                        self._update_status_light("red")
                    elif cached_result[0]:
                        self._update_status_light("green")
                    else:
                        self._update_status_light("yellow")
                    return
            
            # Thực hiện kiểm tra và lưu vào cache
            is_complete, status_message = self._get_file_status_for_id(item_id_only, po_value, product_name)
            self._file_check_cache[cache_key] = (is_complete, status_message)
            self._file_check_cache_time[cache_key] = current_time
            self.file_check_status_var.set(status_message)
            
            # Update status light
            if has_error:
                self._update_status_light("red")
            elif is_complete:
                self._update_status_light("green")
            else:
                self._update_status_light("yellow")

        except Exception as e:
            self.file_check_status_var.set("Lỗi kiểm tra file.")
            self._update_status_light("red")
            print(f"Lỗi kiểm tra file: {e}")
    
    def _check_and_remove_dst_files(self, folder_path, item_id):
        """Kiểm tra và xóa file .dst/.DST cho M08/M15/AM08/AM15"""
        try:
            if not os.path.isdir(folder_path):
                return
            
            # Tìm tất cả file .dst hoặc .DST
            dst_files = []
            for filename in os.listdir(folder_path):
                if filename.lower().endswith('.dst'):
                    file_path = os.path.join(folder_path, filename)
                    if os.path.isfile(file_path):
                        dst_files.append(file_path)
            
            if dst_files:
                # Thông báo lỗi màu đỏ ở thanh trạng thái
                self.marquee_text_color = "red"
                self.marquee_display_var.set(f"⚠ CẢNH BÁO: Phát hiện file .DST trong thư mục M08/M15 - Đang xóa...")
                
                # Xóa tất cả file .dst/.DST
                for dst_file in dst_files:
                    try:
                        os.remove(dst_file)
                        print(f"Đã xóa file: {dst_file}")
                    except Exception as e:
                        print(f"Lỗi khi xóa file {dst_file}: {e}")
                
                # Tự động bỏ tích "thêm màu"
                if self.add_color_var.get():
                    self.add_color_var.set(False)
                    print("Đã tự động bỏ tích 'Thêm màu' do phát hiện file .DST")
                
                # Reset màu về xanh sau 3 giây
                self.after(3000, lambda: setattr(self, 'marquee_text_color', 'green'))
        except Exception as e:
            print(f"Lỗi khi kiểm tra/xóa file .DST: {e}")
    
    def _auto_toggle_add_color(self, po_value_upper):
        """Tự động tích/bỏ tích 'Thêm màu' dựa trên PO"""
        try:
            # Nếu PO có đầu DST thì tự động tích "thêm màu"
            if 'DST' in po_value_upper and not self.add_color_var.get():
                self.add_color_var.set(True)
                print(f"Đã tự động tích 'Thêm màu' cho PO: {po_value_upper}")
        except Exception as e:
            print(f"Lỗi khi tự động toggle add_color: {e}")
    
    def _update_status_light(self, status):
        """Cập nhật màu đèn trạng thái (green/yellow/red)"""
        try:
            color_map = {
                "green": "#00ff00",
                "yellow": "#ffff00",
                "red": "#ff0000",
                "gray": "#808080"
            }
            color = color_map.get(status, "#808080")
            self.status_indicator.itemconfig(self.status_light, fill=color)
            self.status_var.set(status)
        except Exception as e:
            print(f"Lỗi cập nhật status light: {e}")
    
    def _find_wrong_files(self, folder_path, extensions):
        """Tìm các file có extension sai trong folder"""
        wrong_files = []
        try:
            for filename in os.listdir(folder_path):
                for ext in extensions:
                    if filename.lower().endswith(ext.lower()):
                        file_path = os.path.join(folder_path, filename)
                        if os.path.isfile(file_path):
                            wrong_files.append(file_path)
        except Exception as e:
            print(f"Lỗi tìm wrong files: {e}")
        return wrong_files
            
    def check_stitches_in_pdf(self):
        """Tối ưu kiểm tra stitches với cache PDF"""
        self.stitches_status_var.set("...")
        self.stitches_label.config(style="Small.TLabel")
        try:
            folder_path, item_id = self.prepare_paths_for_current_row(create_dirs=False)
            pdf_path = self._find_pdf_for_item_id(folder_path, item_id)
            if not pdf_path:
                self.stitches_status_var.set("Thiếu file PDF")
                self.stitches_label.config(style="Small.Error.TLabel")
                return
            
            # Cache kết quả đọc PDF để tránh đọc lại nhiều lần (tối ưu)
            try:
                pdf_mtime = os.path.getmtime(pdf_path) if os.path.exists(pdf_path) else 0
            except Exception:
                pdf_mtime = 0
            
            cache_key = f"stitches|{pdf_path}|{pdf_mtime}"
            current_time = time.time()
            
            # Kiểm tra cache
            if cache_key in self._file_check_cache:
                cache_time = self._file_check_cache_time.get(cache_key, 0)
                if current_time - cache_time < self._pdf_cache_timeout:
                    cached_result = self._file_check_cache[cache_key]
                    self.stitches_status_var.set(cached_result)
                    self.stitches_label.config(style="Small.Success.TLabel" if cached_result != "Không tìm thấy" else "Small.Error.TLabel")
                    return
            
            # Kiểm tra cache PDF text (tối ưu)
            pdf_text_cache_key = f"pdf_text|{pdf_path}|{pdf_mtime}"
            if pdf_text_cache_key in self._pdf_cache:
                text = self._pdf_cache[pdf_text_cache_key]
            else:
                # Đọc PDF (chỉ đọc trang đầu để tăng tốc)
                with fitz.open(pdf_path) as doc:
                    if len(doc) > 0:
                        text = doc[0].get_text("text")  # Chỉ đọc trang đầu
                    else:
                        text = ""
                # Cache PDF text
                self._pdf_cache[pdf_text_cache_key] = text
                self._pdf_cache_time[pdf_text_cache_key] = current_time
            
            match = re.search(r'Stitches:\s*([\d,]+)', text, re.IGNORECASE)
            if match:
                result = match.group(1).replace(',', '')
                self.stitches_status_var.set(result)
                self.stitches_label.config(style="Small.Success.TLabel")
                self._file_check_cache[cache_key] = result
                self._file_check_cache_time[cache_key] = current_time
            else:
                self.stitches_status_var.set("Không tìm thấy")
                self.stitches_label.config(style="Small.Error.TLabel")
                self._file_check_cache[cache_key] = "Không tìm thấy"
                self._file_check_cache_time[cache_key] = current_time
        except Exception as e:
            self.stitches_status_var.set("Lỗi đọc PDF")
            self.stitches_label.config(style="Small.Error.TLabel")
            print(f"Lỗi tìm stitches: {e}")

    def open_current_pdf(self):
        try:
            folder_path, item_id = self.prepare_paths_for_current_row(create_dirs=False)
            pdf_path = self._find_pdf_for_item_id(folder_path, item_id)
            if pdf_path and os.path.exists(pdf_path): os.startfile(pdf_path)
            else: self.show_error_message("Thông báo", f"Không tìm thấy file PDF cho ID:\n{item_id}")
        except Exception as e: self.show_error_message("Lỗi", f"Không thể mở file PDF: {e}")

    def on_task_selected(self, selected_task_key):
        for task_key, var in self.task_vars.items():
            if task_key != selected_task_key: var.set(False)
        self.update_final_filename(); self.perform_checks()

    def close_all_previews(self):
        if self.cpnp_preview_window and self.cpnp_preview_window.winfo_exists():
            self.cpnp_preview_window.destroy()
        self.cpnp_preview_window = None
        self._destroy_artwork_viewer(persist_state=False)

    def show_local_png_with_overlay(self, x=0, y=0):
        """Tối ưu: Hiển thị PNG local với vị trí tùy chỉnh"""
        self.start_task("show_local_png", self._execute_show_local_png, x, y)

    def _execute_show_local_png(self, x=0, y=0):
        try:
            folder_path, item_id_only = self.prepare_paths_for_current_row(create_dirs=False)
            if not os.path.isdir(folder_path):
                self._safe_ui_update(self.show_error_message, "Thông báo", "Thư mục PO chưa tồn tại.")
                return
            
            png_path = self._find_png_for_item_id(folder_path, item_id_only, require_color=None)
            if png_path:
                def create_viewer():
                    try:
                        filename = os.path.basename(png_path)
                        self.cpnp_preview_window = ImageViewer(self, title=f"Local: {filename}", x=x, y=y)
                        with open(png_path, 'rb') as f_img:
                            image_bytes = f_img.read()
                        if self.winfo_exists() and self.cpnp_preview_window and self.cpnp_preview_window.winfo_exists():
                            self.cpnp_preview_window.show_image(image_bytes)
                    except Exception as e:
                        print(f"Lỗi tạo viewer: {e}")
                self.after(0, create_viewer)
            else:
                self._safe_ui_update(self.show_error_message, "Thông báo", "Không tìm thấy file PNG trong thư mục PO.")
        except Exception as e:
            self._safe_ui_update(self.show_error_message, "Lỗi", f"Không thể mở file PNG: {e}")

    def show_remote_artwork(self, x=505, y=0, persistent=False, silent=False):
        """Hiển thị artwork remote với tùy chọn ghi nhớ trạng thái."""
        self.start_task("show_remote_png", self._execute_show_remote_artwork, x, y, persistent, silent)

    def _execute_show_remote_artwork(self, x=505, y=0, persistent=False, silent=False):
        """Tải và hiển thị artwork, hỗ trợ cập nhật lại cửa sổ có sẵn."""
        if self.df is None or not (0 <= self.current_row_index < len(self.df)):
            if not silent:
                self._safe_ui_update(self.show_error_message, "Lỗi", "Chưa có dữ liệu để hiển thị.")
            return
        
        row = self.df.iloc[self.current_row_index]
        
        # Tìm cột artwork (có thể là Artwork Front hoặc Print Side)
        image_url = None
        for col in ['Artwork Front', 'Print Side']:
            if col in row and pd.notna(row[col]):
                url = str(row[col]).strip()
                if url.startswith('http'):
                    image_url = url
                    break
        
        if not image_url:
            if not silent:
                self._safe_ui_update(self.show_error_message, "Thông báo", "Không tìm thấy link ảnh hợp lệ.")
            return
        
        item_id = str(row.get('Item ID', 'Unknown'))
        po_value = str(row.get('PO', ''))
        
        def create_viewer(image_bytes):
            """Tạo viewer sau khi tải xong"""
            if self.winfo_exists():
                try:
                    title = f"Artwork: {po_value}_{item_id}" if po_value else f"Artwork: {item_id}"
                    theme_name = self.settings_data["artwork_viewer"].get("theme", "dark")
                    geometry = self.settings_data["artwork_viewer"].get("geometry")
                    if self.artwork_preview_window and self.artwork_preview_window.winfo_exists():
                        self.artwork_preview_window.update_title(title)
                        self.artwork_preview_window.set_theme(theme_name)
                        self.artwork_preview_window.show_image(image_bytes)
                    else:
                        self.artwork_preview_window = ImageViewer(
                            self,
                            title=title,
                            x=x,
                            y=y,
                            theme=theme_name,
                            geometry=geometry,
                            on_close=lambda: self._destroy_artwork_viewer(persist_state=True, from_callback=True),
                            on_theme_change=self._handle_artwork_viewer_theme_change,
                            on_geometry_change=self._handle_artwork_viewer_geometry_change
                        )
                        self.artwork_preview_window.show_image(image_bytes)
                    if persistent:
                        self.settings_data["artwork_viewer"]["enabled"] = True
                        self._refresh_toggle_buttons()
                        self._schedule_settings_save()
                except Exception as e:
                    print(f"Lỗi tạo viewer: {e}")
        
        try:
            # Tải ảnh với timeout dài hơn
            response = requests.get(image_url, stream=True, timeout=15)
            response.raise_for_status()
            image_bytes = response.content
            self.after(0, create_viewer, image_bytes)
        except requests.exceptions.Timeout:
            if not silent:
                self._safe_ui_update(self.show_error_message, "Lỗi", "Timeout khi tải ảnh. Vui lòng thử lại.")
        except requests.exceptions.RequestException as e:
            if not silent:
                self._safe_ui_update(self.show_error_message, "Lỗi", f"Không thể tải ảnh artwork: {e}")
        except Exception as e:
            if not silent:
                self._safe_ui_update(self.show_error_message, "Lỗi", f"Lỗi không xác định: {e}")

    def toggle_artwork_viewer(self):
        current = self.settings_data["artwork_viewer"].get("enabled", False)
        if current:
            self._destroy_artwork_viewer(persist_state=True)
        else:
            self.settings_data["artwork_viewer"]["enabled"] = True
            self._refresh_toggle_buttons()
            self._schedule_settings_save()
            self.open_artwork_viewer(auto=False)

    def open_artwork_viewer(self, auto=False):
        if self.df is None or not (0 <= self.current_row_index < len(self.df)):
            if not auto:
                self.show_error_message("Thông báo", "Chưa có dữ liệu để hiển thị.")
                self.settings_data["artwork_viewer"]["enabled"] = False
                self._refresh_toggle_buttons()
                self._schedule_settings_save()
            return
        geometry = self.settings_data["artwork_viewer"].get("geometry")
        if geometry:
            try:
                parts = geometry.split("+")
                x = int(parts[1]) if len(parts) > 1 else (self.winfo_screenwidth() - 600) // 2
                y = int(parts[2]) if len(parts) > 2 else (self.winfo_screenheight() - 600) // 2
            except Exception:
                x = (self.winfo_screenwidth() - 600) // 2
                y = (self.winfo_screenheight() - 600) // 2
        else:
            screen_width = self.winfo_screenwidth()
            screen_height = self.winfo_screenheight()
            x = (screen_width - 600) // 2
            y = 10  # Đặt ở trên đầu màn hình
        persistent_flag = self.settings_data["artwork_viewer"].get("enabled", False)
        self.show_remote_artwork(x, y, persistent=persistent_flag or not auto, silent=auto)

    def _ensure_artwork_viewer(self, auto=False):
        if self.settings_data["artwork_viewer"].get("enabled"):
            self.open_artwork_viewer(auto=auto)

    def _destroy_artwork_viewer(self, persist_state=True, from_callback=False):
        if self.artwork_preview_window and self.artwork_preview_window.winfo_exists():
            if not from_callback:
                try:
                    self.artwork_preview_window.destroy()
                except Exception:
                    pass
        self.artwork_preview_window = None
        if persist_state:
            self.settings_data["artwork_viewer"]["enabled"] = False
            self._refresh_toggle_buttons()
            self._schedule_settings_save()

    def _handle_artwork_viewer_theme_change(self, theme_name):
        if theme_name not in WINDOW_THEMES:
            return
        self.settings_data["artwork_viewer"]["theme"] = theme_name
        self._schedule_settings_save()

    def _handle_artwork_viewer_geometry_change(self, geometry):
        self.settings_data["artwork_viewer"]["geometry"] = geometry
        self._schedule_settings_save()

    def compare_images(self):
        """Tối ưu: So sánh ảnh với UI đẹp hơn"""
        # Đóng nếu đang mở
        if (self.cpnp_preview_window and self.cpnp_preview_window.winfo_exists()) or \
           (self.artwork_preview_window and self.artwork_preview_window.winfo_exists()):
            self.close_all_previews()
            return
        
        # Mở cả 2 ảnh cạnh nhau
        self.close_all_previews()
        # Tính toán vị trí để 2 cửa sổ không chồng lên nhau
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        window_width = 600
        window_height = 600
        
        # Cửa sổ local PNG bên trái
        x1 = max(0, (screen_width // 2) - window_width - 10)
        y1 = max(0, (screen_height - window_height) // 2)
        
        # Cửa sổ artwork bên phải
        x2 = min(screen_width - window_width, (screen_width // 2) + 10)
        y2 = max(0, (screen_height - window_height) // 2)
        
        # Mở cả 2 với delay nhỏ để mượt hơn
        self.after(50, lambda: self.show_local_png_with_overlay(x1, y1))
        self.after(100, lambda: self.show_remote_artwork(x2, y2))

    def show_artwork_preview_only(self):
        """Nút xem artwork giờ trở thành công tắc bật/tắt."""
        self.toggle_artwork_viewer()

    def select_csv_folder(self):
        initial_path = self.csv_folder_var.get()
        if not os.path.isdir(initial_path): initial_path = os.path.expanduser("~")
        folder = filedialog.askdirectory(parent=self, initialdir=initial_path, title="Chọn thư mục CSV")
        if folder: self.csv_folder_var.set(folder); self.csv_display_var.set(os.path.basename(folder)); self.save_settings()

    def open_current_folder(self):
        try:
            folder, _ = self.prepare_paths_for_current_row(create_dirs=False)
            if os.path.isdir(folder): os.startfile(folder)
            else: self.show_error_message("Thông báo", "Thư mục chưa được tạo. Hãy nhấn 'Tạo PO' trước.")
        except Exception as e: self.show_error_message("Lỗi", f"Không thể mở thư mục: {e}")

    def open_artwork_image(self):
        if self.df is None or not (0 <= self.current_row_index < len(self.df)): return
        try:
            row = self.df.iloc[self.current_row_index]
            if 'Artwork Front' in row and pd.notna(row['Artwork Front']):
                image_url = str(row['Artwork Front'])
                if image_url.startswith('http'): webbrowser.open(image_url)
                else: self.show_error_message("Thông báo", f"Link artwork không hợp lệ: {image_url}")
            else: self.show_error_message("Thông báo", "Không tìm thấy link ảnh trong cột 'Artwork Front'.")
        except Exception as e: self.show_error_message("Lỗi", f"Lỗi mở ảnh: {e}")

    def update_dynamic_tasks(self):
        for widget in self.task_checkbox_frame.winfo_children(): widget.destroy()
        row = self.df.iloc[self.current_row_index]
        is_patch = "patches" in str(row.get('Product Name', '')).lower()
        
        # Task mapping từ Print Side
        print_side_task_map = {
            "Middle": "4", "Chest": "3", "Neck": "1",
            "Arm": "5", "Cuff": "8", "Back": "B",
            "Pocket": "P", "Front": "F", "Sleeve": "5", "Slit Side": "E"
        }
        
        # Task mapping từ Print Size (Logic mới)
        # Nếu Print Size hiển thị gì thì hiển thị tác vụ tương tự
        # Ví dụ: Print Size = "4" -> Task "4", "F" -> Task "F"
        
        # Lấy giá trị từ các cột
        print_side = str(row.get('Print Side', '')).strip()
        print_size = str(row.get('Print Size', '')).strip()
        
        auto_task = None
        
        # Ưu tiên 1: Check Print Size trước (theo yêu cầu mới)
        # Nếu Print Size có giá trị khớp với mã task nào đó
        if print_size:
            # Thử tìm xem print_size có khớp với task nào không
            # Giả sử print_size chính là mã task (ví dụ "4", "F", "3"...)
            # Hoặc có thể map thêm nếu cần. Hiện tại user bảo "hiển thị gì thì hiển thị tác vụ tương tự"
            # Nên ta sẽ lấy trực tiếp giá trị làm task code nếu nó hợp lệ
            possible_tasks = ["1", "3", "4", "5", "6", "8", "F", "B", "P", "E"]
            
            # Tìm task code trong print_size (ví dụ "Task 4" -> "4")
            for task_code in possible_tasks:
                if task_code.lower() == print_size.lower() or task_code in print_size:
                    auto_task = task_code
                    break
        
        # Ưu tiên 2: Nếu không tìm thấy từ Print Size, check Print Side
        if not auto_task:
            for key, task_code in print_side_task_map.items():
                if key.lower() in print_side.lower():
                    auto_task = task_code
                    break
        
        # Nếu có task tự động, chỉ hiển thị task đó
        if auto_task:
            tasks_to_show = [auto_task]
        else:
            # Fallback về logic cũ
            tasks_to_show = ["4"] if is_patch else ["1", "3", "4", "5", "6", "F"]
        
        ttk.Label(self.task_checkbox_frame, text="Tác vụ:").pack(side='left', padx=(0,5))
        for task, var in self.task_vars.items():
            var.set(False)
            if task in tasks_to_show:
                # Auto-select task
                if auto_task and task == auto_task:
                    var.set(True)
                elif task == "4" and is_patch and not auto_task:
                    var.set(True)
                cb = ttk.Checkbutton(self.task_checkbox_frame, text=task, variable=var, command=lambda t=task: self.on_task_selected(t))
                cb.pack(side='left', padx=1)
                self.task_checkboxes[task] = cb

    def set_ui_state(self, is_loading=False):
        is_loaded = self.df is not None
        loaded_state = "normal" if is_loaded else "disabled"
        self.btn_load_data.config(state="normal" if not is_loading else "disabled")
        all_buttons = [self.btn_process, self.btn_create_po, self.btn_open_folder, self.btn_zip_folder, self.btn_screenshot, self.btn_copy_path, self.add_color_cb, self.btn_update_filename, self.btn_open_artwork, self.btn_preview_artwork, self.btn_copy_item_id, self.btn_check_png, self.btn_download_artwork]
        for btn in all_buttons: btn.config(state="disabled" if is_loading else loaded_state)
        self.btn_prev.config(state="disabled" if is_loading else ("normal" if is_loaded and self.current_row_index > 0 else "disabled"))
        self.btn_next.config(state="disabled" if is_loading else ("normal" if is_loaded and self.current_row_index < len(self.df) - 1 else "disabled"))
        for cb in self.task_checkboxes.values(): cb.config(state="disabled" if is_loading else loaded_state)

    def next_row(self):
        if self.df is not None and self.current_row_index < len(self.df) - 1:
            self.current_row_index += 1; self.display_row(self.current_row_index)

    def prev_row(self):
        if self.current_row_index > 0:
            self.current_row_index -= 1; self.display_row(self.current_row_index)
    def _start_spec_watcher(self):
        try:
            self._spec_xlsx_path = getattr(self, "_spec_xlsx_path", resource_path("ChecksizeEmbroidered.xlsx"))
            import os
            if os.path.exists(self._spec_xlsx_path):
                self._spec_last_mtime = os.path.getmtime(self._spec_xlsx_path)
        except Exception:
            pass
        try:
            self.after(30000, self._spec_watch_tick)
        except Exception:
            pass

    def _spec_watch_tick(self):
        try:
            import os
            if os.path.exists(self._spec_xlsx_path):
                cur = os.path.getmtime(self._spec_xlsx_path)
                last = getattr(self, "_spec_last_mtime", 0.0)
                if last and cur > last:
                    self.load_embroidery_specs()
                    self._spec_last_mtime = cur
                    try:
                        self.perform_checks()
                    except Exception:
                        pass
                    try:
                        ToastNotification(self, "✅ Spec vừa được cập nhật từ Excel", "Hệ thống")
                    except Exception:
                        pass
        except Exception:
            pass
        try:
            self.after(30000, self._spec_watch_tick)
        except Exception:
            pass


    def prepare_paths_for_current_row(self, create_dirs=True):
        if self.df is None or not (0 <= self.current_row_index < len(self.df)): raise ValueError("Dữ liệu không hợp lệ hoặc chưa được tải.")
        row = self.df.iloc[self.current_row_index]
        po_raw = str(row.get('PO', ''))
        if not po_raw: raise ValueError("Thiếu thông tin 'PO' trong dữ liệu.")
        po_base_name = re.sub(r'-\d+$', '', po_raw)

        output_folder = os.path.join(os.path.expanduser('~'), 'Desktop', datetime.now().strftime('%Y-%m-%d'), "1, Embroider", po_base_name)
        if create_dirs: os.makedirs(output_folder, exist_ok=True)
        return output_folder, str(row.get('Item ID', ''))

    def copy_to_clipboard(self, text_to_copy):
        try:
            pyperclip.copy(text_to_copy)
        except Exception as e:
            self.show_error_message("Lỗi", f"Không thể sao chép: {e}")
    
    def _default_settings(self):
        return {
            "csv_folder": r"D:\DATA",
            "customize_panel": {
                "enabled": False,
                "geometry": "",
                "theme": "dark"
            },
            "artwork_viewer": {
                "enabled": False,
                "geometry": "",
                "theme": "dark"
            }
        }

    def _schedule_settings_save(self):
        if self._settings_save_job:
            try:
                self.after_cancel(self._settings_save_job)
            except Exception:
                pass
        self._settings_save_job = self.after(600, self.save_settings)

    def load_settings(self):
        defaults = self._default_settings()
        self.settings_file = resource_path("settings.json")
        loaded_data = {}
        try:
            if os.path.exists(self.settings_file):
                with open(self.settings_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, dict):
                        loaded_data = data
        except Exception as e:
            print(f"Lỗi đọc settings, sử dụng mặc định: {e}")
        self.settings_data = defaults
        self.settings_data["csv_folder"] = loaded_data.get("csv_folder", defaults["csv_folder"])
        self.settings_data["customize_panel"].update(loaded_data.get("customize_panel", {}))
        self.settings_data["artwork_viewer"].update(loaded_data.get("artwork_viewer", {}))
        folder = self.settings_data["csv_folder"]
        self.csv_folder_var.set(folder)
        self.csv_display_var.set(os.path.basename(folder) if folder else "Chưa chọn")
        self._refresh_toggle_buttons()

    def save_settings(self):
        try:
            settings_dir = os.path.dirname(sys.executable) if getattr(sys, 'frozen', False) else os.path.abspath(".")
            self.settings_file = os.path.join(settings_dir, "settings.json")
            self.settings_data["csv_folder"] = self.csv_folder_var.get()
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(self.settings_data, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"Không thể lưu cài đặt: {e}")
        finally:
            if self._settings_save_job:
                try:
                    self.after_cancel(self._settings_save_job)
                except Exception:
                    pass
                self._settings_save_job = None

    def start_csv_loading_thread(self):
        self.save_settings()
        folder_path = self.csv_folder_var.get()
        if not os.path.isdir(folder_path):
            self.show_error_message("Lỗi", f"Thư mục không tồn tại:\n{folder_path}")
            return
        self.set_ui_state(is_loading=True)
        self.page_info_var.set("...")
        for w in self.details_content_frame.winfo_children(): w.destroy()
        ttk.Label(self.details_content_frame, text=f"Đang tìm CSV...").pack(expand=True, padx=10)
        threading.Thread(target=self.load_latest_csv_threaded, args=(folder_path,), daemon=True).start()

    def check_duplicate_sizes(self, df):
        """Kiểm tra kích thước trùng lặp trong CSV dựa trên file tham chiếu"""
        try:
            # Đường dẫn file tham chiếu
            ref_file = r"c:\Users\Tx840\Desktop\checkSIZEEMBROIDER.txt"
            if not os.path.exists(ref_file):
                return None  # Không có file tham chiếu, bỏ qua kiểm tra
            
            # Đọc file tham chiếu và parse dữ liệu
            product_sizes = {}  # {product_name: {size: [positions]}}
            current_products = []  # Danh sách sản phẩm hiện tại (có thể nhiều sản phẩm dùng chung bảng)
            
            with open(ref_file, 'r', encoding='utf-8', errors='ignore') as f:
                lines = f.readlines()
            
            if not lines:
                return None
            
            # Parse dòng đầu tiên để lấy danh sách sản phẩm
            first_line = lines[0].strip()
            if first_line and '+' in first_line:
                # Tách các sản phẩm bằng dấu +
                products = [p.strip() for p in first_line.split('+') if p.strip()]
                current_products = products
                # Khởi tạo dictionary cho tất cả sản phẩm
                for product in products:
                    if product not in product_sizes:
                        product_sizes[product] = {}
            
            i = 1  # Bắt đầu từ dòng thứ 2
            while i < len(lines):
                line = lines[i].strip()
                
                # Kiểm tra xem có phải là tên sản phẩm mới không (dòng riêng, không có tab)
                if line and '\t' not in line and 'Vị trí' not in line and 'Cost' not in line:
                    # Đây là tên sản phẩm mới
                    current_products = [line]
                    if line not in product_sizes:
                        product_sizes[line] = {}
                    i += 1
                    continue
                
                # Bỏ qua dòng header "Vị trí	Cost	Size..."
                if 'Vị trí' in line and 'Size' in line:
                    i += 1
                    continue
                
                # Parse dòng dữ liệu size
                if current_products and '\t' in line:
                    parts = line.split('\t')
                    # Lấy các phần không rỗng
                    non_empty_parts = [p.strip() for p in parts if p.strip()]
                    
                    if len(non_empty_parts) >= 2:
                        # Tìm position (cột đầu tiên có giá trị)
                        position = ''
                        size = ''
                        cost_idx = -1
                        
                        # Tìm vị trí của các cột
                        for idx, part in enumerate(parts):
                            part_stripped = part.strip()
                            if part_stripped:
                                if not position:
                                    # Cột đầu tiên không rỗng là position
                                    position = part_stripped
                                elif cost_idx == -1 and part_stripped.isdigit():
                                    # Cột có số là cost
                                    cost_idx = idx
                                elif cost_idx != -1 and idx == cost_idx + 1:
                                    # Cột sau cost là size
                                    size = part_stripped
                                    break
                        
                        # Nếu position rỗng, lấy từ dòng trước (tiếp tục của bảng trước)
                        if not position and i > 0:
                            # Tìm dòng trước có position
                            for j in range(i-1, max(0, i-10), -1):
                                prev_line = lines[j].strip()
                                if prev_line and '\t' in prev_line:
                                    prev_parts = prev_line.split('\t')
                                    if prev_parts and prev_parts[0].strip() and 'Vị trí' not in prev_parts[0]:
                                        position = prev_parts[0].strip()
                                        break
                        
                        if size and size.upper() not in ['ALL', ''] and position:
                            # Thêm size vào tất cả sản phẩm hiện tại
                            for product in current_products:
                                if product not in product_sizes:
                                    product_sizes[product] = {}
                                if size not in product_sizes[product]:
                                    product_sizes[product][size] = []
                                if position not in product_sizes[product][size]:
                                    product_sizes[product][size].append(position)
                
                i += 1
            
            # Kiểm tra duplicate sizes trong CSV
            duplicates_found = []
            
            if 'Product Name' in df.columns and 'Size' in df.columns:
                # Lấy danh sách sản phẩm và size từ CSV
                csv_products = df['Product Name'].dropna().unique()
                
                for product_name in csv_products:
                    product_str = str(product_name).strip()
                    
                    # Tìm sản phẩm khớp trong file tham chiếu (tìm phần khớp)
                    matched_product = None
                    for ref_product in product_sizes.keys():
                        # Kiểm tra khớp chính xác hoặc khớp một phần
                        if product_str == ref_product or product_str in ref_product or ref_product in product_str:
                            matched_product = ref_product
                            break
                    
                    if matched_product:
                        # Lấy các size của sản phẩm này trong CSV
                        product_df = df[df['Product Name'] == product_name]
                        sizes_in_csv = product_df['Size'].dropna().unique()
                        
                        for size in sizes_in_csv:
                            size_str = str(size).strip()
                            
                            # Kiểm tra trong file tham chiếu
                            if size_str in product_sizes[matched_product]:
                                positions = product_sizes[matched_product][size_str]
                                if len(positions) > 1:
                                    # Có nhiều vị trí cho cùng một size
                                    count_in_csv = len(product_df[product_df['Size'] == size])
                                    duplicates_found.append({
                                        'product': product_str,
                                        'size': size_str,
                                        'positions': positions,
                                        'count_in_csv': int(count_in_csv)
                                    })
            
            return duplicates_found if duplicates_found else None
            
        except Exception as e:
            print(f"Lỗi khi kiểm tra duplicate sizes: {e}")
            import traceback
            traceback.print_exc()
            return None

    def load_latest_csv_threaded(self, folder_path):
        try:
            # Tối ưu: sử dụng getmtime thay vì getctime (chính xác hơn)
            csv_files = []
            for f in os.listdir(folder_path):
                if f.lower().endswith('.csv'):
                    file_path = os.path.join(folder_path, f)
                    try:
                        mtime = os.path.getmtime(file_path)
                        csv_files.append((file_path, mtime))
                    except Exception:
                        continue
            
            if not csv_files: 
                raise FileNotFoundError("Không tìm thấy file CSV nào trong thư mục.")
            
            # Tìm file mới nhất
            latest_file = max(csv_files, key=lambda x: x[1])[0]
            
            # Đọc CSV với tối ưu hóa
            self.df = pd.read_csv(latest_file, low_memory=False).fillna('')
            self.current_row_index = 0
            
            # Kiểm tra kích thước trùng lặp
            duplicates = self.check_duplicate_sizes(self.df)
            if duplicates:
                # Tạo thông báo về các duplicate
                message_parts = []
                for dup in duplicates[:5]:  # Chỉ hiển thị 5 sản phẩm đầu tiên
                    positions_str = ", ".join(dup['positions'])
                    message_parts.append(f"• {dup['product']} - Size {dup['size']} (Vị trí: {positions_str})")
                
                if len(duplicates) > 5:
                    message_parts.append(f"\n... và {len(duplicates) - 5} sản phẩm khác")
                
                message = "Phát hiện kích thước trùng lặp:\n\n" + "\n".join(message_parts)
                # Sử dụng closure đúng cách để tránh lỗi
                def show_duplicate_warning():
                    ToastNotification(
                        self, 
                        "⚠️ Cảnh báo kích thước trùng lặp", 
                        message, 
                        duration=8000, 
                        notification_type="warning"
                    )
                self.after(0, show_duplicate_warning)
            
            # Clear cache khi load file mới (tối ưu: chỉ clear một phần)
            # Giữ lại cache PDF nếu có thể
            keys_to_remove = [k for k in self._file_check_cache.keys() if "stitches|" not in str(k)]
            for k in keys_to_remove:
                self._file_check_cache.pop(k, None)
                self._file_check_cache_time.pop(k, None)
            
            self.after(0, self.update_gui_after_load, True, os.path.basename(latest_file))
        except Exception as e:
            self.df = None
            self.after(0, self.update_gui_after_load, False, e)

    def update_gui_after_load(self, success, result=None):
        if success:
            self.csv_display_var.set(result); self.display_row(self.current_row_index)
        else:
            for w in self.details_content_frame.winfo_children(): w.destroy()
            ttk.Label(self.details_content_frame, text="Tải thất bại.", font=("Segoe UI", 10, "bold")).pack()
            self.page_info_var.set("Lỗi")
            self.show_error_message("Lỗi Tải File", f"Không thể tải và đọc file CSV.\nLỗi: {result}")
            print(f"Lỗi Tải File: {result}")
        self.set_ui_state(is_loading=False)

    def copy_item_id_with_task(self):
        text_to_copy = self.get_current_filename_base()
        if text_to_copy: self.copy_to_clipboard(text_to_copy)

    def open_asin_link(self):
        if self.df is None or not (0 <= self.current_row_index < len(self.df)): return
        row = self.df.iloc[self.current_row_index]
        asin = row.get('ASIN')
        if asin and pd.notna(asin): webbrowser.open(f"https.www.amazon.com/dp/{asin}")
        else: self.show_error_message("Thông báo", "Không có thông tin ASIN.")

    def update_final_filename(self, colors=None, *args):
        base_name = self.get_current_filename_base()
        if not base_name: self.final_filename_var.set(""); return
        if colors is not None: final_name = f"{base_name}{colors}.png"
        else: final_name = f"{base_name}[+màu].png" if self.add_color_var.get() else f"{base_name}.png"
        self.final_filename_var.set(final_name)

    def _cleanup_cache(self):
        """Dọn dẹp cache cũ để tiết kiệm memory (tối ưu)"""
        try:
            current_time = time.time()
            if current_time - self._last_cache_cleanup < self._cache_cleanup_interval:
                self.after(int(self._cache_cleanup_interval * 1000), self._cleanup_cache)
                return
            
            self._last_cache_cleanup = current_time
            
            # Cleanup file check cache
            keys_to_remove = []
            for key, cache_time in self._file_check_cache_time.items():
                if current_time - cache_time > self._cache_timeout * 2:  # Xóa cache cũ hơn 2 lần timeout
                    keys_to_remove.append(key)
            for key in keys_to_remove:
                self._file_check_cache.pop(key, None)
                self._file_check_cache_time.pop(key, None)
            
            # Cleanup PDF cache
            pdf_keys_to_remove = []
            for key, cache_time in self._pdf_cache_time.items():
                if current_time - cache_time > self._pdf_cache_timeout * 2:
                    pdf_keys_to_remove.append(key)
            for key in pdf_keys_to_remove:
                self._pdf_cache.pop(key, None)
                self._pdf_cache_time.pop(key, None)
            
            # Schedule next cleanup
            self.after(int(self._cache_cleanup_interval * 1000), self._cleanup_cache)
        except Exception:
            pass
    
    def _toast_current_size(self):
        try:
            if self.df is None or not (0 <= self.current_row_index < len(self.df)): return
            row = self.df.iloc[self.current_row_index]
            product = str(row.get("Product Name","")).strip()
            size = str(row.get("Size","")).strip()
            if not product or not size: return
            key = f"{product}|{size}|{self.current_row_index}"
            if getattr(self, "_last_size_toast_key", None) == key: return
            self._last_size_toast_key = key
            ToastNotification(self, f"SP: {product}  |  Size: {size}", "Thông báo", duration=2500, notification_type="info")
        except Exception:
            pass

# --- KHỞI CHẠY VÀ LOGIC ĐĂNG NHẬP (ĐÃ CẬP NHẬT) ---
def launch_main_app(user_data):
    """Hàm này khởi chạy ứng dụng chính (App) từ tx14.py"""
    app = App(user_data)
    app.mainloop()

if __name__ == "__main__":

    # 1. Kiểm tra xem key đã được điền chưa
    if not SERVICE_ACCOUNT_INFO or "type" not in SERVICE_ACCOUNT_INFO:
        root = tk.Tk()
        root.withdraw()
        # Đã sửa thành tk.messagebox.showerror:
        tk.messagebox.showerror(
            "Lỗi Cấu Hình",
            "Biến SERVICE_ACCOUNT_INFO trong code đang bị trống.\n"
            "Vui lòng dán nội dung file credentials.json (MỚI) vào."
        )
        root.destroy()
        sys.exit(1)

    # 2. Thử tự động đăng nhập (sử dụng hàm từ login.py)
    user_info = attempt_auto_login()

    if user_info == "exit":
        sys.exit()

    # 3. Quyết định khởi chạy
    if user_info:
        # Tự động đăng nhập thành công -> Khởi chạy App chính
        launch_main_app(user_info)
    else:
        # Tự động đăng nhập thất bại -> Hiển thị cửa sổ LoginWindow (từ login.py)
        login_app = LoginWindow()
        login_app.mainloop()