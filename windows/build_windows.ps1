# Development build only. Requires Python 3.12, token middleware and dependencies.
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path -Parent $PSScriptRoot)
py -3.12 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install -r windowsequirements.txt
& .\.venv\Scripts\python.exe -m PyInstaller --clean --onefile --name dupatix-dsc-native-host native_host\host.py
Write-Host 'Development native host executable: dist\dupatix-dsc-native-host.exe'
Write-Host 'NOT a finished Windows installer. Native pairing and SIGN_PDF remain disabled.'
