@echo off
setlocal DisableDelayedExpansion
set "winps=%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe"
set "nonce="
for /f %%G in ('%SystemRoot%\System32\WindowsPowerShell\v1.0\powershell.exe -NoProfile -NonInteractive -Command "[Guid]::NewGuid().ToString('N')"') do set "nonce=%%G"
if not defined nonce exit /b 1
"%winps%" -NoProfile -NonInteractive -ExecutionPolicy Bypass -File "%~dp0scripts\setup.ps1" -CoreFor "%~dp0." -RunNonce "%nonce%" 1>&2
if errorlevel 1 exit /b %errorlevel%
set "FAROS_YEAR_REVIEW_ENTRY=%~dp0."
set "stage=%USERPROFILE%\.faros-year-review-cache\.run-%nonce%"
"%stage%\faros\runtime\python.exe" -EsB -X utf8 "%stage%\ai-year-in-review\scripts\year_review.py" %*
set "status=%errorlevel%"
rmdir /s /q "%stage%"
exit /b %status%
