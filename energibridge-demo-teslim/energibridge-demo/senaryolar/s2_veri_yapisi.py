"""
Senaryo 2 - Veri yapısı seçimi: bir elemanı listede mi, kümede (set) mi arıyoruz?

Soru: Kodda tek bir kelimelik değişiklik (list -> set) enerjiyi ne kadar etkiler?

Varyantlar:
  liste -> `x in liste`  : her aramada baştan sona tarar, O(n)
  kume  -> `x in kume`   : hash tablosu, ortalama O(1)

İki varyant da aynı elemanları, aynı sırayla arar. Kümeyi oluşturma maliyeti de
ölçüme dahildir (adil karşılaştırma için).
Kullanım:  python s2_veri_yapisi.py liste [--hizli]
"""
import argparse
import random
import time

VARYANTLAR = ["liste", "kume"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("varyant", choices=VARYANTLAR)
    p.add_argument("--hizli", action="store_true")
    args = p.parse_args()

    boyut, arama = (30_000, 4_000) if args.hizli else (30_000, 10_000)
    rnd = random.Random(7)
    veriler = rnd.sample(range(boyut * 4), boyut)
    aranacaklar = [rnd.randrange(boyut * 4) for _ in range(arama)]

    t0 = time.perf_counter()
    koleksiyon = veriler if args.varyant == "liste" else set(veriler)
    bulunan = sum(1 for x in aranacaklar if x in koleksiyon)
    print(f"[s2_veri_yapisi/{args.varyant}] {arama} arama / {boyut} eleman, "
          f"bulunan: {bulunan}, süre: {time.perf_counter() - t0:.2f} sn")


if __name__ == "__main__":
    main()
