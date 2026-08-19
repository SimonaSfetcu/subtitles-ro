@echo off
REM ─────────────────────────────────────────────────────────
REM  Subtitles-RO  –  One-time setup (Windows)
REM ─────────────────────────────────────────────────────────

echo.
echo   Subtitles-RO – Setup
echo   ════════════════════
echo.

SET ROOT=%~dp0
SET WHISPER_BIN=%ROOT%whisper.cpp\build\bin\Release
SET MODELS_DIR=%ROOT%models
SET RELEASE_URL=https://github.com/SimonaSfetcu/subtitles-ro/releases/download/v1.0.0/whisper-bin-x64.zip

REM ── Python dependencies ───────────────────────────────────
echo ^> Installing Python dependencies...
pip install -r "%ROOT%requirements.txt" --quiet
IF ERRORLEVEL 1 (echo   ERROR: pip install failed & pause & exit /b 1)
echo   OK  flask, yt-dlp

REM ── Download pre-built whisper.cpp binary ────────────────
echo.
echo ^> Setting up whisper.cpp...

IF EXIST "%WHISPER_BIN%\whisper-cli.exe" (
  echo   OK  whisper-cli.exe already present
) ELSE (
  echo   Downloading pre-built whisper binaries...
  IF NOT EXIST "%WHISPER_BIN%" mkdir "%WHISPER_BIN%"
  powershell -Command "Invoke-WebRequest -Uri '%RELEASE_URL%' -OutFile '%ROOT%whisper-bin.zip' -UseBasicParsing"
  IF ERRORLEVEL 1 (echo   ERROR: download failed. Check your internet connection. & pause & exit /b 1)
  powershell -Command "Expand-Archive -Path '%ROOT%whisper-bin.zip' -DestinationPath '%WHISPER_BIN%' -Force"
  del "%ROOT%whisper-bin.zip"
  echo   OK  whisper binaries ready
)

REM ── Download ggml-base model ──────────────────────────────
echo.
echo ^> Downloading ggml-base model (~142 MB)...
IF NOT EXIST "%MODELS_DIR%" mkdir "%MODELS_DIR%"

SET MODEL=%MODELS_DIR%\ggml-base.bin
IF NOT EXIST "%MODEL%" (
  powershell -Command "Invoke-WebRequest -Uri 'https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-base.bin' -OutFile '%MODEL%' -UseBasicParsing"
  IF ERRORLEVEL 1 (echo   ERROR: model download failed & pause & exit /b 1)
  echo   OK  model downloaded
) ELSE (
  echo   OK  model already present
)

REM ── Done ──────────────────────────────────────────────────
echo.
echo   Setup complete!
echo.
echo   Start the app:
echo     python app.py
echo.
pause
