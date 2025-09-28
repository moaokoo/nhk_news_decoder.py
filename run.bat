@echo off
title NHK News Fetcher

echo ========================================
echo    NHK News Fetcher
echo ========================================
echo.

REM Change to current directory
cd /d "%~dp0"

REM Check Python installation
echo Checking Python environment...
python --version
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed.
    echo Please download from https://www.python.org/
    echo.
    pause
    exit /b 1
)

echo OK: Python environment confirmed
echo.

REM Check and install feedparser library
echo Checking required libraries...
python -c "import feedparser; print('feedparser OK')" 2>nul
if %errorlevel% neq 0 (
    echo WARNING: feedparser is not installed.
    echo Installing feedparser automatically...
    echo.
    pip install feedparser
    if %errorlevel% neq 0 (
        echo ERROR: Failed to install feedparser.
        echo Please run manually: pip install feedparser
        echo.
        pause
        exit /b 1
    )
    echo OK: feedparser installation completed
    echo.
) else (
    echo OK: feedparser is already installed
    echo.
)

REM Check nhk_news.py exists
if not exist "nhk_news.py" (
    echo ERROR: nhk_news.py not found.
    echo Please place nhk_news.py in the same folder as this batch file.
    echo.
    echo Current folder: %CD%
    echo.
    pause
    exit /b 1
)

echo OK: nhk_news.py confirmed
echo.
echo Starting program...
echo ========================================
echo.

REM Execute NHK news program
python nhk_news.py

REM Post-execution
echo.
echo ========================================
echo Program finished.
echo.

REM Check for generated files
for %%f in (nhk_news_*.txt) do (
    echo Saved file: %%f
)

echo.
echo Press any key to close this window...
pause > nul