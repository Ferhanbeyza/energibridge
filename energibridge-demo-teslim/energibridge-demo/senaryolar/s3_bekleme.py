"""
Senaryo 3 - Bekleme biçimi: aynı süre boyunca beklemenin iki yolu.

Soru: İki program AYNI sürede bitiyorsa, aynı enerjiyi mi harcar?
Bu senaryo "güç (W)" ile "enerji (J)" arasındaki farkı göstermek için idealdir.

Varyantlar:
  mesgul -> Meşgul bekleme (busy-wait): döngü içinde sürekli saati kontrol eder,
            bir çekirdeği %100 kullanır.
  uyku   -> time.sleep(): işletim sistemine "beni şu kadar sonra uyandır" der,
            işlemci boşta kalır.

Gerçek hayattaki karşılığı: bir dosyanın/ağ cevabının gelmesini döngüde
yoklamak (polling) ile olay/bekleme mekanizması kullanmak.
Kullanım:  python s3_bekleme.py mesgul [--sure 5] [--hizli]
"""
import argparse
import time

VARYANTLAR = ["mesgul", "uyku"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("varyant", choices=VARYANTLAR)
    p.add_argument("--sure", type=float, default=None, help="Bekleme süresi (sn)")
    p.add_argument("--hizli", action="store_true")
    args = p.parse_args()
    sure = args.sure if args.sure is not None else (3.0 if args.hizli else 5.0)

    t0 = time.perf_counter()
    if args.varyant == "mesgul":
        bitis = t0 + sure
        sayac = 0
        while time.perf_counter() < bitis:
            sayac += 1  # boşuna dönen döngü
    else:
        time.sleep(sure)
    print(f"[s3_bekleme/{args.varyant}] hedef {sure:.1f} sn, "
          f"gerçek süre: {time.perf_counter() - t0:.2f} sn")


if __name__ == "__main__":
    main()
