param([string]$Entrada,[string]$Perfil)
$ErrorActionPreference='Stop'
if (!$Entrada) { & "$PSScriptRoot\iniciar.ps1"; return }
if (!$Perfil) { throw 'Indica -Perfil con el nombre de la serie.' }
& python "$PSScriptRoot\procesar.py" $Entrada --perfil $Perfil
exit $LASTEXITCODE
