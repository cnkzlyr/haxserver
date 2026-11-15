@echo off
chcp 65001 >nul
title Kofteci Yusuf Futsal Server
echo =================================================================
echo   KOFTECI YUSUF FUTSAL - %%100 DANA ETI GARANTILI HOST (WINDOWS)
echo =================================================================
echo.

where python >nul 2>nul
if %errorlevel% equ 0 (
    python "%~dp0start_server.py" %*
    goto end
)

where py >nul 2>nul
if %errorlevel% equ 0 (
    py "%~dp0start_server.py" %*
    goto end
)

echo [HATA] Sisteminizde Python bulunamadi!
echo Lutfen https://www.python.org/ adresinden Python'u indirin ve kurun.
echo NOT: Kurulum sirasinda "Add python.exe to PATH" kutucugunu MUTLAKA isaretleyin.
echo.

:end
if %errorlevel% neq 0 (
    echo.
    echo Sunucu beklenmeyen bir sekilde kapandi.
    pause
)
