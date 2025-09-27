import pytesseract
import pyautogui
from openpyxl import load_workbook
import tkinter as tk
import os
import sys
import pandas as pd
import cv2
import numpy as np
from fuzzywuzzy import fuzz
import requests
from io import StringIO
import time

base_path = os.path.dirname(os.path.abspath(__file__))
file_path = os.path.join(base_path, "uma.xlsx")

# Google Sheets Database Class
class UmaMusumeGoogleSheetsDB:
    def __init__(self):
        self.spreadsheet_id = "14unK4D4bl0mSxn05ZeuY8paGeBNrN_heNwYdylqUsDs"
        # Map tên sheet sang GID (lấy từ URL thực tế)
        self.sheet_gids = {
            "Uma Musume": "1544688980",     # https://...#gid=1544688980
            "Support Card": "433615529",    # https://...#gid=433615529  
            "Same event": "1366664113"      # https://...#gid=1366664113
        }
        self.cache = {}
        self.cache_time = {}
        self.cache_duration = 300  # 5 phút
        
    def get_sheet_data(self, sheet_name, use_cache=True):
        current_time = time.time()
        
        if (use_cache and 
            sheet_name in self.cache and
            current_time - self.cache_time.get(sheet_name, 0) < self.cache_duration):
            return self.cache[sheet_name]
        
        # Kiểm tra xem có GID cho sheet này không
        if sheet_name not in self.sheet_gids:
            print(f"❌ Không tìm thấy GID cho sheet: {sheet_name}")
            return None
            
        gid = self.sheet_gids[sheet_name]
        # URL với GID cụ thể cho từng sheet
        sheet_url = f"https://docs.google.com/spreadsheets/d/{self.spreadsheet_id}/export?format=csv&gid={gid}"
        
        try:
            response = requests.get(sheet_url, timeout=10)
            response.raise_for_status()
            
            csv_data = StringIO(response.text)
            df = pd.read_csv(csv_data, header=None)
            
            self.cache[sheet_name] = df
            self.cache_time[sheet_name] = current_time
            
            print(f"✅ Loaded {sheet_name} from Google Sheets (GID: {gid})")
            return df
        except Exception as e:
            print(f"❌ Lỗi load {sheet_name}: {e}")
            return None

# Khởi tạo database
try:
    google_db = UmaMusumeGoogleSheetsDB()
    USE_GOOGLE_SHEETS = True
    print("✅ Google Sheets Database ready")
except Exception as e:
    USE_GOOGLE_SHEETS = False
    print(f"❌ Google Sheets not available, falling back to Excel: {e}")

tesseract_path = (
    os.path.join(sys._MEIPASS, "tesseract", "tesseract.exe")
    if hasattr(sys, "_MEIPASS")
    else os.path.join(base_path, "tesseract", "tesseract.exe")
)
tessdata_path = (
    os.path.join(sys._MEIPASS, "tesseract", "tessdata")
    if hasattr(sys, "_MEIPASS")
    else os.path.join(base_path, "tesseract", "tessdata")
)

pytesseract.pytesseract.tesseract_cmd = tesseract_path
os.environ["TESSDATA_PREFIX"] = tessdata_path

root = tk.Tk()
root.title("Event")
root.geometry("500x600+1000+80")
root.configure(bg="white")

# Khung chứa canvas + scrollbar
frame = tk.Frame(root, bg="white")
frame.pack(fill="both", expand=True)

# Canvas
canvas = tk.Canvas(frame, bg="white", highlightthickness=0)
canvas.pack(side="left", fill="both", expand=True)

# Thanh cuộn dọc
scroll_y = tk.Scrollbar(frame, orient="vertical", command=canvas.yview)
scroll_y.pack(side="right", fill="y")

# Thanh cuộn ngang
scroll_x = tk.Scrollbar(root, orient="horizontal", command=canvas.xview)
scroll_x.pack(side="bottom", fill="x")

canvas.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

# Frame trong canvas để chứa Label
inner_frame = tk.Frame(canvas, bg="white")
# anchor "nw" để toán scrollregion chính xác
canvas_window = canvas.create_window((0, 0), window=inner_frame, anchor="nw")

# Label chính (justify left, có wraplength để tránh tính toán kích thước sai)
label = tk.Label(
    inner_frame,
    text="",
    font=("Consolas", 12),
    justify="left",
    wraplength=460,  # điều chỉnh theo width của window (500 - padding)
    bg="white",
    fg="black"
)
label.pack(fill="both", expand=True, padx=4, pady=4)

def update_scrollregion(event=None):
    # cập nhật vùng cuộn dựa trên bbox
    canvas.configure(scrollregion=canvas.bbox("all"))
    # đảm bảo window bên trong có cùng width với canvas để wrap hoạt động đúng
    try:
        canvas.itemconfig(canvas_window, width=canvas.winfo_width())
    except Exception:
        pass

# Cập nhật khi inner_frame hoặc canvas thay đổi kích thước
inner_frame.bind("<Configure>", update_scrollregion)
canvas.bind("<Configure>", update_scrollregion)

# Delay đặt topmost để tránh hiện tượng trắng/đơ lúc khởi tạo
root.after(150, lambda: root.attributes("-topmost", True))

# Biến toàn cục lưu range và dữ liệu string
detected_range = None
detected_string = None



def process_sheet1(text):
    global detected_range, detected_string

    # Sử dụng Google Sheets nếu có, nếu không fallback về Excel
    if USE_GOOGLE_SHEETS:
        try:
            df = google_db.get_sheet_data("Uma Musume")
            if df is None:
                # Fallback to Excel
                df = pd.read_excel(file_path, sheet_name="Uma Musume", header=None)
        except Exception as e:
            print(f"Google Sheets error, using Excel: {e}")
            df = pd.read_excel(file_path, sheet_name="Uma Musume", header=None)
    else:
        df = pd.read_excel(file_path, sheet_name="Uma Musume", header=None)
    
    # Đảm bảo có đủ cột
    max_cols = min(5, len(df.columns))
    df = df.iloc[:, :max_cols]

    # Nếu đã detect range trước đó -> chỉ quét trong range này
    if detected_range is not None and detected_string:
        start_row, end_row = detected_range
        search_df = df.iloc[start_row : end_row + 1]
    else:
        search_df = df

    for index, row in search_df.iterrows():
        if pd.notna(row.iloc[0]) and str(row.iloc[0]).strip():
            event_name = str(row.iloc[0]).strip().replace("\n", " ")
            score = fuzz.ratio(event_name.lower(), text.lower())

            if score > 85:
                # Nếu lần đầu tìm thấy -> xác định range
                if detected_range is None:
                    start = index
                    end = index

                    # Lên trên
                    while (
                        start > 0
                        and pd.notna(df.iloc[start - 1, 0])
                        and str(df.iloc[start - 1, 0]).strip() != ""
                    ):
                        start -= 1
                    # Xuống dưới
                    while (
                        end + 1 < len(df)
                        and pd.notna(df.iloc[end + 1, 0])
                        and str(df.iloc[end + 1, 0]).strip() != ""
                    ):
                        end += 1

                    detected_range = (start, end)
                    name = df.iloc[start, 0]
                    # Ghép string toàn bộ range
                    detected_string = "\n".join(
                        [
                            " | ".join(
                                [str(cell) for cell in df.iloc[r, :max_cols] if pd.notna(cell)]
                            )
                            for r in range(start, end + 1)
                        ]
                    )
                else:
                    # Nếu đã có detected_range thì lấy tên từ detected_range[0]
                    start = detected_range[0]
                    end = detected_range[1]
                    name = df.iloc[start, 0]
                    # Tái tạo detected_string để hiển thị đầy đủ thông tin
                    detected_string = "\n".join(
                        [
                            " | ".join(
                                [str(cell) for cell in df.iloc[r, :max_cols] if pd.notna(cell)]
                            )
                            for r in range(start, end + 1)
                        ]
                    )

                return {
                    "trainee": name,
                    "event_name": row.iloc[0],
                    "option1": row.iloc[1] if len(row) > 1 and pd.notna(row.iloc[1]) and str(row.iloc[1]) != "0" else "",
                    "option2": row.iloc[2] if len(row) > 2 and pd.notna(row.iloc[2]) and str(row.iloc[2]) != "0" else "",
                    "option3": row.iloc[3] if len(row) > 3 and pd.notna(row.iloc[3]) and str(row.iloc[3]) != "0" else "",
                    "option4": "",
                    "option5": "",
                    "card_name": "",
                    "sheet": "Uma Musume",
                }
    return None


def process_sheet2(text):
    # Sử dụng Google Sheets nếu có, nếu không fallback về Excel
    if USE_GOOGLE_SHEETS:
        try:
            df = google_db.get_sheet_data("Support Card")
            if df is None:
                df = pd.read_excel(file_path, sheet_name="Support Card", header=None)
        except Exception as e:
            print(f"Google Sheets error, using Excel: {e}")
            df = pd.read_excel(file_path, sheet_name="Support Card", header=None)
    else:
        df = pd.read_excel(file_path, sheet_name="Support Card", header=None)
    
    max_cols = min(5, len(df.columns))
    df = df.iloc[:, :max_cols]

    for index, row in df.iterrows():
        if pd.notna(row.iloc[0]) and str(row.iloc[0]).strip():
            event_name = str(row.iloc[0]).strip().replace("\n", " ")
            score = fuzz.ratio(text.lower(), event_name.lower())

            if score > 90:
                start2 = index
                while (
                        start2 > 0
                        and pd.notna(df.iloc[start2 - 1, 0])
                        and str(df.iloc[start2 - 1, 0]).strip() != ""
                    ):
                        start2 -= 1
                name = df.iloc[start2, 0]

                return {
                    "trainee": name,
                    "event_name": row.iloc[0],
                    "option1": row.iloc[1] if len(row) > 1 and pd.notna(row.iloc[1]) and str(row.iloc[1]) != "0" else "",
                    "option2": row.iloc[2] if len(row) > 2 and pd.notna(row.iloc[2]) and str(row.iloc[2]) != "0" else "",
                    "option3": row.iloc[3] if len(row) > 3 and pd.notna(row.iloc[3]) and str(row.iloc[3]) != "0" else "",
                    "option4": "",
                    "option5": "",
                    "card_name": row.iloc[4] if len(row) > 4 and pd.notna(row.iloc[4]) and str(row.iloc[4]) != "0" else "",
                    "sheet": "Support Card",
                }
    return None


def process_sheet3(text):
    # Sử dụng Google Sheets nếu có, nếu không fallback về Excel
    if USE_GOOGLE_SHEETS:
        try:
            df = google_db.get_sheet_data("Same event")
            if df is None:
                df = pd.read_excel(file_path, sheet_name="Same event", header=None)
        except Exception as e:
            print(f"Google Sheets error, using Excel: {e}")
            df = pd.read_excel(file_path, sheet_name="Same event", header=None)
    else:
        df = pd.read_excel(file_path, sheet_name="Same event", header=None)
    
    max_cols = min(7, len(df.columns))
    df = df.iloc[:, :max_cols]

    for index, row in df.iterrows():
        if pd.notna(row.iloc[0]) and str(row.iloc[0]).strip():
            event_name = str(row.iloc[0]).strip().replace("\n", " ")
            score = fuzz.partial_ratio(text.lower(), event_name.lower())
            if score > 88:
                return {
                    "trainee": "",
                    "event_name": row.iloc[0],
                    "option1": row.iloc[1] if len(row) > 1 and pd.notna(row.iloc[1]) and str(row.iloc[1]) != "0" else "",
                    "option2": row.iloc[2] if len(row) > 2 and pd.notna(row.iloc[2]) and str(row.iloc[2]) != "0" else "",
                    "option3": row.iloc[3] if len(row) > 3 and pd.notna(row.iloc[3]) and str(row.iloc[3]) != "0" else "",
                    "option4": row.iloc[4] if len(row) > 4 and pd.notna(row.iloc[4]) and str(row.iloc[4]) != "0" else "",
                    "option5": row.iloc[5] if len(row) > 5 and pd.notna(row.iloc[5]) and str(row.iloc[5]) != "0" else "",
                    "card_name": "",
                    "sheet": "Same event",
                }
    return None


def show_event(event_data, text):
    if not event_data:
        label.config(text="Không tìm thấy sự kiện " + text)
        return
    
    text_to_display = ""
    if event_data["trainee"]:
        text_to_display = f"\n\nTrainee: {event_data['trainee']}"
    text_to_display += f"\n\nEvent: {event_data['event_name']}"
    if event_data["option1"]:
        text_to_display += f"\n\nOption 1: \n{event_data['option1']}"
    if event_data["option2"]:
        text_to_display += f"\n\nOption 2: \n{event_data['option2']}"
    if event_data["option3"]:
        text_to_display += f"\n\nOption 3: \n{event_data['option3']}"
    if event_data["option4"]:
        text_to_display += f"\n\nOption 4: \n{event_data['option4']}"
    if event_data["option5"]:
        text_to_display += f"\n\nOption 5: \n{event_data['option5']}"
    if event_data["card_name"]:
        text_to_display += f"\n\nCard name: \n{event_data['card_name']}"
    text_to_display += f"\n\nSheet: {event_data['sheet']}"
    text_to_display += f"\n\n(Ấn chuột phải để reset)"
    label.config(text=text_to_display)


def event(event=None):
    screen_w, screen_h = pyautogui.size()

    x_percent = 0.125
    y_percent = 0.1806
    w_percent = 0.1901
    h_percent = 0.0481


    x = int(screen_w * x_percent)
    y = int(screen_h * y_percent)
    w = int(screen_w * w_percent)
    h = int(screen_h * h_percent)

    x2_percent = 0.2552
    y2_percent = 0.1481
    w2_percent = 0.0443
    h2_percent = 0.0324

    x2 = int(screen_w * x2_percent)
    y2 = int(screen_h * y2_percent)
    w2 = int(screen_w * w2_percent)
    h2 = int(screen_h * h2_percent)

    screenshot = pyautogui.screenshot(region=(x, y, w, h))
    screenshot2 = pyautogui.screenshot(region=(x2, y2, w2, h2))
    screenshot.save("uma_musume/screenshot/screenshot.png")
    screenshot2.save("uma_musume/screenshot/screenshot2.png")

    img_cv1 = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
    gray1 = cv2.cvtColor(img_cv1, cv2.COLOR_BGR2GRAY)
    text1 = pytesseract.image_to_string(gray1, lang="eng", config="--psm 3")
    text1 = (
        text1.replace("\n", " ")
        .replace("\r", "")
        .replace("\x0c", "")
        .replace("[", "")
        .replace("]", "")
        .strip()
    )

    img_cv2 = cv2.cvtColor(np.array(screenshot2), cv2.COLOR_RGB2BGR)
    gray2 = cv2.cvtColor(img_cv2, cv2.COLOR_BGR2GRAY)
    text2 = pytesseract.image_to_string(gray2  , lang="eng", config="--psm 7")
    text2 = (
        text2.replace("»", "")
        .replace("D", ">")
        .replace("❯", ">")
    )

    if text2 in [">", ">>", ">>>"]:
        text2 = ">>>"
    else:
        text2 = ""


        
    text = text2 + " " + text1
    try:
        event_data = process_sheet3(text)
        if not event_data:
            event_data = process_sheet1(text)
            if not event_data:
                event_data = process_sheet2(text)
    

        show_event(event_data, text)

    except Exception as e:
        label.config(text=f"Lỗi không tìm thấy:" + text)


def delete(delete=None):
    global detected_range, detected_string
    detected_range = None
    detected_string = ""
    label.config(text="Đã reset")


root.bind("<Button-1>", event)
root.bind("<Button-3>", delete)
root.mainloop()