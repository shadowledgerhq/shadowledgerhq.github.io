# Taches du Planificateur de taches Windows du PC PRINCIPAL (pc perso). Appele par installer_reseau.ps1 (0_demarrer.bat) ou a la main :
#   powershell -ExecutionPolicy Bypass -File pipeline\pc\installer_taches.ps1
# Heure locale du PC = heure de Paris (Windows gere seul l'heure d'ete). StartWhenAvailable = « executer des que possible si l'heure est manquee ».
# Les taches tournent sous ton compte, session ouverte (Git, yt-dlp et Tesseract utilisent ton PATH et tes identifiants).
# Une tache deja en cours n'est pas relancee (IgnoreNew). Journal : logs\pc.log
# Horaires (choix d'Alexis, 05/12/2026) :
#   - quotidien : 08:00, 16:00 et 00:00 ; le mercredi soir, 23:30 au lieu de 00:00 (le passage dure jusqu'a 110 min :
#     il doit etre fini avant le passage hebdomadaire du jeudi, sinon celui-ci est refuse par le verrou « un passage tourne deja »)
#   - hebdomadaire : jeudi 02:00 (apres le passage GitHub de 01:00, qui peut partir avec ~45 min de retard)
$ErrorActionPreference = "Stop"
$bat = Join-Path $PSScriptRoot "lancer_pc.bat"
$reglages = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
  -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Hours 3)

# Autres anciennes taches ShadowLedger : retirees. « quotidien » et « hebdomadaire » sont mises a jour sur place (-Force) : un passage
# en cours n'est pas interrompu. La relance ponctuelle anti-bot (geree par le pipeline) est gardee.
Get-ScheduledTask -TaskName "ShadowLedger PC*" -ErrorAction SilentlyContinue |
  Where-Object { @("ShadowLedger PC relance", "ShadowLedger PC quotidien", "ShadowLedger PC hebdomadaire") -notcontains $_.TaskName } |
  ForEach-Object { Unregister-ScheduledTask -TaskName $_.TaskName -Confirm:$false }

$sauf_jeudi = @("Monday", "Tuesday", "Wednesday", "Friday", "Saturday", "Sunday")
$declencheurs = @(
  (New-ScheduledTaskTrigger -Daily -At 08:00),
  (New-ScheduledTaskTrigger -Daily -At 16:00),
  (New-ScheduledTaskTrigger -Weekly -DaysOfWeek $sauf_jeudi -At 00:00),
  (New-ScheduledTaskTrigger -Weekly -DaysOfWeek Wednesday -At 23:30)
)
Register-ScheduledTask -TaskName "ShadowLedger PC quotidien" -Force -Settings $reglages `
  -Action (New-ScheduledTaskAction -Execute "cmd.exe" -Argument "/c `"$bat`" daily") `
  -Trigger $declencheurs | Out-Null

Register-ScheduledTask -TaskName "ShadowLedger PC hebdomadaire" -Force -Settings $reglages `
  -Action (New-ScheduledTaskAction -Execute "cmd.exe" -Argument "/c `"$bat`" weekly") `
  -Trigger (New-ScheduledTaskTrigger -Weekly -DaysOfWeek Thursday -At 02:00) | Out-Null

Get-ScheduledTask -TaskName "ShadowLedger PC*" | Get-ScheduledTaskInfo | Select-Object TaskName, NextRunTime | Format-Table -AutoSize
Write-Host "Taches du pc perso en place : quotidien 08:00, 16:00, 00:00 (mercredi 23:30) ; hebdomadaire jeudi 02:00."
