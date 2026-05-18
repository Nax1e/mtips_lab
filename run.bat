@echo off
chcp 65001 > nul
echo === Экспертная система оценки качества подготовки спортсменов ===
echo.

where python >nul 2>nul
if %ERRORLEVEL% neq 0 (
    echo Python не найден. Установите Python 3.8+.
    pause
    exit /b 1
)

echo [1/2] Установка зависимостей...
pip install -r "%~dp0requirements.txt" -q

echo [2/2] Запуск сервера...
echo.
echo Сервер запущен на http://127.0.0.1:5000
echo Нажмите Ctrl+C для остановки.
echo.

cd /d "%~dp0backend"
python app.py
pause
