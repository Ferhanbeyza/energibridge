"""
Senaryo 4 - Paralellik: aynı hesabı tek çekirdekte ya da tüm çekirdeklerde yapmak.

Soru: Daha hızlı olan her zaman daha az enerji mi harcar?
Çok çekirdek kullanınca işlemcinin anlık gücü (W) artar ama süre kısalır.
Toplam enerji (J = W x sn) hangi yöne gider? Cevap donanıma göre değişebilir;
bu yüzden ölçmek gerekir ("race to idle" tartışması).

Varyantlar:
  tek   -> Tüm sayı aralıkları tek bir işlemde sırayla işlenir.
  coklu -> Aynı aralıklar multiprocessing.Pool ile tüm çekirdeklere dağıtılır.

İş: belirli bir sınıra kadar asal sayıları deneme bölmesiyle saymak.
Kullanım:  python s4_paralellik.py coklu [--hizli] [--isci 4]
"""
import argparse
import multiprocessing as mp
import os
import time

VARYANTLAR = ["tek", "coklu"]


def asal_mi(n):
    if n < 2:
        return False
    if n % 2 == 0:
        return n == 2
    i = 3
    while i * i <= n:
        if n % i == 0:
            return False
        i += 2
    return True


def aralik_say(aralik):
    bas, son = aralik
    return sum(1 for n in range(bas, son) if asal_mi(n))


def main():
    p = argparse.ArgumentParser()
    p.add_argument("varyant", choices=VARYANTLAR)
    p.add_argument("--hizli", action="store_true")
    p.add_argument("--isci", type=int, default=os.cpu_count(),
                   help="coklu varyantta işçi (process) sayısı; varsayılan tüm çekirdekler")
    args = p.parse_args()

    sinir = 800_000 if args.hizli else 1_500_000
    parca = 25_000
    araliklar = [(b, min(b + parca, sinir)) for b in range(0, sinir, parca)]

    t0 = time.perf_counter()
    if args.varyant == "tek":
        toplam = sum(aralik_say(a) for a in araliklar)
        isci = 1
    else:
        isci = args.isci
        with mp.Pool(processes=isci) as havuz:
            toplam = sum(havuz.map(aralik_say, araliklar))
    print(f"[s4_paralellik/{args.varyant}] {sinir:,} altında {toplam:,} asal, "
          f"{isci} işçi, süre: {time.perf_counter() - t0:.2f} sn")


if __name__ == "__main__":  # Windows'ta multiprocessing için zorunlu
    main()
