# 24/12 : pc lycee, 19 Go de telechargements de mises a jour Windows gardes sur un disque de 119 Go (3,8 Go libres).
# Vide ce cache (Windows le retelecharge au besoin). Droits administrateur necessaires : Windows demande "Oui" une fois.
# Ne fait rien si le disque a plus de 15 Go libres ou si le cache pese moins de 5 Go.
param([switch]$Admin)
$ErrorActionPreference = "SilentlyContinue"
$cache = Join-Path $env:SystemRoot "SoftwareDistribution\Download"
function Libre { (Get-PSDrive ($env:SystemDrive.TrimEnd(':'))).Free / 1GB }
if (-not $Admin) {
  if ((Libre) -ge 15) { exit 0 }
  $go = (Get-ChildItem $cache -Recurse -Force -File | Measure-Object Length -Sum).Sum / 1GB
  if ($go -and $go -lt 5) { exit 0 }
  Write-Host "Disque presque plein : nettoyage des mises a jour Windows deja telechargees. Reponds OUI a la fenetre Windows."
  try { Start-Process powershell -Verb RunAs -Wait -ErrorAction Stop -ArgumentList "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`" -Admin" }
  catch { Write-Host "Nettoyage refuse ou impossible : le passage continue." }
  Write-Host ("Disque : {0:N1} Go libres." -f (Libre))
  exit 0
}
$services = @("wuauserv", "bits") | Where-Object { (Get-Service $_).Status -eq "Running" }
Stop-Service wuauserv, bits -Force
Remove-Item (Join-Path $cache "*") -Recurse -Force
$services | ForEach-Object { Start-Service $_ }
