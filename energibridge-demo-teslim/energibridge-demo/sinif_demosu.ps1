<#
  SINIF DEMOSU: kurulumu kontrol eder, kisa olcumleri yapar, raporu tarayicida acar.
  Kullanim (YONETICI PowerShell, proje klasorunde):
    powershell -ExecutionPolicy Bypass -File sinif_demosu.ps1
    powershell -ExecutionPolicy Bypass -File sinif_demosu.ps1 -Senaryo s3_bekleme,s4_paralellik -Tekrar 3
  Varsayilan: dort senaryonun hepsi, her varyant 3 tekrar, yaklasik 3 dakika.
#>
param(
    [string[]]$Senaryo = @("s1_siralama", "s2_veri_yapisi", "s3_bekleme", "s4_paralellik"),
    [int]$Tekrar = 3
)
Set-Location $PSScriptRoot
$Senaryo = @($Senaryo | ForEach-Object { $_ -split ',' } | Where-Object { $_ })
$py = if (Get-Command python -ErrorAction SilentlyContinue) { "python" } else { "py" }

$admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole(
    [Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $admin) { Write-Host "UYARI: PowerShell'i 'Yonetici olarak calistir' ile acmalisin." -ForegroundColor Yellow }

Write-Host "`n=== 1) Kurulum kontrolu ===" -ForegroundColor Cyan
& $py calistir.py --kontrol
if ($LASTEXITCODE -ne 0) { exit 1 }

Write-Host "`n=== 2) Olcumler (hizli mod) ===" -ForegroundColor Cyan
& $py calistir.py --hizli --senaryo $Senaryo --tekrar $Tekrar --cikti sonuclar_demo
if ($LASTEXITCODE -ne 0) { exit 1 }

Write-Host "`n=== 3) Analiz ve rapor ===" -ForegroundColor Cyan
& $py analiz.py --cikti sonuclar_demo
