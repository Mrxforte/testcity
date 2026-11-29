@echo off
setlocal
cd /d "%~dp0"

rem Kod sahifasi (chcp) faqat barcha savollar berilgandan keyin o'zgartiriladi:
rem `set /p` UTF-8 sahifasida ba'zi muhitlarda bo'sh qiymat qaytaradi, `for /f`
rem esa yo'naltirilgan stdin'ni yeb qo'yadi - shuning uchun ular ishlatilmaydi.

echo ============================================================
echo  Telegram kanalidan fayllarni yuklash
echo ============================================================
echo.

if not defined TG_API_ID (
    set /p TG_API_ID="Telegram API ID (my.telegram.org): "
)
if not defined TG_API_HASH (
    set /p TG_API_HASH="Telegram API HASH: "
)

set /p TG_CHANNEL="Kanal havolasi yoki @username: "
set /p TG_OUTPUT="Maqsad papka [..\..\exams\_inbox]: "
if "%TG_OUTPUT%"=="" set TG_OUTPUT=..\..\exams\_inbox

set /p LOGIN_MODE="Kirish usuli (1 - QR kod, 2 - SMS kod) [1]: "
if "%LOGIN_MODE%"=="" set LOGIN_MODE=1
if "%LOGIN_MODE%"=="1" (set "TG_LOGIN=--qr-login") else (set "TG_LOGIN=")

chcp 65001 >nul

echo.
echo 1) Avval ro'yxatni ko'rish (yuklamaydi)
python download_channel.py --channel "%TG_CHANNEL%" --output "%TG_OUTPUT%" --limit 20 --dry-run %TG_LOGIN% --api-id "%TG_API_ID%" --api-hash "%TG_API_HASH%"
if errorlevel 1 goto :error

echo.
choice /C YN /N /M "To'liq yuklashni boshlaymizmi? (Y - ha, N - yo'q): "
if errorlevel 2 goto :end

python download_channel.py --channel "%TG_CHANNEL%" --output "%TG_OUTPUT%" --all-media %TG_LOGIN% --api-id "%TG_API_ID%" --api-hash "%TG_API_HASH%"
if errorlevel 1 goto :error

echo.
echo Yuklandi: %TG_OUTPUT%
echo Savollarni ajratish: python content\tools\exam_extract.py "%TG_OUTPUT%" --recursive
goto :end

:error
echo.
echo Xatolik yuz berdi. Yuqoridagi xabarni o'qing (login, kirish huquqi yoki FloodWait).

:end
echo.
pause
endlocal
