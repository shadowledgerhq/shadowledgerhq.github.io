# 09/12 : pourquoi ce PC est-il reste muet ? Lecture seule (sauf le fichier de sortie) : demarrages/arrets/veilles/mises a jour de Windows,
# resultat des taches planifiees, fin du journal pc.log, verrou. outils-pc\12_diagnostic_arret.bat le pousse.
# -Auto (lancer_pc.bat) : n'ecrit data\pcs\diagnostic-<pc_nom>.txt qu'apres un demarrage de Windows (< 2 h) ou un silence (> 3 h).
# 29/12 : CE FICHIER RESTE EN ASCII. PowerShell 5.1 lit un .ps1 sans BOM en ANSI : un tiret long y devient un guillemet et
# le script entier ne s'analyse plus (il n'avait jamais produit de diagnostic).
param([string]$Sortie = "", [switch]$Auto)
$racine = Resolve-Path (Join-Path $PSScriptRoot "..\..")
$boot = (Get-CimInstance Win32_OperatingSystem).LastBootUpTime
$pc = "pc-inconnu"
$fichier = Join-Path $racine "pipeline\config\pc_local.json"
if (Test-Path $fichier) { $nom = (Get-Content $fichier -Raw -Encoding UTF8 | ConvertFrom-Json).pc_nom; if ($nom) { $pc = $nom } }
if ($Auto) {
  New-Item -ItemType Directory -Force (Join-Path $racine "logs") | Out-Null
  $repere = Join-Path $racine "logs\dernier_lancement.txt"
  $silence = (-not (Test-Path $repere)) -or (((Get-Date) - (Get-Item $repere).LastWriteTime).TotalHours -gt 3)
  Set-Content $repere (Get-Date -Format s)
  if (-not $silence -and ((Get-Date) - $boot).TotalHours -ge 2) { exit 0 }
  $Sortie = "data\pcs\diagnostic-$pc.txt"
}
$sortie = if ($Sortie) { Join-Path $racine $Sortie } else { Join-Path $racine "logs\diagnostic_arret.txt" }
New-Item -ItemType Directory -Force (Split-Path $sortie) | Out-Null
$depuis = (Get-Date).AddDays(-5)
$l = New-Object System.Collections.Generic.List[string]
$l.Add("Diagnostic arret - $pc - $(Get-Date -Format 'yyyy-MM-dd HH:mm') (heure locale)")
$l.Add("Dernier demarrage de Windows : $($boot.ToString('yyyy-MM-dd HH:mm:ss'))")
$l.Add("--- Journal Systeme (arrets 41/1074/6006/6008, demarrage 6005, veille 42/506, reveil 1/107/507, Windows Update 19/43) ---")
$filtres = @(
  @{LogName='System'; Id=1074,6005,6006,6008,19,43; StartTime=$depuis},
  @{LogName='System'; ProviderName='Microsoft-Windows-Kernel-Power'; Id=41,42,107,506,507; StartTime=$depuis},
  @{LogName='System'; ProviderName='Microsoft-Windows-Power-Troubleshooter'; Id=1; StartTime=$depuis}
)
$evenements = foreach ($f in $filtres) { Get-WinEvent -FilterHashtable $f -ErrorAction SilentlyContinue }
if ($evenements) {
  $evenements | Sort-Object TimeCreated | ForEach-Object { $m = ($_.Message -split "`n")[0]; $l.Add("$($_.TimeCreated.ToString('MM-dd HH:mm:ss')) id=$($_.Id) $m") }
} else { $l.Add("(aucun evenement ou lecture refusee)") }
$l.Add("--- Sessions (4800 verrouillage, 4801 deverrouillage, 4634 fermeture) ---")
try {
  Get-WinEvent -FilterHashtable @{LogName='Security'; Id=4634,4647,4800,4801; StartTime=$depuis} -ErrorAction Stop |
    Sort-Object TimeCreated | ForEach-Object { $l.Add("$($_.TimeCreated.ToString('MM-dd HH:mm:ss')) id=$($_.Id)") }
} catch { $l.Add("(journal Securite illisible sans droits administrateur)") }
$l.Add("--- Taches planifiees ---")
Get-ScheduledTask -TaskName 'ShadowLedger PC*' -ErrorAction SilentlyContinue | Get-ScheduledTaskInfo |
  ForEach-Object { $l.Add("$($_.TaskName) : dernier=$($_.LastRunTime) resultat=$($_.LastTaskResult) prochain=$($_.NextRunTime) manques=$($_.NumberOfMissedRuns)") }
$verrou = Join-Path $racine "logs\pc.lock"
$l.Add("--- logs\pc.lock ---"); if (Test-Path $verrou) { $l.Add((Get-Content $verrou -Raw)) } else { $l.Add("(absent)") }
$journal = Join-Path $racine "logs\pc.log"
$l.Add("--- logs\pc.log (120 dernieres lignes) ---")
# 01/01 : le passage de 00:00 manque etait indiagnosticable (les lignes de git pull remplissaient les 120 dernieres lignes).
if (Test-Path $journal) {
  Get-Content $journal -Tail 3000 -Encoding UTF8 | Where-Object { $_ -notmatch '^ (create|delete) mode |^ (rename|rewrite) ' -and $_ -notmatch '^ .+\|\s+(\d+|Bin)' } |
    Select-Object -Last 120 | ForEach-Object { $l.Add($_) }
} else { $l.Add("(absent)") }
$l.Add("--- Lancements de lancer_pc.bat (40 derniers : debuts, refus, erreurs git/python) ---")
if (Test-Path $journal) {
  Select-String -Path $journal -Pattern '^===== |Passage refus|^fatal:|^Traceback' -Encoding UTF8 | Select-Object -Last 40 | ForEach-Object { $l.Add($_.Line) }
}
# 02/01 : 00:00 non lance. lancements.log (ecrit avant pc.log), reglages et declencheurs des taches (lisibles sans droits administrateur)
$l.Add("--- logs\lancements.log (30 derniers) ---")
$lanc = Join-Path $racine "logs\lancements.log"
if (Test-Path $lanc) { Get-Content $lanc -Tail 30 | ForEach-Object { $l.Add($_) } } else { $l.Add("(absent)") }
$secours = Join-Path $racine "logs\pc_secours.log"
if (Test-Path $secours) { $l.Add("--- logs\pc_secours.log (40 dernieres lignes) ---"); Get-Content $secours -Tail 40 -Encoding UTF8 | ForEach-Object { $l.Add($_) } }
$l.Add("--- Reglages et declencheurs des taches ---")
Get-ScheduledTask -TaskName 'ShadowLedger PC*' -ErrorAction SilentlyContinue | ForEach-Object {
  $s = $_.Settings
  $l.Add("$($_.TaskName) : etat=$($_.State) reveil=$($s.WakeToRun) des_que_possible=$($s.StartWhenAvailable) instances=$($s.MultipleInstances) session=$($_.Principal.LogonType) reseau_requis=$($s.RunOnlyIfNetworkAvailable) inactif_requis=$($s.RunOnlyIfIdle)")
  foreach ($d in $_.Triggers) { $l.Add("  $($d.CimClass.CimClassName) debut=$($d.StartBoundary) jours=$($d.DaysOfWeek) actif=$($d.Enabled)") }
}
$l.Add("--- Historique du Planificateur (ShadowLedger) ---")
$h = Get-WinEvent -FilterHashtable @{LogName='Microsoft-Windows-TaskScheduler/Operational'; StartTime=(Get-Date).AddDays(-2)} -ErrorAction SilentlyContinue |
  Where-Object { $_.Message -like '*ShadowLedger*' } | Select-Object -First 40 | Sort-Object TimeCreated
if ($h) { $h | ForEach-Object { $l.Add("$($_.TimeCreated.ToString('MM-dd HH:mm:ss')) id=$($_.Id) $(($_.Message -split "`n")[0])") } }
else { $l.Add("(historique desactive ou vide)") }
# Le depot est public : noms de la machine, du compte et du domaine, et adresses, sont masques.
$prives = @($env:COMPUTERNAME, $env:USERNAME, $env:USERDOMAIN, $env:USERDNSDOMAIN) | Where-Object { $_ -and $_.Length -ge 3 } | Sort-Object Length -Descending
$propres = foreach ($ligne in $l) {
  $t = $ligne -replace '[\w.+-]+@[\w-]+(\.[\w-]+)+', '<adresse>'
  foreach ($p in $prives) { $t = $t -replace [regex]::Escape($p), '<masque>' }
  $t
}
[System.IO.File]::WriteAllLines($sortie, [string[]]$propres, (New-Object System.Text.UTF8Encoding($false)))
Write-Host "Ecrit : $sortie"
