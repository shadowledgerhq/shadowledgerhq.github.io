# 09/12 : pourquoi ce PC est-il resté muet ? Lecture seule. Écrit logs\diagnostic_arret.txt (démarrages/arrêts/mises à jour de Windows
# des 3 derniers jours, dernier résultat des tâches planifiées, fin du journal pc.log, verrou) ; outils-pc\12_diagnostic_arret.bat le pousse.
param([string]$Sortie = "")
$racine = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$sortie = if ($Sortie) { Join-Path $racine $Sortie } else { Join-Path $racine "logs\diagnostic_arret.txt" }
New-Item -ItemType Directory -Force (Split-Path $sortie) | Out-Null
$l = New-Object System.Collections.Generic.List[string]
$l.Add("Diagnostic arrêt — $env:COMPUTERNAME — $(Get-Date -Format 'yyyy-MM-dd HH:mm') (heure locale)")
$boot = (Get-CimInstance Win32_OperatingSystem).LastBootUpTime
$l.Add("Dernier démarrage de Windows : $boot")
$l.Add("--- Journal Système (41 coupure, 1074/6006/6008 arrêt, 6005 démarrage, 19/43 Windows Update) ---")
try {
  Get-WinEvent -FilterHashtable @{LogName='System'; Id=41,1074,6005,6006,6008,19,43; StartTime=(Get-Date).AddDays(-3)} -ErrorAction Stop |
    Sort-Object TimeCreated | ForEach-Object { $m = ($_.Message -split "`n")[0]; $l.Add("$($_.TimeCreated.ToString('MM-dd HH:mm:ss')) id=$($_.Id) $m") }
} catch { $l.Add("(aucun événement ou lecture refusée : $($_.Exception.Message))") }
$l.Add("--- Sessions (4800 verrouillage, 4801 déverrouillage, 4634 fermeture) ---")
try {
  Get-WinEvent -FilterHashtable @{LogName='Security'; Id=4634,4647,4800,4801; StartTime=(Get-Date).AddDays(-3)} -ErrorAction Stop |
    Sort-Object TimeCreated | ForEach-Object { $l.Add("$($_.TimeCreated.ToString('MM-dd HH:mm:ss')) id=$($_.Id)") }
} catch { $l.Add("(journal Sécurité illisible sans droits administrateur)") }
$l.Add("--- Tâches planifiées ---")
Get-ScheduledTask -TaskName 'ShadowLedger PC*' -ErrorAction SilentlyContinue | Get-ScheduledTaskInfo |
  ForEach-Object { $l.Add("$($_.TaskName) : dernier=$($_.LastRunTime) résultat=$($_.LastTaskResult) prochain=$($_.NextRunTime)") }
$verrou = Join-Path $racine "logs\pc.lock"
$l.Add("--- logs\pc.lock ---"); if (Test-Path $verrou) { $l.Add((Get-Content $verrou -Raw)) } else { $l.Add("(absent)") }
$journal = Join-Path $racine "logs\pc.log"
$l.Add("--- logs\pc.log (120 dernières lignes) ---")
if (Test-Path $journal) { Get-Content $journal -Tail 120 -Encoding UTF8 | ForEach-Object { $l.Add($_) } } else { $l.Add("(absent)") }
[System.IO.File]::WriteAllLines($sortie, $l, (New-Object System.Text.UTF8Encoding($false)))
Write-Host "Écrit : $sortie"
