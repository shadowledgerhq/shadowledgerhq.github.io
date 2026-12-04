# Prépare CE PC pour le réseau de 3 PC (Shadow Ledger) : nom du PC, rôle, tâche planifiée. À lancer par 10_installer_ce_pc.bat.
# Ne touche pas aux autres réglages de pipeline\config\pc_local.json (yt-dlp, cookies).
$ErrorActionPreference = "Stop"
$racine = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$fichier = Join-Path $racine "pipeline\config\pc_local.json"
Write-Host ""
Write-Host "Quel PC est-ce ?"
Write-Host "  1 = pc perso   (le principal, celui qui a tout)"
Write-Host "  2 = pc lycee"
Write-Host "  3 = pc boulot"
$choix = Read-Host "Tape 1, 2 ou 3 puis Entree"
switch ($choix) {
  "1" { $nom = "pc-perso";  $role = "principal"; $heure = $null }
  "2" { $nom = "pc-lycee";  $role = "renfort";   $heure = "08:10" }
  "3" { $nom = "pc-boulot"; $role = "renfort";   $heure = "08:40" }
  default { Write-Host "Choix non reconnu : rien n'a ete change."; exit 1 }
}
$cfg = @{}
if (Test-Path $fichier) {
  (Get-Content $fichier -Raw -Encoding UTF8 | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $cfg[$_.Name] = $_.Value }
}
$cfg["pc_nom"] = $nom
$cfg["pc_role"] = $role
$json = $cfg | ConvertTo-Json -Depth 10
[System.IO.File]::WriteAllText($fichier, $json, (New-Object System.Text.UTF8Encoding($false)))
Write-Host "OK : ce PC s'appelle $nom ($role)."
if ($role -eq "renfort") {
  # Renfort : passage « daily » toutes les 2 h, de $heure a la soiree (les PC du lycee et du boulot sont allumes la journee).
  $bat = Join-Path $racine "pipeline\pc\lancer_pc.bat"
  $reglages = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 3)
  $decl = New-ScheduledTaskTrigger -Daily -At $heure
  $decl.Repetition = (New-ScheduledTaskTrigger -Once -At $heure -RepetitionInterval (New-TimeSpan -Hours 2) -RepetitionDuration (New-TimeSpan -Hours 14)).Repetition
  Register-ScheduledTask -TaskName "ShadowLedger PC renfort" -Force -Settings $reglages `
    -Action (New-ScheduledTaskAction -Execute "cmd.exe" -Argument "/c `"$bat`" daily") -Trigger $decl | Out-Null
  Write-Host "OK : tache planifiee 'ShadowLedger PC renfort' toutes les 2 h a partir de $heure (PC allume, session ouverte)."
} else {
  Write-Host "OK : les taches du pc perso ne changent pas (19h30, 21h30, 23h30 + jeudi 01h15)."
}
