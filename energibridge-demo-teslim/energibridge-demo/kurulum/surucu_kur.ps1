#Requires -RunAsAdministrator
<#
  EnergiBridge icin Windows surucusunu (LibreHardwareMonitor.sys) "rapl" adli
  bir cekirdek servisi olarak kurar ve baslatir.
  Kullanim (YONETICI PowerShell):
    powershell -ExecutionPolicy Bypass -File kurulum\surucu_kur.ps1
    powershell -ExecutionPolicy Bypass -File kurulum\surucu_kur.ps1 -SysYolu C:\yol\LibreHardwareMonitor.sys
  Isin bitince kaldirmak icin: kurulum\surucu_kaldir.ps1
#>
param([string]$SysYolu)

$kok = Split-Path -Parent $PSScriptRoot
if (-not $SysYolu) {
    $adaylar = @("$kok\energibridge\LibreHardwareMonitor.sys", "$kok\LibreHardwareMonitor.sys")
    $SysYolu = $adaylar | Where-Object { Test-Path $_ } | Select-Object -First 1
}
if (-not $SysYolu -or -not (Test-Path $SysYolu)) {
    Write-Host "HATA: LibreHardwareMonitor.sys bulunamadi." -ForegroundColor Red
    Write-Host "EnergiBridge zip dosyasini proje icindeki 'energibridge' klasorune ac ya da -SysYolu ver."
    exit 1
}
$SysYolu = (Resolve-Path $SysYolu).Path
Write-Host "Surucu dosyasi: $SysYolu"

# Internetten indirilen dosyalardaki "engellendi" isaretini kaldir
Get-ChildItem (Split-Path $SysYolu) -File | Unblock-File -ErrorAction SilentlyContinue

sc.exe query rapl *> $null
if ($LASTEXITCODE -eq 0) {
    Write-Host "'rapl' servisi zaten kayitli."
} else {
    sc.exe create rapl type= kernel binPath= "$SysYolu" | Out-Host
    if ($LASTEXITCODE -ne 0) { Write-Host "Servis olusturulamadi." -ForegroundColor Red; exit 1 }
}

$cikti = sc.exe start rapl 2>&1
if ($LASTEXITCODE -eq 0 -or $LASTEXITCODE -eq 1056) {
    Write-Host "TAMAM: 'rapl' surucusu calisiyor." -ForegroundColor Green
} else {
    Write-Host "Surucu baslatilamadi (kod $LASTEXITCODE):" -ForegroundColor Red
    $cikti | Out-Host
    Write-Host "Windows Defender / Bellek Butunlugu surucuyu engellemis olabilir. README > Sorun Giderme bolumune bak."
    exit 1
}
sc.exe query rapl | Out-Host
Write-Host "Simdi kontrol et:  python calistir.py --kontrol"
