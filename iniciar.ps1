param([switch]$Instalar)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    python -m venv --system-site-packages .venv
    if ($LASTEXITCODE -ne 0) { throw 'No se pudo crear el entorno. Instala Python 3.11 o superior.' }
    & $python -c 'import numpy, PIL, cv2, onnxruntime, tkinter'
    if ($LASTEXITCODE -ne 0) { $Instalar = $true }
}
if ($Instalar) {
    & $python -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'No se pudieron instalar las dependencias.' }
}
& $python app.py
if ($LASTEXITCODE -ne 0) { throw 'La aplicación terminó con un error; revisa el mensaje anterior.' }
