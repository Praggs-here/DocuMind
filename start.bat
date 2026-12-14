@echo off
setlocal
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  py -3 -m venv .venv || python -m venv .venv || goto error
)
if not exist .venv\ready (
  .venv\Scripts\python.exe -m pip install -r backend\requirements.txt || goto error
  type nul > .venv\ready
)
pushd frontend
if not exist node_modules (
  call npm ci || goto error
)
call npm run build || goto error
popd
cd backend
echo DocuMind will be available at http://127.0.0.1:8765
..\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8765
exit /b %errorlevel%
:error
echo Setup failed. Check Python 3.12, Node 22 or later, and the error above.
pause
exit /b 1
