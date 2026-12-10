# Prepare CE PC pour le reseau de 3 PC (Shadow Ledger). Appele par outils-pc\0_demarrer.bat.
# - Premier lancement : demande 1/2/3 (perso / lycee / boulot) et l'enregistre dans pipeline\config\pc_local.json.
# - Lancements suivants : ne demande plus rien, lit le nom dans pc_local.json.
# - Taches planifiees : (re)creees quand leurs horaires changent (taches_version dans pc_local.json). Renfort : "ShadowLedger PC renfort" ;
#   PC perso : installer_taches.ps1 (quotidien + hebdomadaire).
# -Forcer : reapplique les horaires meme s'ils sont deja a jour (outils-pc\6_horaires_ce_pc.bat).
# -Auto : appel par lancer_pc.bat (passage planifie) : ne pose jamais de question ; applique seulement un nouvel horaire.
param([switch]$Forcer, [switch]$Auto)
$ErrorActionPreference = "Stop"
$racine = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$fichier = Join-Path $racine "pipeline\config\pc_local.json"
$cfg = @{}
if (Test-Path $fichier) {
  $brut = Get-Content $fichier -Raw -Encoding UTF8
  if ($brut.Trim()) { ($brut | ConvertFrom-Json).PSObject.Properties | ForEach-Object { $cfg[$_.Name] = $_.Value } }
}
if (-not $cfg["pc_nom"]) {
  if ($Auto) { exit 0 }
  Write-Host ""
  Write-Host "Premier lancement sur ce PC. Quel PC est-ce ?"
  Write-Host "  1 = pc perso   (le principal, celui qui a tout)"
  Write-Host "  2 = pc lycee"
  Write-Host "  3 = pc boulot"
  $choix = Read-Host "Tape 1, 2 ou 3 puis Entree"
  switch ($choix) {
    "1" { $cfg["pc_nom"] = "pc-perso";  $cfg["pc_role"] = "principal" }
    "2" { $cfg["pc_nom"] = "pc-lycee";  $cfg["pc_role"] = "renfort" }
    "3" { $cfg["pc_nom"] = "pc-boulot"; $cfg["pc_role"] = "renfort" }
    default { Write-Host "Choix non reconnu : rien n'a ete change. Relance le fichier."; exit 1 }
  }
  $json = $cfg | ConvertTo-Json -Depth 10
  [System.IO.File]::WriteAllText($fichier, $json, (New-Object System.Text.UTF8Encoding($false)))
}
$nom = $cfg["pc_nom"]; $role = $cfg["pc_role"]
if ($role -eq "principal" -and -not $cfg.ContainsKey("pc_lecture")) {
  # PC perso faible (4 Go de RAM) : il laisse la lecture des videos aux renforts vivants, et ne lit qu'en secours (renforts muets depuis 3 h).
  $cfg["pc_lecture"] = "secours"; $cfg["ffmpeg_threads"] = 1
  $json = $cfg | ConvertTo-Json -Depth 10
  [System.IO.File]::WriteAllText($fichier, $json, (New-Object System.Text.UTF8Encoding($false)))
  Write-Host "Reglage PC faible enregistre : lecture des videos en secours seulement, ffmpeg sur 1 thread."
}
Write-Host "Ce PC s'appelle $nom ($role)."
# Horaires des taches (05/12/2026). Augmenter $version_taches a chaque changement d'horaire : 0_demarrer.bat les reapplique alors une fois.
$version_taches = 4
if (($cfg["taches_version"] -eq $version_taches) -and -not $Forcer) {
  Write-Host "Taches planifiees deja a jour (version $version_taches) : rien a refaire."
  exit 0
}
if ($role -eq "renfort") {
  # Choix d'Alexis (05/12) : pc boulot toutes les 2 h de 08:00 a 22:00 ; pc lycee toutes les 2 h de 09:00 a 23:00.
  $heure = "09:00"; $pas = 2; $duree = 14
  if ($nom -eq "pc-boulot") { $heure = "08:00" }
  Get-ScheduledTask -TaskName "ShadowLedger PC*" -ErrorAction SilentlyContinue |
    Where-Object { @("ShadowLedger PC relance", "ShadowLedger PC renfort") -notcontains $_.TaskName } |
    ForEach-Object { Unregister-ScheduledTask -TaskName $_.TaskName -Confirm:$false }
  $bat = Join-Path $racine "pipeline\pc\lancer_pc.bat"
  $reglages = New-ScheduledTaskSettingsSet -StartWhenAvailable -WakeToRun -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 10) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 3)
  $decl = New-ScheduledTaskTrigger -Daily -At $heure
  $decl.Repetition = (New-ScheduledTaskTrigger -Once -At $heure -RepetitionInterval (New-TimeSpan -Hours $pas) -RepetitionDuration (New-TimeSpan -Hours $duree)).Repetition
  $ouverture = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"     # 10/12 : passage ~3 min apres chaque ouverture de session
  $ouverture.Delay = "PT3M"
  Register-ScheduledTask -TaskName "ShadowLedger PC renfort" -Force -Settings $reglages `
    -Action (New-ScheduledTaskAction -Execute "cmd.exe" -Argument "/c `"$bat`" daily") -Trigger @($decl, $ouverture) | Out-Null
  Write-Host "Tache planifiee du renfort : un passage toutes les $pas h a partir de $heure (PC allume, session ouverte)."
} else {
  & (Join-Path $PSScriptRoot "installer_taches.ps1")
}
$cfg["taches_version"] = $version_taches
$json = $cfg | ConvertTo-Json -Depth 10
[System.IO.File]::WriteAllText($fichier, $json, (New-Object System.Text.UTF8Encoding($false)))
