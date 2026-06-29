@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

echo ================================================
echo   Agnes Video Generator
echo ================================================
echo.

REM 检查 Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未找到 Python，请先安装 Python 3.10+
    pause
    exit /b 1
)

python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if %errorlevel% neq 0 (
    for /f "tokens=2" %%i in ('python --version 2^>^&1') do set pyver=%%i
    echo [错误] Python 版本过低 (!pyver!)，需要 3.10+
    pause
    exit /b 1
)

REM 检查 ffmpeg
where ffmpeg >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未找到 ffmpeg，视频处理依赖 ffmpeg
    echo   下载: https://ffmpeg.org/download.html
    pause
    exit /b 1
)

echo [通过] 环境检查通过
echo.

set VENV_DIR=.venv
set VENV_PYTHON=%VENV_DIR%\Scripts\python.exe
set VENV_PIP=%VENV_DIR%\Scripts\pip.exe

if not exist "%VENV_PYTHON%" (
    echo [1/3] 创建虚拟环境...
    python -m venv %VENV_DIR%
)

echo [2/3] 安装依赖...
"%VENV_PIP%" install -q -r requirements.txt

echo [3/3] 启动服务...
echo.
echo   浏览器将自动打开 http://localhost:8765
echo   按 Ctrl+C 停止服务
echo.

timeout /t 2 >nul
start http://localhost:8765
"%VENV_PYTHON%" server.py

pause
