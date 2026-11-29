"""
calistir.py'nin ürettiği ölçümleri analiz eder: özet tablolar, istatistiksel
testler, grafikler ve sınıfta gösterilecek tek dosyalık bir HTML rapor.

Kullanım:
  python analiz.py                 # sonuclar/ klasörünü analiz eder, raporu açar
  python analiz.py --acma          # raporu tarayıcıda açma
  python analiz.py --cikti baska/  # başka bir sonuç klasörü

Üretilenler (sonuclar/ altında):
  ozet.csv, testler.csv, grafikler/*.png, rapor.html
"""
from __future__ import annotations

import argparse
import base64
import html
import json
import sys
import webbrowser
from itertools import combinations
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK / "araclar"))
from enerji import anlik_guc, csv_oku  # noqa: E402

try:
    from scipy import stats
except ImportError:  # scipy yoksa testler atlanır
    stats = None

# Varyantların sabit sırası ve renkleri (renk varyantın kimliğini taşır, sırasını değil)
VARYANT_SIRASI = {
    "s1_siralama": ["bubble", "quick", "yerlesik"],
    "s2_veri_yapisi": ["liste", "kume"],
    "s3_bekleme": ["mesgul", "uyku"],
    "s4_paralellik": ["tek", "coklu"],
}
RENKLER = ["#257de0", "#f47230", "#00b894"]  # kategorik slot 1-3
METIN, METIN2, IZGARA = "#191919", "#666666", "#e6e6e6"

BASLIK = {
    "s1_siralama": "Senaryo 1 · Algoritma seçimi (sıralama)",
    "s2_veri_yapisi": "Senaryo 2 · Veri yapısı (liste ve küme)",
    "s3_bekleme": "Senaryo 3 · Bekleme biçimi (meşgul bekleme ve uyku)",
    "s4_paralellik": "Senaryo 4 · Paralellik (tek ve çok çekirdek)",
}
SORU = {
    "s1_siralama": "Algoritmanın karmaşıklığı enerjiye nasıl yansıyor?",
    "s2_veri_yapisi": "Tek kelimelik bir değişiklik (list → set) ne kadar enerji kazandırır?",
    "s3_bekleme": "Aynı sürede biten iki program aynı enerjiyi mi harcar?",
    "s4_paralellik": "Daha hızlı olan her zaman daha az enerji mi harcar?",
}
ETIKET = {
    "bubble": "Bubble sort", "quick": "Quicksort", "yerlesik": "sorted()",
    "liste": "list", "kume": "set", "mesgul": "Meşgul bekleme", "uyku": "time.sleep",
    "tek": "Tek çekirdek", "coklu": "Çok çekirdek", "bos": "Boşta",
}

plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": IZGARA, "axes.labelcolor": METIN2,
    "xtick.color": METIN2, "ytick.color": METIN2, "axes.titlecolor": METIN,
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": IZGARA, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "figure.dpi": 110, "savefig.bbox": "tight",
})


def renk(senaryo, varyant):
    return RENKLER[VARYANT_SIRASI[senaryo].index(varyant) % len(RENKLER)]


# ---------------------------------------------------------------- hesaplar
def ozet_cikar(df: pd.DataFrame, taban_w: float | None) -> pd.DataFrame:
    satirlar = []
    for (s, v), g in df.groupby(["senaryo", "varyant"], sort=False):
        e = g["enerji_j"]
        z = (e - e.mean()) / e.std(ddof=1) if len(e) > 2 and e.std(ddof=1) > 0 else e * 0
        net = g["enerji_j"] - taban_w * g["sure_s"] if taban_w is not None else pd.Series(dtype=float)
        satirlar.append({
            "senaryo": s, "varyant": v, "n": len(g),
            "enerji_ort_j": e.mean(), "enerji_std_j": e.std(ddof=1) if len(e) > 1 else 0.0,
            "enerji_medyan_j": e.median(), "sure_ort_s": g["sure_s"].mean(),
            "guc_ort_w": g["ort_guc_w"].mean(),
            "net_enerji_ort_j": net.mean() if len(net) else np.nan,
            "aykiri_sayisi": int((z.abs() > 3).sum()),
        })
    oz = pd.DataFrame(satirlar)
    oz["degisim_katsayisi_%"] = 100 * oz["enerji_std_j"] / oz["enerji_ort_j"]
    oz["en_iyiye_gore_kat"] = oz.groupby("senaryo")["enerji_ort_j"].transform(lambda x: x / x.min())
    sira = {s: i for i, s in enumerate(VARYANT_SIRASI)}
    oz["_s"] = oz["senaryo"].map(sira)
    oz["_v"] = [VARYANT_SIRASI[s].index(v) for s, v in zip(oz.senaryo, oz.varyant)]
    return oz.sort_values(["_s", "_v"]).drop(columns=["_s", "_v"]).reset_index(drop=True)


def testler_cikar(df: pd.DataFrame) -> pd.DataFrame:
    satirlar = []
    for s, g in df.groupby("senaryo", sort=False):
        for a, b in combinations(VARYANT_SIRASI[s], 2):
            x = g.loc[g.varyant == a, "enerji_j"].to_numpy()
            y = g.loc[g.varyant == b, "enerji_j"].to_numpy()
            if len(x) < 2 or len(y) < 2:
                continue
            sp = np.sqrt(((len(x) - 1) * x.var(ddof=1) + (len(y) - 1) * y.var(ddof=1)) / (len(x) + len(y) - 2))
            d = (x.mean() - y.mean()) / sp if sp > 0 else np.inf
            satir = {"senaryo": s, "a": a, "b": b, "ort_a_j": x.mean(), "ort_b_j": y.mean(),
                     "fark_%": 100 * (x.mean() - y.mean()) / y.mean(), "cohen_d": d}
            if stats is not None:
                satir["welch_p"] = stats.ttest_ind(x, y, equal_var=False).pvalue
                satir["mann_whitney_p"] = stats.mannwhitneyu(x, y, alternative="two-sided").pvalue
            satirlar.append(satir)
    ts = pd.DataFrame(satirlar)
    if not ts.empty:
        ts = ts.sort_values("senaryo", key=lambda x: x.map({k: i for i, k in enumerate(VARYANT_SIRASI)}),
                            kind="stable").reset_index(drop=True)
    return ts


# ---------------------------------------------------------------- grafikler
def grafik_enerji(df, s, klasor):
    vs = [v for v in VARYANT_SIRASI[s] if v in set(df.varyant)]
    g = df[df.senaryo == s]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10, 3.6))
    for i, v in enumerate(vs):
        e = g.loc[g.varyant == v, "enerji_j"]
        ax1.bar(i, e.mean(), width=0.6, color=renk(s, v), yerr=e.std(ddof=1) if len(e) > 1 else 0,
                capsize=4, error_kw={"elinewidth": 1, "ecolor": METIN2})
        jit = np.random.default_rng(i).uniform(-0.12, 0.12, len(e))
        ax1.scatter(i + jit, e, s=14, color=METIN, alpha=0.55, zorder=3, linewidths=0)
        ust = max(e.mean() + (e.std(ddof=1) if len(e) > 1 else 0), e.max())
        ax1.annotate(f"{e.mean():.1f} J", (i, ust), xytext=(0, 4), textcoords="offset points",
                     ha="center", va="bottom", color=METIN, fontsize=9)
    ax1.set_ylim(0, g["enerji_j"].max() * 1.18)
    ax1.set_xticks(range(len(vs)), [ETIKET.get(v, v) for v in vs])
    ax1.set_ylabel("Enerji (J)")
    ax1.set_title("Toplam enerji: ortalama ± std, noktalar = tek tek ölçümler", fontsize=10, loc="left")
    ax1.grid(axis="x", visible=False)

    for v in vs:
        h = g[g.varyant == v]
        ax2.scatter(h.sure_s, h.enerji_j, s=40, color=renk(s, v), edgecolors="white", linewidths=1.2,
                    label=ETIKET.get(v, v), zorder=3)
    ax2.set_xlabel("Süre (sn)")
    ax2.set_ylabel("Enerji (J)")
    ax2.set_title("Enerji ve süre ilişkisi", fontsize=10, loc="left")
    ax2.legend(frameon=False, fontsize=9)
    fig.suptitle(BASLIK[s], x=0.01, y=1.0, ha="left", fontsize=12, color=METIN)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    yol = klasor / f"enerji_{s}.png"
    fig.savefig(yol)
    plt.close(fig)
    return yol


def grafik_guc_zaman(df, s, sonuc_klasoru, klasor, taban_w):
    """Her varyant için medyan enerjili ölçümün anlık güç eğrisi."""
    vs = [v for v in VARYANT_SIRASI[s] if v in set(df.varyant)]
    fig, ax = plt.subplots(figsize=(10, 3.6))
    ust = 0.0
    cizilen = 0
    for v in vs:
        h = df[(df.senaryo == s) & (df.varyant == v)]
        temsil = h.iloc[(h.enerji_j - h.enerji_j.median()).abs().argsort().iloc[0]]
        try:
            pz = anlik_guc(csv_oku(str(sonuc_klasoru / temsil.csv)))
        except Exception:
            continue
        ax.plot(pz.t, pz.guc_w, color=renk(s, v), lw=2, label=f"{ETIKET.get(v, v)} ({temsil.sure_s:.1f} sn)")
        ust = max(ust, float(np.nanmax(pz.guc_w)))
        cizilen += 1
    if not cizilen:  # ham CSV'ler yoksa (ör. sadece olcumler.csv paylaşıldıysa) grafiği atla
        plt.close(fig)
        return None
    if taban_w is not None:
        ax.axhline(taban_w, color=METIN2, lw=1, ls="--")
        ax.annotate(f"boşta güç ≈ {taban_w:.1f} W", (0, taban_w), xycoords=("axes fraction", "data"),
                    xytext=(4, -4), textcoords="offset points", ha="left", va="top", color=METIN2, fontsize=8.5)
    ax.set_xlabel("Zaman (sn)")
    ax.set_ylabel("Anlık güç (W)")
    ax.set_ylim(0, (ust or 1) * 1.35)
    ax.set_title(f"{BASLIK[s]}: zamana göre güç (eğrinin altındaki alan = enerji)", fontsize=10.5, loc="left")
    ax.legend(frameon=False, fontsize=9, loc="upper center", ncol=len(vs))
    yol = klasor / f"guc_zaman_{s}.png"
    fig.savefig(yol)
    plt.close(fig)
    return yol


# ---------------------------------------------------------------- yorumlar
def p_metni(p):
    if p is None or (isinstance(p, float) and np.isnan(p)):
        return ""
    return ("Fark istatistiksel olarak anlamlı (Welch t-testi, p &lt; 0,05)" if p < 0.05
            else f"Fark istatistiksel olarak anlamlı değil (Welch t-testi, p = {p:.2f})")


def yorum_uret(s, oz, ts):
    o = oz[oz.senaryo == s].set_index("varyant")
    if o.empty:
        return []
    en_iyi = o.enerji_ort_j.idxmin()
    m = []
    m.append(f"En az enerji harcayan: <b>{ETIKET.get(en_iyi, en_iyi)}</b> "
             f"({o.loc[en_iyi, 'enerji_ort_j']:.2f} J, {o.loc[en_iyi, 'sure_ort_s']:.2f} sn, "
             f"ortalama {o.loc[en_iyi, 'guc_ort_w']:.1f} W).")
    for v in o.index:
        if v == en_iyi:
            continue
        kat = o.loc[v, "enerji_ort_j"] / o.loc[en_iyi, "enerji_ort_j"]
        sure_kat = o.loc[v, "sure_ort_s"] / o.loc[en_iyi, "sure_ort_s"]
        guc_kat = o.loc[v, "guc_ort_w"] / o.loc[en_iyi, "guc_ort_w"]
        p = None
        if not ts.empty and "welch_p" in ts:
            r = ts[(ts.senaryo == s) & (((ts.a == v) & (ts.b == en_iyi)) | ((ts.a == en_iyi) & (ts.b == v)))]
            p = r.welch_p.iloc[0] if len(r) else None
        pm = p_metni(p)
        m.append(f"<b>{ETIKET.get(v, v)}</b>, en iyi varyanta ({ETIKET.get(en_iyi, en_iyi)}) göre <b>{kat:.2f} kat</b> "
                 f"enerji harcadı (süre {sure_kat:.2f} kat, ortalama güç {guc_kat:.2f} kat)." + (f" {pm}." if pm else ""))
    # Senaryoya özel, veriye bağlı yorum
    if s == "s3_bekleme" and {"mesgul", "uyku"} <= set(o.index):
        sk = o.loc["mesgul", "sure_ort_s"] / o.loc["uyku", "sure_ort_s"]
        gk = o.loc["mesgul", "guc_ort_w"] / o.loc["uyku", "guc_ort_w"]
        m.append(f"Süreler neredeyse aynı (oran {sk:.2f}); farkın kaynağı güç (oran {gk:.2f}). "
                 "Enerji = güç × süre olduğundan, aynı sürede biten iki program çok farklı enerji harcayabilir. "
                 "Süre ölçmek enerjiyi ölçmenin yerini tutmaz.")
    if s == "s4_paralellik" and {"tek", "coklu"} <= set(o.index):
        hiz = o.loc["tek", "sure_ort_s"] / o.loc["coklu", "sure_ort_s"]
        gk = o.loc["coklu", "guc_ort_w"] / o.loc["tek", "guc_ort_w"]
        ek = o.loc["coklu", "enerji_ort_j"] / o.loc["tek", "enerji_ort_j"]
        if ek < 0.95:
            sonuc = ("Çok çekirdek hem daha hızlı hem daha az enerji harcadı: gücün artışı sürenin kısalmasından "
                     "daha küçük kaldı. Sabit (boşta) güç daha kısa süre ödendiği için de kazanç var (race to idle).")
        elif ek > 1.05:
            sonuc = ("Çok çekirdek daha hızlı ama daha FAZLA enerji harcadı: güç, sürenin kısaldığından daha çok arttı "
                     "(yüksek frekans/voltaj, süreç başlatma maliyeti). Hızlı olan her zaman yeşil değildir.")
        else:
            sonuc = "Enerjiler birbirine çok yakın: kazanılan süre, artan güçle neredeyse tamamen dengelendi."
        m.append(f"Çok çekirdek {hiz:.2f} kat hızlı, ama ortalama gücü {gk:.2f} kat yüksek; enerji oranı {ek:.2f}. {sonuc}")
    if s == "s1_siralama":
        m.append("Algoritma karmaşıklığı (O(n²) ve O(n log n)) doğrudan süreye, süre de enerjiye yansıyor. "
                 "Güçler benzer olduğu için burada enerji farkının neredeyse tamamı süreden geliyor. "
                 "Çok kısa süren varyantlarda ölçülen enerjinin büyük kısmı Python'un açılış maliyetidir.")
    if s == "s2_veri_yapisi":
        m.append("Kod neredeyse aynı, tek fark veri yapısı. Doğru veri yapısını seçmek en ucuz yeşil yazılım "
                 "tekniklerinden biri.")
    cv = o["degisim_katsayisi_%"].max()
    if cv > 10:
        m.append(f"Not: Bazı varyantlarda değişkenlik yüksek (değişim katsayısı en fazla %{cv:.0f}). "
                 "Arka plan işlemlerini kapatıp tekrar sayısını artırmak sonucu güçlendirir.")
    return m


# ---------------------------------------------------------------- rapor
def img(yol: Path) -> str:
    return "data:image/png;base64," + base64.b64encode(yol.read_bytes()).decode()


def tablo_html(o: pd.DataFrame) -> str:
    satir = []
    for _, r in o.iterrows():
        net = f"{r.net_enerji_ort_j:.2f}" if not np.isnan(r.net_enerji_ort_j) else "–"
        satir.append(
            f"<tr><td>{html.escape(ETIKET.get(r.varyant, r.varyant))}</td><td>{r.n}</td>"
            f"<td>{r.enerji_ort_j:.2f} ± {r.enerji_std_j:.2f}</td><td>{r.enerji_medyan_j:.2f}</td>"
            f"<td>{net}</td><td>{r.sure_ort_s:.2f}</td><td>{r.guc_ort_w:.1f}</td>"
            f"<td>{r['degisim_katsayisi_%']:.1f}%</td><td>{r.en_iyiye_gore_kat:.2f}×</td></tr>")
    return ("<table><thead><tr><th>Varyant</th><th>n</th><th>Enerji (J) ort ± std</th><th>Medyan (J)</th>"
            "<th>Net enerji (J)</th><th>Süre (sn)</th><th>Ort. güç (W)</th><th>Değişkenlik</th>"
            "<th>En iyiye göre</th></tr></thead><tbody>" + "".join(satir) + "</tbody></table>")


def rapor_yaz(cikti, meta, df, oz, ts, grafikler, taban_w):
    bolumler = []
    for s in [s for s in VARYANT_SIRASI if s in set(df.senaryo)]:
        yorumlar = "".join(f"<li>{y}</li>" for y in yorum_uret(s, oz, ts))
        bolumler.append(f"""
<section>
  <h2>{BASLIK[s]}</h2>
  <p class="soru">Soru: {SORU[s]}</p>
  {tablo_html(oz[oz.senaryo == s])}
  <img src="{img(grafikler[s][0])}" alt="{BASLIK[s]} enerji grafiği">
  {f'<img src="{img(grafikler[s][1])}" alt="{BASLIK[s]} güç-zaman grafiği">' if grafikler[s][1] else ''}
  <h3>Yorum</h3><ul>{yorumlar}</ul>
</section>""")
    taban_metin = (f"Boşta (hiçbir şey çalışmazken) ortalama güç: <b>{taban_w:.1f} W</b>. "
                   "“Net enerji” = ölçülen enerji − boşta güç × süre; programın kendisine ait ek enerji.") \
        if taban_w is not None else "Boşta ölçüm yok; net enerji hesaplanmadı."
    kaynak = ", ".join(sorted(df.kaynak_sutun.dropna().unique()))
    sayfa = f"""<!DOCTYPE html><html lang="tr"><head><meta charset="utf-8">
<title>EnergiBridge Deney Raporu</title>
<style>
 body {{ font-family: Segoe UI, system-ui, sans-serif; color:{METIN}; max-width: 1060px; margin: 32px auto; padding: 0 20px; line-height:1.5 }}
 h1 {{ margin-bottom: 4px }} .alt {{ color:{METIN2}; margin-top:0 }}
 section {{ border-top: 1px solid {IZGARA}; margin-top: 28px; padding-top: 8px }}
 .soru {{ color:{METIN2}; font-style: italic }}
 table {{ border-collapse: collapse; width:100%; font-size: 14px; margin: 8px 0 12px }}
 th, td {{ text-align: right; padding: 6px 8px; border-bottom: 1px solid {IZGARA} }}
 th:first-child, td:first-child {{ text-align:left }} th {{ color:{METIN2}; font-weight:600 }}
 img {{ width:100%; margin: 6px 0 }} .kutu {{ background:#f6f7f9; padding:10px 14px; border-radius:8px; font-size:14px }}
 li {{ margin-bottom: 4px }}
</style></head><body>
<h1>EnergiBridge Deney Raporu</h1>
<p class="alt">{html.escape(meta.get('tarih', ''))} · {html.escape(meta.get('platform', ''))} · {html.escape(str(meta.get('islemci', '')))}{f" · {meta['cekirdek']} çekirdek" if meta.get('cekirdek') else ''}</p>
<div class="kutu">
 Her varyant <b>{meta.get('tekrar', '?')}</b> kez ölçüldü, sıra rastgele karıştırıldı, ölçümler arası
 {meta.get('dinlenme_s', '?')} sn dinlenme, başta {meta.get('isinma_s', '?')} sn ısınma, örnekleme aralığı {meta.get('aralik_ms', '?')} ms.
 {"<b>Hızlı (demo) modu</b>: iş yükleri küçültüldü, sonuçlar daha gürültülü olabilir." if meta.get('hizli') else ""}
 Enerji kaynağı sütunu: <code>{html.escape(kaynak)}</code>.<br>{taban_metin}
</div>
{''.join(bolumler)}
<section><h2>Genel çıkarımlar</h2><ul>
 <li>Enerji = Güç × Süre. Bir kodu yeşilleştirmenin iki yolu var: daha kısa sürmesini sağlamak ya da daha düşük güçle çalıştırmak.</li>
 <li>Süre çoğu zaman enerjinin iyi bir göstergesi, ama her zaman değil (Senaryo 3 ve 4).</li>
 <li>Ölçümler gürültülü: tek ölçümle karar verilmez; tekrar, karıştırma ve dinlenme gerekir.</li>
 <li>Sınırlılıklar: EnergiBridge Windows'ta işlemci paketinin (RAPL) enerjisini ölçer; ekran, disk, ağ gibi
     bileşenler dahil değildir. Sonuçlar bu donanıma özeldir; başka bir bilgisayarda oranlar değişebilir.</li>
</ul></section>
</body></html>"""
    yol = cikti / "rapor.html"
    yol.write_text(sayfa, encoding="utf-8")
    return yol


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cikti", default=str(KOK / "sonuclar"))
    ap.add_argument("--acma", action="store_true", help="Raporu tarayıcıda açma")
    a = ap.parse_args()
    cikti = Path(a.cikti)
    dosya = cikti / "olcumler.csv"
    if not dosya.exists():
        sys.exit(f"{dosya} yok. Önce 'python calistir.py' çalıştır.")
    df = pd.read_csv(dosya)
    meta_yol = cikti / "deney_bilgisi.json"
    meta = json.loads(meta_yol.read_text(encoding="utf-8")) if meta_yol.exists() else {}

    taban = df[df.senaryo == "s0_taban"]
    taban_w = float(taban.ort_guc_w.mean()) if len(taban) else None
    df = df[df.senaryo != "s0_taban"].copy()
    if df.empty:
        sys.exit("Analiz edilecek ölçüm yok.")

    oz = ozet_cikar(df, taban_w)
    ts = testler_cikar(df)
    oz.round(4).to_csv(cikti / "ozet.csv", index=False)
    ts.round(6).to_csv(cikti / "testler.csv", index=False)

    gk = cikti / "grafikler"
    gk.mkdir(exist_ok=True)
    grafikler = {}
    for s in [s for s in VARYANT_SIRASI if s in set(df.senaryo)]:
        grafikler[s] = (grafik_enerji(df, s, gk), grafik_guc_zaman(df, s, cikti, gk, taban_w))

    pd.set_option("display.width", 160)
    print(oz[["senaryo", "varyant", "n", "enerji_ort_j", "enerji_std_j", "sure_ort_s", "guc_ort_w",
              "en_iyiye_gore_kat"]].round(2).to_string(index=False))
    if taban_w is not None:
        print(f"\nBoşta güç: {taban_w:.2f} W")
    rapor = rapor_yaz(cikti, meta, df, oz, ts, grafikler, taban_w)
    print(f"\nRapor: {rapor}\nGrafikler: {gk}")
    if not a.acma:
        webbrowser.open(rapor.resolve().as_uri())


if __name__ == "__main__":
    main()
