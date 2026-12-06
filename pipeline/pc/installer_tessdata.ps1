# Langues de Tesseract (coreen, japonais, russe) SANS droits administrateur : dossier utilisateur %LOCALAPPDATA%\ShadowLedger\tessdata.
# Le pipeline (pc.py) utilise ce dossier tout seul s'il existe (variable TESSDATA_PREFIX donnee a tesseract).
$ErrorActionPreference = "Stop"
$dossier = Join-Path $env:LOCALAPPDATA "ShadowLedger\tessdata"
New-Item -ItemType Directory -Force -Path $dossier | Out-Null
$exe = $null
foreach ($c in @("$env:ProgramFiles\Tesseract-OCR\tesseract.exe", "${env:ProgramFiles(x86)}\Tesseract-OCR\tesseract.exe", "$env:LOCALAPPDATA\Programs\Tesseract-OCR\tesseract.exe")) { if (Test-Path $c) { $exe = $c; break } }
if (-not $exe) { $g = Get-Command tesseract -ErrorAction SilentlyContinue; if ($g) { $exe = $g.Source } }
if (-not $exe) { Write-Host "ATTENTION : Tesseract introuvable, langues non installees."; exit 0 }
$source = Join-Path (Split-Path $exe) "tessdata"
foreach ($l in @("eng", "osd")) {                      # l'anglais et osd viennent de l'installation de Tesseract
  $dest = Join-Path $dossier "$l.traineddata"
  $src = Join-Path $source "$l.traineddata"
  if ((-not (Test-Path $dest)) -and (Test-Path $src)) { Copy-Item $src $dest }
}
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
foreach ($l in @("kor", "jpn", "rus")) {         # rus : client du jeu en russe (06/12, dBlrS78-zmA)
  $dest = Join-Path $dossier "$l.traineddata"
  $deja = Join-Path $source "$l.traineddata"
  if (Test-Path $dest) { continue }
  if (Test-Path $deja) { Copy-Item $deja $dest; continue }
  Write-Host "Telechargement de la langue $l ..."
  try { Invoke-WebRequest -UseBasicParsing -Uri "https://github.com/tesseract-ocr/tessdata_fast/raw/main/$l.traineddata" -OutFile $dest }
  catch { Write-Host "ATTENTION : telechargement de $l impossible ($($_.Exception.Message))"; if (Test-Path $dest) { Remove-Item $dest } }
}
$env:TESSDATA_PREFIX = $dossier
$langues = (& $exe --list-langs 2>&1) -join " "
if (($langues -match "kor") -and ($langues -match "jpn") -and ($langues -match "rus") -and ($langues -match "eng")) { Write-Host "Tesseract : anglais, coreen, japonais et russe OK." }
else { Write-Host "ATTENTION : il manque encore une langue (kor/jpn/rus). Copie ce texte a Claude. Les videos BOT et GB (anglais) marchent quand meme." }
