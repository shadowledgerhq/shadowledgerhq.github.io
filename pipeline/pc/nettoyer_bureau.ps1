# 25/12 : rien de Shadow Ledger sur le Bureau (demande d'Alexis). Retire, a chaque passage, les raccourcis vers le projet
# (dont "SLA - reparer et lancer") et les copies de nos .bat. Ne touche a rien d'autre ; ne cree jamais rien sur le Bureau.
$ErrorActionPreference = "SilentlyContinue"
$shell = New-Object -ComObject WScript.Shell
$bureaux = @([Environment]::GetFolderPath("Desktop"), [Environment]::GetFolderPath("CommonDesktopDirectory")) | Where-Object { $_ -and (Test-Path $_) }
foreach ($bureau in $bureaux) {
  Get-ChildItem -LiteralPath $bureau -File -Force | ForEach-Object {
    $notre = $false
    if ($_.Extension -eq ".lnk") {
      $l = $shell.CreateShortcut($_.FullName)
      $notre = ($_.BaseName -like "SLA - *") -or ("$($l.TargetPath) $($l.Arguments) $($l.WorkingDirectory)" -like "*shadowledgerhq*")
    } elseif ($_.Extension -eq ".bat") {
      $notre = [bool](Select-String -LiteralPath $_.FullName -Pattern "Shadow Ledger|shadowledgerhq" -Quiet)
    }
    if ($notre) {
      Remove-Item -LiteralPath $_.FullName -Force
      if (-not (Test-Path -LiteralPath $_.FullName)) { Write-Host "Bureau : $($_.Name) retire." }
    }
  }
}
exit 0
