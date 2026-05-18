$baseDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$backendDir = Join-Path $baseDir "backend"
$reqFile = Join-Path $baseDir "requirements.txt"

Write-Host "=== Экспертная система оценки качества подготовки спортсменов ===" -ForegroundColor Cyan
Write-Host ""

if (-not (Get-Command python -ErrorAction SilentlyContinue)) {
    Write-Error "Python не найден. Установите Python 3.8+."
    exit 1
}

$pip = if (Get-Command pip -ErrorAction SilentlyContinue) { "pip" }
       elseif (Get-Command pip3 -ErrorAction SilentlyContinue) { "pip3" }
       else { Write-Error "pip не найден"; exit 1 }

Write-Host "[1/2] Установка зависимостей..." -ForegroundColor Yellow
& $pip install -r $reqFile -q
if ($LASTEXITCODE -ne 0) {
    Write-Error "Ошибка установки зависимостей"
    exit 1
}

Write-Host "[2/2] Запуск сервера..." -ForegroundColor Yellow
Write-Host ""
Write-Host "Сервер запущен на http://127.0.0.1:5000" -ForegroundColor Green
Write-Host "Нажмите Ctrl+C для остановки" -ForegroundColor Gray
Write-Host ""

Set-Location -LiteralPath $backendDir
python app.py
