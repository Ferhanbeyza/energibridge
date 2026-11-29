#Requires -RunAsAdministrator
<#
  EnergiBridge icin kurulan "rapl" surucu servisini durdurur ve siler.
  Demo/odev bittikten sonra calistirman onerilir (surucu bilinen bir guvenlik
  aciga sahip WinRing0 tabanlidir; gereksiz yere yuklu kalmamali).
  Kullanim (YONETICI PowerShell):
    powershell -ExecutionPolicy Bypass -File kurulum\surucu_kaldir.ps1
#>
sc.exe stop rapl | Out-Host
sc.exe delete rapl | Out-Host
Write-Host "'rapl' servisi kaldirildi (bilgisayari yeniden baslatman gerekebilir)." -ForegroundColor Green
