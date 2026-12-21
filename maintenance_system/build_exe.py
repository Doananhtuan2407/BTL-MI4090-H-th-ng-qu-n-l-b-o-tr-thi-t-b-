"""Đóng gói chương trình thành file thực thi bằng PyInstaller.

Chạy:  pip install -r requirements-dev.txt  rồi  python build_exe.py
Kết quả trong dist/: QuanLyBaoTri(.exe) cùng thư mục config/ và data/ (kể cả data/sample).
File cấu hình và dữ liệu nằm NGOÀI file exe nên có thể sửa mà không cần đóng gói lại,
và copy cả thư mục dist/ sang máy khác là chạy được.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
APP_NAME = "QuanLyBaoTri"


def main() -> int:
    command = [
        sys.executable, "-m", "PyInstaller",
        "--onefile", "--clean", "--noconfirm",
        "--name", APP_NAME,
        "--distpath", str(ROOT / "dist"),
        "--workpath", str(ROOT / "build"),
        "--specpath", str(ROOT / "build"),
        str(ROOT / "main.py"),
    ]
    try:
        subprocess.check_call(command, cwd=ROOT)
    except (OSError, subprocess.CalledProcessError) as exc:
        print(f"Đóng gói thất bại: {exc}\nHãy chạy: pip install -r requirements-dev.txt")
        return 1
    for folder in ("config", "data"):
        target = ROOT / "dist" / folder
        shutil.copytree(ROOT / folder, target, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("*.tmp", "__pycache__"))
    print(f"\nXong. Chạy thử: dist/{APP_NAME} --sample")
    return 0


if __name__ == "__main__":
    sys.exit(main())
