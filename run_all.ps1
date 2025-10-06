# run_all.ps1 — starts currency and flight servers each in a new PowerShell window and runs the smoke test in a third window.
# Usage: Right-click -> Run with PowerShell, or run from an elevated PowerShell if execution policy blocks scripts.

$root = "C:\Users\vh0000757\Desktop\mcp_project"
$venvActivate = Join-Path $root ".venv\Scripts\Activate.ps1"

Start-Process powershell -ArgumentList '-NoExit','-Command',"cd '$root\servers\currency_server'; & '$venvActivate'; python -m uvicorn main:app --port 8001"
Start-Process powershell -ArgumentList '-NoExit','-Command',"cd '$root\servers\flight_server'; & '$venvActivate'; python -m uvicorn main:app --port 8002"
Start-Process powershell -ArgumentList '-NoExit','-Command',"cd '$root'; & '$venvActivate'; python scripts/test_mcp.py"
