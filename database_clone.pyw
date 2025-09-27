import requests
import pandas as pd
from io import StringIO
import os
import sys
import json
from datetime import datetime

# Configuration
SPREADSHEET_ID = "14unK4D4bl0mSxn05ZeuY8paGeBNrN_heNwYdylqUsDs"
SHEET_CONFIGS = {
    1: {  # Sheet 1 → data/uma.xls
        "name": "Uma Musume",
        "gid": "1544688980",
        "output_file": "uma.xls",
        "checkpoint_key": "uma_musume"
    },
    2: {  # Sheet 2 → data/support.xls
        "name": "Support Card", 
        "gid": "433615529",
        "output_file": "support.xls",
        "checkpoint_key": "support_card"
    },
    3: {  # Sheet 3 → data/event.xls
        "name": "Same event",
        "gid": "1366664113",
        "output_file": "event.xls",
        "checkpoint_key": "same_event"
    }
}

class DatabaseCloner:
    def __init__(self):
        self.base_path = os.path.dirname(os.path.abspath(__file__))
        self.data_path = os.path.join(self.base_path, "data")
        self.checkpoint_file = os.path.join(self.data_path, "lastrow.txt")
        
        # Tạo thư mục data nếu chưa có
        if not os.path.exists(self.data_path):
            os.makedirs(self.data_path)
            
        print("Database Cloner Started")
        
    def load_checkpoint_data(self):
        """Đọc dữ liệu checkpoint từ file JSON tổng hợp"""
        try:
            if os.path.exists(self.checkpoint_file):
                with open(self.checkpoint_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f"Could not load checkpoint: {e}")
        
        # Default data nếu file không tồn tại hoặc lỗi
        return {
            "uma_musume": 0,
            "support_card": 0, 
            "same_event": 0,
            "last_updated": None
        }
    
    def save_checkpoint_data(self, checkpoint_data):
        """Lưu dữ liệu checkpoint vào file JSON tổng hợp"""
        try:
            checkpoint_data["last_updated"] = datetime.now().isoformat()
            with open(self.checkpoint_file, 'w', encoding='utf-8') as f:
                json.dump(checkpoint_data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Could not save checkpoint: {e}")
    
    def get_last_row_checkpoint(self, checkpoint_key):
        """Đọc dòng cuối cùng đã sync cho sheet cụ thể"""
        checkpoint_data = self.load_checkpoint_data()
        return checkpoint_data.get(checkpoint_key, 0)
    
    def save_last_row_checkpoint(self, checkpoint_key, last_row):
        """Lưu dòng cuối cùng đã sync cho sheet cụ thể"""
        checkpoint_data = self.load_checkpoint_data()
        checkpoint_data[checkpoint_key] = last_row
        self.save_checkpoint_data(checkpoint_data)
    
    def check_excel_files_exist(self):
        """Kiểm tra sự tồn tại của 3 file Excel"""
        missing_files = []
        for sheet_num, config in SHEET_CONFIGS.items():
            file_path = os.path.join(self.data_path, config['output_file'])
            if not os.path.exists(file_path):
                missing_files.append(config['output_file'])
        return missing_files
    
    def download_full_sheet(self, sheet_num, config):
        """Download toàn bộ sheet (lần đầu hoặc khi file không tồn tại)"""
        try:
            print(f"Downloading full {config['name']}...")
            
            url = f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/export?format=csv&gid={config['gid']}"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            csv_data = StringIO(response.text)
            df = pd.read_csv(csv_data, header=None)
            
            output_path = os.path.join(self.data_path, config['output_file'])
            
            # Lưu file Excel
            df.to_excel(output_path, index=False, header=False, engine='openpyxl')
            
            # Lưu checkpoint
            total_rows = len(df)
            self.save_last_row_checkpoint(config['checkpoint_key'], total_rows)
            
            print(f"Saved {config['name']} to {config['output_file']} ({total_rows} rows)")
            return True
            
        except Exception as e:
            print(f"Error downloading {config['name']}: {e}")
            return False
    
    def download_incremental_update(self, sheet_num, config):
        """Download chỉ những dòng mới (incremental update)"""
        try:
            # Lấy checkpoint
            last_row = self.get_last_row_checkpoint(config['checkpoint_key'])
            
            print(f"Checking updates for {config['name']} (last row: {last_row})...")
            
            # Download toàn bộ để so sánh
            url = f"https://docs.google.com/spreadsheets/d/{SPREADSHEET_ID}/export?format=csv&gid={config['gid']}"
            response = requests.get(url, timeout=10)
            response.raise_for_status()
            
            csv_data = StringIO(response.text)
            df = pd.read_csv(csv_data, header=None)
            current_rows = len(df)
            
            if current_rows == last_row:
                print(f"{config['name']}: No updates needed ({current_rows} rows)")
                return True
            
            if current_rows > last_row:
                print(f"{config['name']}: {current_rows - last_row} new rows detected")
                
                # Cập nhật file Excel với data mới
                output_path = os.path.join(self.data_path, config['output_file'])
                df.to_excel(output_path, index=False, header=False, engine='openpyxl')
                
                # Cập nhật checkpoint
                self.save_last_row_checkpoint(config['checkpoint_key'], current_rows)
                print(f"Updated {config['name']} ({last_row} -> {current_rows} rows)")
                
            else:
                print(f"{config['name']}: Row count decreased ({last_row} -> {current_rows}), doing full sync")
                # Full sync nếu số dòng giảm
                output_path = os.path.join(self.data_path, config['output_file'])
                df.to_excel(output_path, index=False, header=False, engine='openpyxl')
                self.save_last_row_checkpoint(config['checkpoint_key'], current_rows)
            
            return True
            
        except Exception as e:
            print(f"Error updating {config['name']}: {e}")
            return False
    
    def sync_all_sheets(self):
        """Sync tất cả sheets với incremental update"""
        print("Starting database sync...")
        start_time = datetime.now()
        
        # Kiểm tra file Excel có tồn tại không
        missing_files = self.check_excel_files_exist()
        
        success_count = 0
        total_sheets = len(SHEET_CONFIGS)
        
        for sheet_num, config in SHEET_CONFIGS.items():
            if config['output_file'] in missing_files:
                # File không tồn tại → Download full
                if self.download_full_sheet(sheet_num, config):
                    success_count += 1
            else:
                # File tồn tại → Incremental update
                if self.download_incremental_update(sheet_num, config):
                    success_count += 1
        
        elapsed = datetime.now() - start_time
        print(f"Sync completed in {elapsed.total_seconds():.1f}s")
        print(f"Successfully synced {success_count}/{total_sheets} sheets")
        
        # Cleanup temporary files if any (requirement 3)
        self.cleanup_temp_files()
        
        return success_count == total_sheets
    
    def cleanup_temp_files(self):
        """Xóa các file tạm nếu có"""
        temp_patterns = ['*.tmp', '~$*.xls*', '.~lock.*']
        cleaned = 0
        
        for pattern in temp_patterns:
            import glob
            temp_files = glob.glob(os.path.join(self.base_path, pattern))
            for temp_file in temp_files:
                try:
                    os.remove(temp_file)
                    cleaned += 1
                except:
                    pass
        
        if cleaned > 0:
            print(f"Cleaned {cleaned} temporary files")
    
    def show_status(self):
        """Hiển thị trạng thái files"""
        print("\nCurrent Status:")
        print("-" * 60)
        
        checkpoint_data = self.load_checkpoint_data()
        last_updated = checkpoint_data.get("last_updated", "Never")
        
        for sheet_num, config in SHEET_CONFIGS.items():
            output_path = os.path.join(self.data_path, config['output_file'])
            last_row = checkpoint_data.get(config['checkpoint_key'], 0)
            
            if os.path.exists(output_path):
                mtime = datetime.fromtimestamp(os.path.getmtime(output_path))
                size = os.path.getsize(output_path)
                print(f"OK Sheet {sheet_num} ({config['name']:12}) | {config['output_file']:12} | {size:6} bytes | {mtime.strftime('%H:%M:%S')} | Rows: {last_row}")
            else:
                print(f"MISSING Sheet {sheet_num} ({config['name']:12}) | {config['output_file']:12} | FILE NOT FOUND")
        
        print(f"\nLast checkpoint update: {last_updated}")
        print(f"Checkpoint file: {self.checkpoint_file}")

def main():
    """Main function"""
    cloner = DatabaseCloner()
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == 'sync':
            cloner.sync_all_sheets()
        elif command == 'status':
            cloner.show_status()
        elif command == 'check':
            missing = cloner.check_excel_files_exist()
            if missing:
                print(f"Missing files: {', '.join(missing)}")
                sys.exit(1)
            else:
                print("All Excel files exist")
                sys.exit(0)
        else:
            print("Usage: python database_clone.pyw [sync|status|check]")
    else:
        # Default: sync
        print("Uma Musume Database Cloner")
        print("="*40)
        cloner.show_status()
        print("\nStarting sync...")
        cloner.sync_all_sheets()

if __name__ == "__main__":
    main()