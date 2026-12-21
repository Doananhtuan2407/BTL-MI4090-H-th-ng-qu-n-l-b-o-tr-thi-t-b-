[README.md](https://github.com/user-attachments/files/36650147/README.md)
# Hệ thống quản lý bảo trì thiết bị

Bài tập lớn môn **Lập trình hướng đối tượng** — chương trình console viết bằng **Python 3.9+**,
chỉ dùng thư viện chuẩn (không cần cài gói nào để chạy).

Chức năng chính: quản lý thiết bị, lập lịch bảo trì định kỳ, ghi nhận sự cố, xử lý phiếu công việc
(phân công kỹ thuật viên, dùng vật tư, tính chi phí), quản lý vật tư phụ tùng và thống kê báo cáo.

## 1. Chạy chương trình

```bash
python main.py --sample      # lần đầu: nạp dữ liệu mẫu rồi chạy
python main.py               # các lần sau: dùng dữ liệu đã lưu trong thư mục data/
python main.py --sample --force   # nạp lại dữ liệu mẫu, ghi đè dữ liệu hiện có
python main.py --config D:\duong\dan\settings.ini   # dùng file cấu hình khác
```

Dữ liệu lưu dạng JSON trong thư mục `data/`, log ghi vào `logs/maintenance.log`.
Đường dẫn, số phiếu tối đa của kỹ thuật viên và chiến lược phân công nằm trong
[`config/settings.ini`](config/settings.ini).

## 2. Kiểm thử

```bash
pip install -r requirements-dev.txt
python -m pytest -q          # 41 test case
```

## 3. Đóng gói file thực thi

```bash
pip install -r requirements-dev.txt
python build_exe.py          # hoặc chạy build.bat trên Windows
```

Kết quả nằm trong `dist/`: `QuanLyBaoTri(.exe)` cùng thư mục `config/` và `data/`. Copy cả thư mục `dist/` sang
máy khác là chạy được (`QuanLyBaoTri --sample` để nạp dữ liệu mẫu). Cần đóng gói trên đúng hệ điều hành đích
(Windows để ra file .exe).
