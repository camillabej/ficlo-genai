@echo off
cd /d "%~dp0"

if not exist ".venv\Scripts\activate.bat" (
    echo [1/2] Membuat environment dan memasang library, tunggu sebentar...
    python -m venv .venv
    if errorlevel 1 (
        echo Python tidak ditemukan. Pasang Python 3.10 atau lebih baru dulu.
        pause
        exit /b 1
    )
    call ".venv\Scripts\activate.bat"
    pip install -r requirements.txt
    if errorlevel 1 (
        echo Pemasangan library gagal. Cek koneksi internet lalu coba lagi.
        pause
        exit /b 1
    )
) else (
    call ".venv\Scripts\activate.bat"
)

echo.
echo [2/2] API berjalan di http://127.0.0.1:8000
echo Cek:  http://127.0.0.1:8000/health
echo Coba: http://127.0.0.1:8000/docs
echo Tutup jendela ini (atau tekan Ctrl+C) untuk menghentikan API.
echo.
uvicorn main:app --reload
pause