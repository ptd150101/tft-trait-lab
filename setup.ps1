$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
uv venv --python 3.12
if ($LASTEXITCODE -ne 0) { throw 'uv venv failed' }
uv pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw 'Installing SciPy failed' }
& .\.venv\Scripts\python.exe sync_portraits.py
npm install
if ($LASTEXITCODE -ne 0) { throw 'npm install failed' }
npm run desktop
