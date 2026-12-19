# Cree l'icone du bureau (fenetre) et le lancement du service au demarrage de Windows.
$racine = Split-Path -Parent $PSScriptRoot
$pythonw = Join-Path $racine ".venv\Scripts\pythonw.exe"
$shell = New-Object -ComObject WScript.Shell

function New-Raccourci($chemin, $arguments, $description) {
    $r = $shell.CreateShortcut($chemin)
    $r.TargetPath = $pythonw
    $r.Arguments = $arguments
    $r.WorkingDirectory = $racine
    $r.Description = $description
    $icone = Join-Path $racine "interface\icone.ico"
    if (Test-Path $icone) { $r.IconLocation = $icone }
    $r.Save()
}

$bureau = [Environment]::GetFolderPath("Desktop")
New-Raccourci (Join-Path $bureau "Resume du culte.lnk") "-m service.application" "Enregistrer et resumer le culte"

$demarrage = [Environment]::GetFolderPath("Startup")
New-Raccourci (Join-Path $demarrage "Service resume du culte.lnk") "-m service.api" "Service d'enregistrement du culte"

Write-Host "Raccourcis crees : bureau et demarrage de Windows."
