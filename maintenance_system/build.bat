@echo off
REM Đóng gói thành QuanLyBaoTri.exe (cần Python 3.9+ đã cài)
python -m pip install -r requirements-dev.txt
python build_exe.py
pause
