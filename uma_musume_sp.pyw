# Uma Musume Event Helper - Simplified Version
import tkinter as tk
from tkinter import messagebox
import os
import sys
import subprocess
import threading
import json
import time

def check_and_install_dependencies():
    """Check and automatically install required dependencies"""
    required_packages = {
        'pytesseract': 'pytesseract',
        'pyautogui': 'pyautogui',
        'pandas': 'pandas',
        'cv2': 'opencv-python',
        'numpy': 'numpy',
        'fuzzywuzzy': 'fuzzywuzzy[speedup]',  # speedup version includes python-Levenshtein
        'pynput': 'pynput'
    }
    
    missing_packages = []
    
    # Check each package
    for import_name, pip_name in required_packages.items():
        try:
            if import_name == 'cv2':
                import cv2
            elif import_name == 'numpy':
                import numpy
            elif import_name == 'pandas':
                import pandas
            elif import_name == 'pytesseract':
                import pytesseract
            elif import_name == 'pyautogui':
                import pyautogui
            elif import_name == 'fuzzywuzzy':
                from fuzzywuzzy import fuzz
            elif import_name == 'pynput':
                from pynput import mouse
                
            print(f"✅ {import_name} - OK")
        except ImportError:
            print(f"❌ {import_name} - Missing")
            missing_packages.append((import_name, pip_name))
    
    # Install missing packages
    if missing_packages:
        install_message = "Một số thư viện cần thiết chưa được cài đặt:\n\n"
        for import_name, pip_name in missing_packages:
            install_message += f"• {import_name}\n"
        install_message += "\nBạn có muốn tự động cài đặt không?"
        
        response = messagebox.askyesno("Cần cài đặt thư viện", install_message)
        
        if response:
            progress_window = tk.Toplevel()
            progress_window.title("Đang cài đặt thư viện...")
            progress_window.geometry("400x200")
            progress_window.configure(bg="white")
            progress_window.attributes('-topmost', True)
            
            # Center the progress window
            progress_window.update_idletasks()
            x = (progress_window.winfo_screenwidth() // 2) - (200)
            y = (progress_window.winfo_screenheight() // 2) - (100)
            progress_window.geometry(f"400x200+{x}+{y}")
            
            progress_label = tk.Label(progress_window, text="Đang kiểm tra pip...", 
                                    font=("Arial", 12), bg="white")
            progress_label.pack(pady=30)
            
            log_text = tk.Text(progress_window, height=6, width=45, 
                             font=("Consolas", 9))
            log_text.pack(pady=10, padx=20)
            
            progress_window.update()
            
            def install_packages():
                try:
                    # Ensure pip is up to date
                    log_text.insert(tk.END, "Updating pip...\n")
                    log_text.update()
                    
                    result = subprocess.run([sys.executable, "-m", "pip", "install", "--upgrade", "pip"], 
                                          capture_output=True, text=True, timeout=60)
                    
                    if result.returncode == 0:
                        log_text.insert(tk.END, "✅ Pip updated\n")
                    else:
                        log_text.insert(tk.END, "⚠️ Pip update warning (continuing...)\n")
                    
                    log_text.update()
                    
                    # Install each missing package
                    success_count = 0
                    for import_name, pip_name in missing_packages:
                        progress_label.config(text=f"Đang cài đặt {import_name}...")
                        log_text.insert(tk.END, f"\nInstalling {pip_name}...\n")
                        log_text.update()
                        
                        try:
                            result = subprocess.run([sys.executable, "-m", "pip", "install", pip_name], 
                                                  capture_output=True, text=True, timeout=120)
                            
                            if result.returncode == 0:
                                log_text.insert(tk.END, f"✅ {import_name} installed\n")
                                success_count += 1
                            else:
                                log_text.insert(tk.END, f"❌ {import_name} failed: {result.stderr[:100]}\n")
                                
                        except subprocess.TimeoutExpired:
                            log_text.insert(tk.END, f"⏱️ {import_name} timed out\n")
                        except Exception as e:
                            log_text.insert(tk.END, f"❌ {import_name} error: {str(e)[:50]}\n")
                        
                        log_text.see(tk.END)
                        log_text.update()
                    
                    # Final status
                    if success_count == len(missing_packages):
                        progress_label.config(text="✅ Cài đặt hoàn tất!")
                        log_text.insert(tk.END, f"\n🎉 All packages installed successfully!\n")
                        
                        # Success dialog
                        def show_success_and_restart():
                            progress_window.destroy()
                            result = messagebox.askyesno("Thành công!", 
                                                       "🎉 Tất cả thư viện đã được cài đặt thành công!\n\n"
                                                       "Bạn có muốn khởi động lại ứng dụng ngay bây giờ không?\n\n"
                                                       "(Nếu chọn 'Không', vui lòng khởi động lại thủ công)")
                            if result:
                                # Restart application
                                python_exe = sys.executable
                                script_path = __file__
                                subprocess.Popen([python_exe, script_path])
                                sys.exit()
                        
                        # Add restart button
                        restart_btn = tk.Button(progress_window, text="Khởi động lại", 
                                              command=show_success_and_restart,
                                              font=("Arial", 10), bg="lightgreen")
                        restart_btn.pack(pady=5)
                        
                    else:
                        progress_label.config(text="⚠️ Một số thư viện cài đặt thất bại")
                        log_text.insert(tk.END, f"\n⚠️ {success_count}/{len(missing_packages)} packages installed\n")
                        
                        def show_partial_success():
                            progress_window.destroy()
                            messagebox.showwarning("Cài đặt một phần", 
                                                 f"⚠️ Chỉ cài đặt được {success_count}/{len(missing_packages)} thư viện.\n\n"
                                                 "Các nguyên nhân có thể:\n"
                                                 "• Không có kết nối internet\n"
                                                 "• Quyền truy cập bị hạn chế\n"
                                                 "• Phiên bản Python không tương thích\n\n"
                                                 "Bạn có thể thử:\n"
                                                 "1. Khởi động lại ứng dụng để thử lại\n"
                                                 "2. Cài đặt thủ công bằng pip")
                        
                        partial_btn = tk.Button(progress_window, text="OK", 
                                              command=show_partial_success,
                                              font=("Arial", 10), bg="orange")
                        partial_btn.pack(pady=5)
                    
                except Exception as e:
                    progress_label.config(text="❌ Lỗi trong quá trình cài đặt")
                    log_text.insert(tk.END, f"\nError: {str(e)}\n")
                    messagebox.showerror("Lỗi", f"Có lỗi xảy ra: {str(e)}")
                
                # Close button
                close_btn = tk.Button(progress_window, text="Đóng", 
                                    command=progress_window.destroy,
                                    font=("Arial", 10), bg="lightcoral")
                close_btn.pack(pady=10)
            
            # Run installation in thread to prevent UI freezing
            install_thread = threading.Thread(target=install_packages, daemon=True)
            install_thread.start()
            
            return False  # Return False to indicate installation needed
        else:
            # User declined installation - show manual installation guide
            def show_manual_guide():
                guide_window = tk.Toplevel()
                guide_window.title("Hướng dẫn cài đặt thủ công")
                guide_window.geometry("500x400")
                guide_window.configure(bg="white")
                guide_window.attributes('-topmost', True)
                
                # Center window
                guide_window.update_idletasks()
                x = (guide_window.winfo_screenwidth() // 2) - (250)
                y = (guide_window.winfo_screenheight() // 2) - (200)
                guide_window.geometry(f"500x400+{x}+{y}")
                
                title_label = tk.Label(guide_window, text="📋 Hướng dẫn cài đặt thủ công", 
                                     font=("Arial", 14, "bold"), bg="white", fg="darkblue")
                title_label.pack(pady=15)
                
                guide_text = tk.Text(guide_window, height=18, width=55, 
                                   font=("Consolas", 10), wrap=tk.WORD)
                guide_text.pack(pady=10, padx=20)
                
                # Create installation guide
                pip_commands = []
                for import_name, pip_name in missing_packages:
                    pip_commands.append(f"pip install {pip_name}")
                
                manual_guide = f"""Để chạy ứng dụng này, bạn cần cài đặt các thư viện sau:

{'=' * 50}
CÁCH 1: Sử dụng Command Prompt (CMD)
{'=' * 50}
1. Nhấn Win + R, gõ 'cmd' và nhấn Enter
2. Chạy từng lệnh sau:

{chr(10).join(pip_commands)}

{'=' * 50}
CÁCH 2: Cài đặt một lần tất cả
{'=' * 50}
Chạy lệnh sau:
pip install {' '.join([pip_name for _, pip_name in missing_packages])}

{'=' * 50}
LƯU Ý:
{'=' * 50}
• Đảm bảo có kết nối internet
• Nếu gặp lỗi quyền, thử thêm --user:
  pip install --user [tên thư viện]
• Nếu có nhiều Python, dùng:
  python -m pip install [tên thư viện]

Sau khi cài xong, khởi động lại ứng dụng này."""
                
                guide_text.insert("1.0", manual_guide)
                guide_text.config(state="disabled")
                
                # Copy button for convenience
                def copy_commands():
                    import tkinter.messagebox
                    all_commands = "pip install " + " ".join([pip_name for _, pip_name in missing_packages])
                    guide_window.clipboard_clear()
                    guide_window.clipboard_append(all_commands)
                    tkinter.messagebox.showinfo("Đã sao chép!", f"Đã sao chép lệnh vào clipboard:\n\n{all_commands}")
                
                button_frame = tk.Frame(guide_window, bg="white")
                button_frame.pack(pady=10)
                
                copy_btn = tk.Button(button_frame, text="📋 Sao chép lệnh", 
                                   command=copy_commands,
                                   font=("Arial", 10), bg="lightblue")
                copy_btn.pack(side="left", padx=10)
                
                close_btn = tk.Button(button_frame, text="Đóng", 
                                    command=guide_window.destroy,
                                    font=("Arial", 10), bg="lightcoral")
                close_btn.pack(side="left", padx=10)
            
            show_manual_guide()
            return False
    
    return True  # All packages available

# Try to import all required packages after dependency check
try:
    import pytesseract
    import pyautogui
    import pandas as pd
    import cv2
    import numpy as np
    from fuzzywuzzy import fuzz
    from pynput import mouse
except ImportError as e:
    print(f"Import error: {e}")
    # This will be handled by the dependency checker

# Configuration
base_path = os.path.dirname(os.path.abspath(__file__))
data_path = os.path.join(base_path, "data")
regions_config_file = os.path.join(data_path, "regions_config.json")

# Global state
current_mode = "menu"
setup_points = []
regions = {}
root = None
main_frame = None
setup_listener_thread = None
is_listening = False

# Drag selection variables (replace SPACE key approach)
drag_start = None
drag_end = None
is_dragging = False
mouse_listener = None

# Scrollable canvas variables (for event mode)
canvas = None
scroll_y = None
inner_frame = None
canvas_window = None

# Event detection variables (like original)
detected_range = None
detected_string = None

def setup_tesseract():
    """Setup Tesseract OCR"""
    try:
        tesseract_path = os.path.join(base_path, "tesseract", "tesseract.exe")
        tessdata_path = os.path.join(base_path, "tesseract", "tessdata")
        
        if os.path.exists(tesseract_path):
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
            os.environ["TESSDATA_PREFIX"] = tessdata_path
            print("✅ Using local Tesseract")
        else:
            # Try to use system tesseract
            print("⚠️ Local tesseract not found, trying system tesseract...")
            # Let pytesseract use default system installation
            
    except Exception as e:
        print(f"⚠️ Tesseract setup warning: {e}")
        print("OCR functionality may be limited")

def start_auto_sync():
    """Background database sync"""
    def run_sync():
        try:
            sync_script = os.path.join(base_path, "database_clone.pyw")
            if os.path.exists(sync_script):
                print("Auto-syncing database...")
                subprocess.run([sys.executable, sync_script, "sync"], 
                             capture_output=True, text=True)
                print("Database sync completed")
        except Exception as e:
            print(f"Auto-sync error: {e}")
    
    sync_thread = threading.Thread(target=run_sync, daemon=True)
    sync_thread.start()

def load_regions():
    """Load region configuration"""
    global regions
    try:
        if os.path.exists(regions_config_file):
            with open(regions_config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
            if 'regions' in config and config['regions']:
                regions = config['regions']
                return True
    except Exception as e:
        print(f"Error loading regions: {e}")
    regions = {}
    return False

def save_regions(region_data):
    """Save region configuration"""
    try:
        if not os.path.exists(data_path):
            os.makedirs(data_path)
        
        config_data = {
            "regions": {"region1": region_data},
            "created_at": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        
        with open(regions_config_file, 'w', encoding='utf-8') as f:
            json.dump(config_data, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Error saving regions: {e}")
        return False

def clear_frame():
    """Clear main frame"""
    if main_frame:
        for widget in main_frame.winfo_children():
            widget.destroy()

def show_menu():
    """Show main menu"""
    global current_mode, result_label
    current_mode = "menu"
    
    # Unbind event handlers when returning to menu
    try:
        root.unbind("<Button-1>")
    except:
        pass
    
    clear_frame()
    
    # Reset result label reference
    result_label = None
    
    # Title
    title = tk.Label(main_frame, text="Uma Musume Event Helper", 
                    font=("Arial", 18, "bold"), bg="white", fg="darkblue")
    title.pack(pady=30)
    
    # Buttons
    button_frame = tk.Frame(main_frame, bg="white")
    button_frame.pack(pady=50)
    
    setup_btn = tk.Button(button_frame, text="Setup vị trí",
                         command=start_setup_mode, font=("Arial", 14),
                         bg="lightblue", width=25, height=2)
    setup_btn.pack(pady=15)
    
    event_btn = tk.Button(button_frame, text="Event support",
                         command=start_event_mode, font=("Arial", 14),
                         bg="lightgreen", width=25, height=2)
    event_btn.pack(pady=15)
    
    # Status
    status_text = f"Trạng thái: {'Đã xác nhận vị trí' if regions else 'Chưa cấu hình'}"
    status_label = tk.Label(main_frame, text=status_text, font=("Arial", 10), bg="white")
    status_label.pack(pady=20)

def start_setup_mode():
    """Start setup mode for region configuration"""
    global current_mode, setup_points
    current_mode = "setup"
    setup_points = []
    clear_frame()
    
    # Title
    title = tk.Label(main_frame, text="Thiết lập vùng chụp màn hình", 
                    font=("Arial", 16, "bold"), bg="white")
    title.pack(pady=20)
    
    # Simple instruction - no dialog needed
    instructions = """Nhấn và kéo chuột trái để chọn vùng đọc text"""
    
    global instruction_label, coords_label, ocr_result_label, confirm_btn, ocr_text_entry
    instruction_label = tk.Label(main_frame, text=instructions, font=("Arial", 10), 
                                bg="lightyellow", justify="center", wraplength=450)
    instruction_label.pack(pady=20, padx=10)
    
    # Coordinates display  
    coords_label = tk.Label(main_frame, text="Vùng đã chọn: Chưa chọn",
                           font=("Courier", 10), bg="lightgray")
    coords_label.pack(pady=10, padx=10, fill="x")
    
    # OCR Result display with edit capability
    ocr_result_label = tk.Label(main_frame, text="Text đọc được: Chưa có",
                               font=("Arial", 10), bg="lightcyan", 
                               wraplength=450, justify="left")
    ocr_result_label.pack(pady=(10,5), padx=10, fill="x")
    
    # Text edit area
    ocr_text_entry = tk.Text(main_frame, height=4, font=("Arial", 10), 
                            wrap="word", bg="white", state="disabled")
    ocr_text_entry.pack(pady=(5,10), padx=10, fill="x")
    
    # Control buttons
    button_frame = tk.Frame(main_frame, bg="white")
    button_frame.pack(pady=20)
    
    confirm_btn = tk.Button(button_frame, text="Xác nhận", command=confirm_setup,
                           font=("Arial", 12), bg="lightgreen", state="disabled")
    confirm_btn.pack(side="left", padx=10)
    
    reset_btn = tk.Button(button_frame, text="Đặt lại", command=reset_setup,
                         font=("Arial", 12), bg="lightyellow")
    reset_btn.pack(side="left", padx=10)
    
    back_btn = tk.Button(button_frame, text="Quay lại Menu", command=show_menu,
                        font=("Arial", 12), bg="lightcoral")
    back_btn.pack(side="left", padx=10)
    
    # Start drag listener immediately - no dialog
    start_drag_listener()

def start_drag_listener():
    """Start listening for mouse drag events globally"""
    global mouse_listener, is_listening
    is_listening = True
    
    def on_click(x, y, button, pressed):
        global drag_start, drag_end, is_dragging
        
        if button == mouse.Button.left and current_mode == "setup":
            if pressed:  # Mouse down - start drag
                drag_start = (x, y)
                is_dragging = True
                # Update UI immediately
                root.after(0, lambda: update_drag_status(x, y, "start"))
                    
            else:  # Mouse up - end drag
                if is_dragging:
                    drag_end = (x, y)
                    is_dragging = False
                    # Complete drag operation
                    root.after(0, lambda: complete_drag_selection(drag_start, drag_end))
    
    def on_move(x, y):
        # Optional: Show drag progress (can be added later)
        pass
    
    try:
        mouse_listener = mouse.Listener(on_click=on_click, on_move=on_move)
        mouse_listener.start()
    except Exception as e:
        print(f"Drag listener error: {e}")
        instruction_label.config(text="Lỗi: Không thể khởi tạo mouse listener!\n\nVui lòng thử lại")

def update_drag_status(x, y, status):
    """Update UI during drag operation"""
    if status == "start":
        instruction_label.config(
            text=f"🎯 Đang kéo từ ({x}, {y})\n\nKéo đến góc dưới-phải và thả chuột để hoàn thành",
            bg="lightgreen"
        )
        coords_label.config(text=f"Điểm bắt đầu: ({x}, {y}) | Điểm kết thúc: Đang kéo...")

def complete_drag_selection(start_pos, end_pos):
    """Process completed drag selection"""
    global current_region
    
    if not start_pos or not end_pos:
        instruction_label.config(text="❌ Lỗi: Không có tọa độ hợp lệ!\n\nHãy thử lại")
        reset_drag()
        return
    
    x1, y1 = start_pos
    x2, y2 = end_pos
    
    # Calculate region (normalize coordinates)
    x = min(x1, x2)
    y = min(y1, y2)
    w = abs(x2 - x1)
    h = abs(y2 - y1)
    
    
    current_region = {"x": x, "y": y, "w": w, "h": h}
    
    # Update UI
    instruction_label.config(text="✅ Đã chọn vùng thành công!\n\nĐang chụp ảnh và đọc text...", bg="lightblue")
    coords_label.config(text=f"Vùng: x:{x}, y:{y}, w:{w}, h:{h}")
    
    # Stop listening
    stop_drag_listener()
    
    # Perform OCR
    root.after(100, perform_ocr)

def reset_drag():
    """Reset drag state"""
    global drag_start, drag_end, is_dragging
    drag_start = None
    drag_end = None
    is_dragging = False

def stop_drag_listener():
    """Stop the mouse listener"""
    global mouse_listener, is_listening
    is_listening = False
    if mouse_listener:
        mouse_listener.stop()
        mouse_listener = None

def perform_ocr():
    """Perform OCR on the selected region"""
    global current_region
    
    try:
        # Capture screenshot
        screenshot = pyautogui.screenshot(region=(current_region['x'], current_region['y'], 
                                                current_region['w'], current_region['h']))
        
        # Convert to format suitable for OCR
        import numpy as np
        screenshot_np = np.array(screenshot)
        
        # Perform OCR
        try:
            ocr_text = pytesseract.image_to_string(screenshot_np, lang='eng')
            ocr_text = ocr_text.strip()
            if not ocr_text:
                ocr_text = "Không phát hiện được text"
        except Exception as ocr_error:
            ocr_text = f"Lỗi OCR: {str(ocr_error)}"
        
        # Update UI with result
        instruction_label.config(text="✓ Đã chụp thành công!\n\nKiểm tra text bên dưới xem đúng với ảnh chụp không, nếu không xin reset lại")
        ocr_result_label.config(text="Text đọc được:")
        
        # Enable text editing and show OCR result
        ocr_text_entry.config(state="normal")
        ocr_text_entry.delete("1.0", tk.END)
        ocr_text_entry.insert("1.0", ocr_text)
        
        confirm_btn.config(state="normal")
        
    except Exception as e:
        instruction_label.config(text=f"Lỗi khi chụp/đọc text: {str(e)}\n\nHãy thử lại...")
        reset_setup()

def stop_setup_listener():
    """Stop the setup listener - placeholder for compatibility"""
    pass

def reset_setup():
    """Reset setup"""
    global drag_start, drag_end, current_region
    drag_start = None
    drag_end = None
    current_region = None
    stop_drag_listener()  # Stop any running listener
    
    instruction_label.config(text="Đã đặt lại!\n\nNhấn và kéo chuột trái để chọn vùng đọc text", bg="lightyellow")
    coords_label.config(text="Vùng đã chọn: Chưa chọn")
    ocr_result_label.config(text="Text đọc được: Chưa có")
    ocr_text_entry.config(state="normal")
    ocr_text_entry.delete("1.0", tk.END)
    ocr_text_entry.config(state="disabled")
    confirm_btn.config(state="disabled")
    
    # Restart drag listener
    root.after(500, start_drag_listener)

def confirm_setup():
    """Confirm and save setup"""
    global regions, current_region
    if 'current_region' in globals() and current_region:
        # Get the final text from text editor (in case user edited it)
        final_text = ocr_text_entry.get("1.0", tk.END).strip()
        
        if save_regions(current_region):
            regions = {"region1": current_region}
            messagebox.showinfo("Đã xác nhận!", 
                              f"Đã xác nhận vị trí thành công!\n\n" +
                              f"Vùng: ({current_region['x']}, {current_region['y']}) " +
                              f"kích thước {current_region['w']}x{current_region['h']}\n\n" +
                              f"Text cuối cùng:\n{final_text}\n\n" +
                              f"Quay lại menu...")
            show_menu()
        else:
            messagebox.showerror("Lỗi", "Không thể lưu cấu hình!")

def start_event_mode():
    """Start event detection mode"""
    global current_mode, result_label, detected_string, canvas, scroll_y, scroll_x, inner_frame, canvas_window
    
    # Reset detected string
    detected_string = ""
    
    if not regions:
        response = messagebox.askyesno("Cần thiết lập", "Chưa cấu hình vùng chụp!\\n\\nCần thiết lập vùng chụp trước. Muốn thiết lập ngay bây giờ không?")
        if response:
            start_setup_mode()
            return
        else:
            return
    
    current_mode = "event"
    clear_frame()
    
    # Create scrollable frame for result display (like original .py file)
    # Main container frame
    result_frame = tk.Frame(main_frame, bg="white")
    result_frame.pack(fill="both", expand=True, pady=10)
    
    # Canvas for scrolling
    canvas = tk.Canvas(result_frame, bg="white", highlightthickness=0)
    canvas.pack(side="left", fill="both", expand=True)
    
    # Vertical scrollbar only
    scroll_y = tk.Scrollbar(result_frame, orient="vertical", command=canvas.yview)
    scroll_y.pack(side="right", fill="y")
    
    canvas.configure(yscrollcommand=scroll_y.set)
    
    # Inner frame to hold the label
    inner_frame = tk.Frame(canvas, bg="white")
    canvas_window = canvas.create_window((0, 0), window=inner_frame, anchor="nw")
    
    # Result label inside scrollable area
    result_label = tk.Label(
        inner_frame,
        text="Nhấn chuột trái để detect event...",
        font=("Consolas", 12),
        justify="left",
        wraplength=460,  # Adjust to window width (500 - padding)
        bg="white",
        fg="black"
    )
    result_label.pack(fill="both", expand=True, padx=4, pady=4)
    
    # Back button
    back_btn = tk.Button(main_frame, text="Quay lại Menu", 
                        command=lambda: clear_and_return(None),
                        font=("Arial", 12), bg="lightcoral")
    back_btn.pack(pady=10)
    
    # Update scroll region function
    def update_scrollregion(event=None):
        canvas.configure(scrollregion=canvas.bbox("all"))
        try:
            canvas.itemconfig(canvas_window, width=canvas.winfo_width())
        except Exception:
            pass
    
    # Mouse wheel scrolling function
    def on_mousewheel(event):
        canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    
    # Bind scroll region updates
    inner_frame.bind("<Configure>", update_scrollregion)
    canvas.bind("<Configure>", update_scrollregion)
    
    # Bind mouse wheel to canvas for scrolling
    canvas.bind("<MouseWheel>", on_mousewheel)
    # Also bind to inner_frame and result_label for better coverage
    inner_frame.bind("<MouseWheel>", on_mousewheel)
    result_label.bind("<MouseWheel>", on_mousewheel)
    
    # Event binding
    root.unbind("<Button-1>")
    root.unbind("<Button-3>")
    root.bind("<Button-1>", detect_event)
    root.bind("<Button-3>", clear_and_return)

def detect_event(event):
    """Detect event from screenshot"""
    if current_mode != "event":
        return
    
    try:
        region = regions['region1']
        x, y, w, h = region['x'], region['y'], region['w'], region['h']
        
        # Take screenshot
        screenshot = pyautogui.screenshot(region=(x, y, w, h))
        
        # OCR processing
        img_cv = cv2.cvtColor(np.array(screenshot), cv2.COLOR_RGB2BGR)
        gray = cv2.cvtColor(img_cv, cv2.COLOR_BGR2GRAY)
        text = pytesseract.image_to_string(gray, lang="eng", config="--psm 3")
        text = text.replace("\\n", " ").replace("\\r", "").replace("[", "").replace("]", "").replace("|", "").replace("|", "").replace(">", "").replace("<", "").strip()
        
        print(f"Extracted text: '{text}'")
        
        if text:
            # Try to find event in data files
            event_data = process_sheet3(text)
            if not event_data:
                event_data = process_sheet1(text)
                if not event_data:
                    event_data = process_sheet2(text)
            
            show_event_result(event_data, text)
        else:
            result_label.config(text="Không tìm được sự kiện: ", fg="red")
            
    except Exception as e:
        print(f"Error in event detection: {e}")
        result_label.config(text=f"Lỗi: {e}", fg="red")

def show_event_result(event_data, extracted_text):
    if not event_data:
        result_label.config(text=f"Không tìm thấy sự kiện: {extracted_text}", fg="red")
        return
    
    # Use original show_event format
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
    text_to_display += f"\n\n(Ấn chuột trái để tiếp tục)"
    
    result_label.config(text=text_to_display, fg="black")

# Data processing functions
def process_sheet1(text):
    global detected_range, detected_string
    
    try:
        uma_file_path = os.path.join(data_path, "uma.xls")
        df = pd.read_excel(uma_file_path, header=None)
        print(f"Successfully loaded uma.xls from {uma_file_path}")
    except Exception as e:
        print(f"Error reading uma.xls: {e}")
        return None

    # Ensure max columns 
    max_cols = min(5, len(df.columns))
    df = df.iloc[:, :max_cols]

    # Use detected range if available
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
                # First time finding -> determine range
                if detected_range is None:
                    start = index
                    end = index

                    # Go up
                    while (start > 0 and pd.notna(df.iloc[start - 1, 0]) and str(df.iloc[start - 1, 0]).strip() != ""):
                        start -= 1
                    # Go down
                    while (end + 1 < len(df) and pd.notna(df.iloc[end + 1, 0]) and str(df.iloc[end + 1, 0]).strip() != ""):
                        end += 1

                    detected_range = (start, end)
                    name = df.iloc[start, 0]
                    # Create range string
                    detected_string = "\n".join([" | ".join([str(cell) for cell in df.iloc[r, :max_cols] if pd.notna(cell)]) for r in range(start, end + 1)])
                else:
                    # Already have detected_range
                    start = detected_range[0]
                    end = detected_range[1]
                    name = df.iloc[start, 0]
                    detected_string = "\n".join([" | ".join([str(cell) for cell in df.iloc[r, :max_cols] if pd.notna(cell)]) for r in range(start, end + 1)])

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
    """Process Support Card data like original"""
    try:
        support_file_path = os.path.join(data_path, "support.xls")
        df = pd.read_excel(support_file_path, header=None)
        print(f"Successfully loaded support.xls from {support_file_path}")
    except Exception as e:
        print(f"Error reading support.xls: {e}")
        return None
    
    max_cols = min(5, len(df.columns))
    df = df.iloc[:, :max_cols]

    for index, row in df.iterrows():
        if pd.notna(row.iloc[0]) and str(row.iloc[0]).strip():
            event_name = str(row.iloc[0]).strip().replace("\n", " ")
            score = fuzz.ratio(text.lower(), event_name.lower())

            if score > 90:
                start2 = index
                while (start2 > 0 and pd.notna(df.iloc[start2 - 1, 0]) and str(df.iloc[start2 - 1, 0]).strip() != ""):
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
    """Process Same Event data like original"""
    try:
        event_file_path = os.path.join(data_path, "event.xls")
        df = pd.read_excel(event_file_path, header=None)
        print(f"Successfully loaded event.xls from {event_file_path}")
    except Exception as e:
        print(f"Error reading event.xls: {e}")
        return None
    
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

# Add reset function for detected_range
def reset_detected_range():
    """Reset detected range like original right-click functionality"""
    global detected_range, detected_string
    detected_range = None
    detected_string = ""

# Add this to clear_and_return function
def clear_and_return(event):
    """Clear and return to menu (Right click) - combines delete function + return to menu"""
    global detected_range, detected_string, current_mode
    
    if current_mode == "event":
        # Reset like original delete function
        detected_range = None
        detected_string = ""
        
        # Show reset message briefly if result_label exists and is valid
        try:
            if 'result_label' in globals() and result_label and result_label.winfo_exists():
                result_label.config(text="Đã reset", fg="blue")
                # Return to menu after short delay
                root.after(500, show_menu)
            else:
                # If result_label doesn't exist, go directly to menu
                show_menu()
        except:
            # If any error with result_label, just go to menu
            show_menu()

def main():
    """Main application entry point"""
    global root, main_frame
    
    # Create temporary root window for dependency checking
    temp_root = tk.Tk()
    temp_root.withdraw()  # Hide the window
    
    # Check and install dependencies first
    print("Checking dependencies...")
    if not check_and_install_dependencies():
        print("Dependency check failed or installation needed. Exiting.")
        temp_root.destroy()
        return
    
    temp_root.destroy()  # Destroy temporary window
    
    # Create data directory
    if not os.path.exists(data_path):
        os.makedirs(data_path)
    
    # Initialize components
    setup_tesseract()
    start_auto_sync()
    load_regions()
    
    # Create main window
    root = tk.Tk()
    root.title("Uma Musume Event Helper")
    root.geometry("500x600")
    root.configure(bg="white")
    
    # Set window to always stay on top
    root.attributes('-topmost', True)
    
    # Center window
    root.update_idletasks()
    width = root.winfo_width()
    height = root.winfo_height()
    x = (root.winfo_screenwidth() // 2) - (width // 2)
    y = (root.winfo_screenheight() // 2) - (height // 2)
    root.geometry(f"{width}x{height}+{x}+{y}")
    
    # Create main frame
    main_frame = tk.Frame(root, bg="white")
    main_frame.pack(fill="both", expand=True, padx=10, pady=10)
    
    # Show main menu
    show_menu()
    
    print("Uma Musume Event Helper Started")
    root.mainloop()

if __name__ == "__main__":
    main()