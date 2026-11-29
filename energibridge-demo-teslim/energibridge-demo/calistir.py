"""
EnergiBridge ile tüm senaryoları otomatik ve tekrarlı olarak ölçen betik.

Neden bu kadar "tören"? Enerji ölçümleri gürültülüdür (arka plan işlemleri,
işlemci sıcaklığı, turbo frekans...). Güvenilir sonuç için:
  1. Isınma   : ölçüm öncesi işlemciyi bir süre çalıştırıp kararlı sıcaklığa getir.
  2. Tekrar   : her varyantı N kez ölç, ortalama ve standart sapma ver.
  3. Karıştır : ölçüm sırasını rastgele yap (A,A,A,B,B,B değil; B,A,B,A...),
                böylece zamanla değişen etkiler (ısınma vb.) tek varyanta binmez.
  4. Dinlenme : ölçümler arasında birkaç saniye bekle (bir önceki ölçümün
                ısısı bir sonrakini etkilemesin).
  5. Taban    : boşta güç ölçülür; programın NET enerjisi hesaplanabilir.

Örnekler:
  python calistir.py --kontrol                    # kurulum doğru mu? (önce bunu çalıştır)
  python calistir.py                              # tüm senaryolar, 10 tekrar
  python calistir.py --hizli --senaryo s3_bekleme # sınıf demosu: hızlı ve tek senaryo
  python calistir.py --tekrar 20 --dinlenme 10    # daha sağlam deney
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import json
import os
import platform
import random
import shutil
import subprocess
import sys
import time
from pathlib import Path

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK / "araclar"))
from enerji import enerji_hesapla, ozet_satirini_coz  # noqa: E402

SENARYOLAR = {
    "s1_siralama": ["bubble", "quick", "yerlesik"],
    "s2_veri_yapisi": ["liste", "kume"],
    "s3_bekleme": ["mesgul", "uyku"],
    "s4_paralellik": ["tek", "coklu"],
}
TABAN = ("s0_taban", "bos")

ALANLAR = ["sira", "senaryo", "varyant", "tekrar", "enerji_j", "sure_s", "ort_guc_w",
           "ozet_enerji_j", "kaynak_sutun", "satir", "tasma", "pp0_j", "dram_j",
           "cikis_kodu", "csv", "zaman"]


def yonetici_mi() -> bool:
    if os.name != "nt":
        return os.geteuid() == 0 if hasattr(os, "geteuid") else False
    try:
        import ctypes
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def energibridge_bul(verilen: str | None) -> str:
    adaylar = []
    if verilen:
        adaylar.append(verilen)
    if os.environ.get("ENERGIBRIDGE"):
        adaylar.append(os.environ["ENERGIBRIDGE"])
    adaylar += [str(KOK / "energibridge" / "energibridge.exe"),
                str(KOK / "energibridge" / "energibridge"),
                str(KOK / "energibridge.exe")]
    for a in adaylar:
        if Path(a).is_file():
            return str(Path(a).resolve())
    yol = shutil.which("energibridge")
    if yol:
        return yol
    sys.exit(
        "HATA: energibridge bulunamadı.\n"
        "  - Releases sayfasından indirdiğin zip'i bu klasörün içine 'energibridge' adlı\n"
        "    klasöre aç (energibridge\\energibridge.exe olacak şekilde), ya da\n"
        "  - --energibridge C:\\yol\\energibridge.exe parametresini ver."
    )


def olc(eb: str, senaryo: str, varyant: str, cikti_csv: Path, aralik_ms: int,
        hizli: bool, ek_arg: list[str] | None = None) -> dict:
    betik = KOK / "senaryolar" / f"{senaryo}.py"
    komut = [eb, "-i", str(aralik_ms), "-o", str(cikti_csv), "--summary", "--",
             sys.executable, str(betik), varyant]
    if hizli:
        komut.append("--hizli")
    if ek_arg:
        komut += ek_arg
    p = subprocess.run(komut, capture_output=True, text=True, encoding="utf-8", errors="replace")
    sonuc = {"cikis_kodu": p.returncode, "stdout": p.stdout, "stderr": p.stderr}
    if p.returncode != 0 or not cikti_csv.exists():
        sonuc["hata"] = (p.stderr or p.stdout).strip()[-800:]
        return sonuc
    try:
        o = enerji_hesapla(str(cikti_csv))
    except ValueError as e:
        sonuc["hata"] = str(e)
        return sonuc
    ozet = ozet_satirini_coz(p.stdout)
    sonuc.update(enerji_j=o.enerji_j, sure_s=o.sure_s, ort_guc_w=o.ort_guc_w,
                 ozet_enerji_j=ozet[0] if ozet else "", kaynak_sutun=o.kaynak_sutun,
                 satir=o.satir_sayisi, tasma=o.tasma_duzeltme,
                 pp0_j=o.ek.get("PP0_ENERGY (J)", ""), dram_j=o.ek.get("DRAM_ENERGY (J)", ""))
    return sonuc


def isinma(saniye: float):
    if saniye <= 0:
        return
    print(f"Isınma: işlemci {saniye:.0f} sn çalıştırılıyor (ölçülmüyor)...", flush=True)
    bitis = time.time() + saniye
    x = 0
    while time.time() < bitis:
        x += sum(i * i for i in range(10_000))


def kontrol(eb: str, aralik: int):
    print(f"EnergiBridge : {eb}")
    print(f"Python       : {sys.executable} ({platform.python_version()})")
    print(f"İşletim sist.: {platform.platform()}")
    print(f"İşlemci      : {platform.processor() or platform.machine()}  ({os.cpu_count()} mantıksal çekirdek)")
    print(f"Yönetici     : {'EVET' if yonetici_mi() else 'HAYIR  <-- Windows’ta terminali “Yönetici olarak çalıştır” ile aç'}")
    gecici = KOK / "sonuclar" / "_kontrol.csv"
    gecici.parent.mkdir(exist_ok=True)
    print("\nDeneme ölçümü: s3_bekleme/mesgul (2 sn)...")
    s = olc(eb, "s3_bekleme", "mesgul", gecici, aralik, False, ["--sure", "2"])
    if "hata" in s:
        print("\nOLMADI. Hata çıktısı:\n" + s["hata"])
        print("\nOlası nedenler (README > Sorun Giderme):\n"
              "  1) Sürücü servisi çalışmıyor  -> kurulum\\surucu_kur.ps1 (yönetici)\n"
              "  2) Terminal yönetici değil     -> PowerShell'i 'Yönetici olarak çalıştır'\n"
              "  3) Defender/antivirüs sürücüyü engelledi -> README'deki notu oku")
        sys.exit(1)
    import pandas as pd
    sutunlar = list(pd.read_csv(gecici, nrows=0).columns)
    enerji_s = [c for c in sutunlar if "ENERGY" in c or "POWER" in c]
    print(f"\nTAMAM! {len(sutunlar)} sütun bulundu. Enerji/güç sütunları: {enerji_s[:6]}")
    print(f"Ölçülen: {s['enerji_j']:.2f} J, {s['sure_s']:.2f} sn, ortalama {s['ort_guc_w']:.1f} W "
          f"(kaynak: {s['kaynak_sutun']})")
    if s.get("ozet_enerji_j") != "":
        print(f"EnergiBridge --summary: {float(s['ozet_enerji_j']):.2f} J")
    print("\nKurulum hazır. Şimdi:  python calistir.py --hizli   (ya da tam deney için: python calistir.py)")


def main():
    ap = argparse.ArgumentParser(description="EnergiBridge deney otomasyonu")
    ap.add_argument("--energibridge", help="energibridge.exe yolu")
    ap.add_argument("--senaryo", nargs="+", choices=list(SENARYOLAR), help="Sadece bu senaryolar")
    ap.add_argument("--tekrar", type=int, help="Her varyant kaç kez ölçülsün (varsayılan 10, hızlıda 3)")
    ap.add_argument("--dinlenme", type=float, help="Ölçümler arası bekleme sn (varsayılan 5, hızlıda 2)")
    ap.add_argument("--isinma", type=float, help="Isınma süresi sn (varsayılan 30, hızlıda 5)")
    ap.add_argument("--taban-tekrar", type=int, default=None, help="Boşta ölçüm sayısı (varsayılan 3, hızlıda 1)")
    ap.add_argument("--aralik", type=int, default=100, help="EnergiBridge örnekleme aralığı ms (varsayılan 100)")
    ap.add_argument("--hizli", action="store_true", help="Sınıf demosu: küçük iş yükü, az tekrar")
    ap.add_argument("--tohum", type=int, default=2026, help="Karıştırma için rastgele tohum")
    ap.add_argument("--cikti", default=str(KOK / "sonuclar"), help="Sonuç klasörü")
    ap.add_argument("--kontrol", action="store_true", help="Sadece kurulumu test et")
    a = ap.parse_args()

    eb = energibridge_bul(a.energibridge)
    if a.kontrol:
        kontrol(eb, a.aralik)
        return

    tekrar = a.tekrar or (3 if a.hizli else 10)
    dinlenme = a.dinlenme if a.dinlenme is not None else (2 if a.hizli else 5)
    isinma_s = a.isinma if a.isinma is not None else (5 if a.hizli else 30)
    taban_n = a.taban_tekrar if a.taban_tekrar is not None else (1 if a.hizli else 3)
    secilen = a.senaryo or list(SENARYOLAR)

    cikti = Path(a.cikti)
    ham = cikti / "ham"
    ham.mkdir(parents=True, exist_ok=True)
    for eski in ham.glob("*.csv"):
        eski.unlink()
    olcum_dosyasi = cikti / "olcumler.csv"

    if os.name == "nt" and not yonetici_mi():
        print("UYARI: Terminal yönetici olarak açılmamış görünüyor; ölçüm başarısız olabilir.\n")

    isler = [(s, v, r) for s in secilen for v in SENARYOLAR[s] for r in range(1, tekrar + 1)]
    random.Random(a.tohum).shuffle(isler)
    isler = [(TABAN[0], TABAN[1], r) for r in range(1, taban_n + 1)] + isler

    meta = {
        "tarih": dt.datetime.now().isoformat(timespec="seconds"),
        "platform": platform.platform(), "islemci": platform.processor() or platform.machine(),
        "cekirdek": os.cpu_count(), "python": platform.python_version(),
        "energibridge": eb, "tekrar": tekrar, "dinlenme_s": dinlenme, "isinma_s": isinma_s,
        "aralik_ms": a.aralik, "hizli": a.hizli, "senaryolar": secilen, "tohum": a.tohum,
    }
    (cikti / "deney_bilgisi.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    toplam = len(isler)
    print(f"{len(secilen)} senaryo, her varyant {tekrar} tekrar, toplam {toplam} ölçüm "
          f"(sıra karıştırıldı, tohum={a.tohum}).")
    print("Ölçüm boyunca bilgisayarı kullanma, diğer programları kapat, şarja tak.\n")
    isinma(isinma_s)

    with open(olcum_dosyasi, "w", newline="", encoding="utf-8") as f:
        yazici = csv.DictWriter(f, fieldnames=ALANLAR)
        yazici.writeheader()
        hatalar = 0
        for i, (s, v, r) in enumerate(isler, 1):
            dosya = ham / f"{s}__{v}__{r:02d}.csv"
            print(f"[{i:3d}/{toplam}] {s:15s} {v:9s} tekrar {r:2d} ... ", end="", flush=True)
            sonuc = olc(eb, s, v, dosya, a.aralik, a.hizli)
            if "hata" in sonuc:
                hatalar += 1
                print("HATA\n      " + sonuc["hata"].replace("\n", "\n      "))
                if hatalar >= 3 and i <= 3:
                    sys.exit("\nİlk ölçümler başarısız. Önce 'python calistir.py --kontrol' çalıştır.")
                continue
            print(f"{sonuc['enerji_j']:8.2f} J  {sonuc['sure_s']:6.2f} sn  {sonuc['ort_guc_w']:6.1f} W")
            yazici.writerow({
                "sira": i, "senaryo": s, "varyant": v, "tekrar": r,
                **{k: sonuc[k] for k in ["enerji_j", "sure_s", "ort_guc_w", "ozet_enerji_j",
                                          "kaynak_sutun", "satir", "tasma", "pp0_j", "dram_j",
                                          "cikis_kodu"]},
                "csv": str(dosya.relative_to(cikti)), "zaman": dt.datetime.now().isoformat(timespec="seconds"),
            })
            f.flush()
            if i < toplam:
                time.sleep(dinlenme)

    print(f"\nBitti. Ölçümler: {olcum_dosyasi}")
    print("Şimdi analiz için:  python analiz.py")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nDurduruldu. O ana kadarki ölçümler sonuclar/olcumler.csv içinde.")
