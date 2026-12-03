
@echo off
chcp 65001 >nul
cd /d "%~dp0"
title Sate Pak Bowo

echo.
echo ===== SATE PAK BOWO =====
echo Mohon tunggu, aplikasi sedang dibuka di browser...
echo Jangan tutup jendela ini selama aplikasi dipakai.
echo.

set PY=python

%PY% -m streamlit --version >nul 2>&1
if errorlevel 1 goto GAGAL_STREAMLIT

%PY% -m streamlit run app.py
pause
exit /b 0

:GAGAL_STREAMLIT
echo Streamlit tidak ditemukan pada Python yang digunakan.
echo Periksa instalasi Python dan Streamlit.
pause
exit /b 1
