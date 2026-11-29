"""
EnergiBridge CSV dosyalarını okuyup enerji / güç hesaplayan ortak yardımcılar.

EnergiBridge'in CSV'si hakkında bilinmesi gerekenler (kaynak kodundan):
  * İlk iki sütun: Delta (ms, önceki ölçümden beri geçen süre) ve Time (Unix ms).
  * Intel işlemcide: PACKAGE_ENERGY (J), PP0_ENERGY (J) (çekirdekler),
    PP1_ENERGY (J) (dahili GPU), DRAM_ENERGY (J) sütunları vardır.
  * AMD işlemcide: CPU_ENERGY (J) ve çekirdek başına CORE{n}_ENERGY (J).
  * Apple (macOS): CPU_POWER (Watts) / SYSTEM_POWER (Watts) -> anlık güç.
  * "(J)" sütunları KÜMÜLATİF sayaçtır: enerji = son değer - ilk değer.
    Donanım sayacı 32 bittir ve uzun ölçümlerde başa sarabilir (taşma);
    bu durumda farkı negatif çıkan satır tespit edilip düzeltilir.

Öncelik sırası EnergiBridge'in kendi --summary hesabıyla aynıdır:
  CPU_POWER > SYSTEM_POWER > CPU_ENERGY > PACKAGE_ENERGY
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import numpy as np
import pandas as pd

ENERJI_SUTUNLARI = ["CPU_ENERGY (J)", "PACKAGE_ENERGY (J)"]
GUC_SUTUNLARI = ["CPU_POWER (Watts)", "SYSTEM_POWER (Watts)"]
OZET_REGEX = re.compile(r"Energy consumption in joules:\s*([0-9.eE+-]+)\s*for\s*([0-9.eE+-]+)\s*sec")


@dataclass
class Olcum:
    enerji_j: float          # toplam enerji (J)
    sure_s: float            # ölçülen süre (sn)
    ort_guc_w: float         # ortalama güç (W)
    kaynak_sutun: str        # hangi sütundan hesaplandı
    satir_sayisi: int
    tasma_duzeltme: int      # kaç satırda sayaç taşması düzeltildi
    ek: dict                 # varsa PP0 / DRAM vb. alt bileşenler (J)


def csv_oku(yol: str) -> pd.DataFrame:
    df = pd.read_csv(yol)
    df.columns = [c.strip() for c in df.columns]
    return df


def _sayac_farklari(seri: pd.Series) -> tuple[np.ndarray, int]:
    """Kümülatif sayaçtan satır satır farkları çıkarır, taşmaları düzeltir."""
    d = np.diff(seri.to_numpy(dtype=float))
    negatif = d < 0
    n_tasma = int(negatif.sum())
    if n_tasma:
        pozitif = d[~negatif]
        # Taşan aralığın gerçek değeri bilinemez; komşu aralıkların ortalamasıyla doldur.
        d[negatif] = pozitif.mean() if len(pozitif) else 0.0
    return d, n_tasma


def anlik_guc(df: pd.DataFrame) -> pd.DataFrame:
    """Zaman (sn) ve anlık güç (W) tablosu döndürür - grafik için."""
    t = (df["Time"] - df["Time"].iloc[0]) / 1000.0
    for s in GUC_SUTUNLARI:
        if s in df.columns:
            return pd.DataFrame({"t": t, "guc_w": df[s].astype(float)})
    for s in ENERJI_SUTUNLARI:
        if s in df.columns:
            d, _ = _sayac_farklari(df[s])
            dt = np.diff(df["Time"].to_numpy(dtype=float)) / 1000.0
            dt[dt <= 0] = np.nan
            return pd.DataFrame({"t": t.iloc[1:].to_numpy(), "guc_w": d / dt})
    raise ValueError("CSV'de enerji/güç sütunu yok")


def enerji_hesapla(yol: str) -> Olcum:
    df = csv_oku(yol)
    if len(df) < 2:
        raise ValueError(f"{yol}: en az 2 ölçüm satırı gerekli (program çok kısa sürmüş olabilir)")
    sure = (df["Time"].iloc[-1] - df["Time"].iloc[0]) / 1000.0

    for s in GUC_SUTUNLARI:
        if s in df.columns:
            dt = df["Delta"].to_numpy(dtype=float)[1:] / 1000.0
            e = float((df[s].to_numpy(dtype=float)[1:] * dt).sum())
            return Olcum(e, sure, e / sure if sure else float("nan"), s, len(df), 0, {})

    for s in ENERJI_SUTUNLARI:
        if s in df.columns:
            d, n_tasma = _sayac_farklari(df[s])
            e = float(d.sum())
            ek = {}
            for alt in ["PACKAGE_ENERGY (J)", "PP0_ENERGY (J)", "PP1_ENERGY (J)", "DRAM_ENERGY (J)"]:
                if alt in df.columns and alt != s:
                    ek[alt] = float(_sayac_farklari(df[alt])[0].sum())
            return Olcum(e, sure, e / sure if sure else float("nan"), s, len(df), n_tasma, ek)

    raise ValueError(
        f"{yol}: enerji sütunu bulunamadı. Sütunlar: {list(df.columns)[:12]}...\n"
        "Windows'ta sürücü (rapl servisi) çalışmıyor ya da terminal yönetici olarak açılmamış olabilir."
    )


def ozet_satirini_coz(stdout: str) -> tuple[float, float] | None:
    """EnergiBridge --summary çıktısından (joule, saniye) okur."""
    m = OZET_REGEX.search(stdout or "")
    return (float(m.group(1)), float(m.group(2))) if m else None
