# Verifie ffmpeg et Tesseract (chemins connus, y compris AppData), installe avec winget SEULEMENT s'ils sont introuvables,
# re-verifie, et ne s'arrete jamais : le .bat continue toujours jusqu'a l'etape 6.
$ErrorActionPreference = "Continue"
function Trouver($nom) {
  $c = @()
  if ($nom -eq "tesseract") {
    $c += "$env:ProgramFiles\Tesseract-OCR\tesseract.exe", "${env:ProgramFiles(x86)}\Tesseract-OCR\tesseract.exe", "$env:LOCALAPPDATA\Programs\Tesseract-OCR\tesseract.exe"
  } else {
    $c += "$env:LOCALAPPDATA\Microsoft\WinGet\Links\ffmpeg.exe", "$env:ProgramFiles\ffmpeg\bin\ffmpeg.exe", "C:\ffmpeg\bin\ffmpeg.exe"
    $pk = "$env:LOCALAPPDATA\Microsoft\WinGet\Packages"
    if (Test-Path $pk) { $c += (Get-ChildItem $pk -Recurse -Filter ffmpeg.exe -ErrorAction SilentlyContinue | ForEach-Object { $_.FullName }) }
  }
  foreach ($x in $c) { if ($x -and (Test-Path $x)) { return $x } }
  $g = Get-Command $nom -ErrorAction SilentlyContinue
  if ($g) { return $g.Source }
  return $null
}
foreach ($o in @(@("ffmpeg", "Gyan.FFmpeg"), @("tesseract", "UB-Mannheim.TesseractOCR"))) {
  $nom, $id = $o
  $p = Trouver $nom
  if ($p) { Write-Host "$nom : deja la ($p)"; continue }
  Write-Host "$nom manque : installation automatique (accepte la fenetre Windows si elle apparait)..."
  try { & winget install -e --id $id --accept-package-agreements --accept-source-agreements --silent 2>&1 | Out-Host } catch { Write-Host "winget : $($_.Exception.Message)" }
  $p = Trouver $nom
  if ($p) { Write-Host "$nom : installe ($p)" }
  else { Write-Host "ATTENTION : $nom introuvable meme apres l'installation. Ferme la fenetre, rouvre-la, relance 0_demarrer.bat. Si ca persiste, copie ce texte a Claude." }
}
exit 0
