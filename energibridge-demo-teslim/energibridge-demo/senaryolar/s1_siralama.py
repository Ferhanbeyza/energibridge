"""
Senaryo 1 - Algoritma seçimi: aynı listeleri üç farklı algoritmayla sıralamak.

Soru: Algoritmanın karmaşıklığı (O(n^2) ve O(n log n)) enerjiye nasıl yansıyor?

Varyantlar:
  bubble   -> Kabarcık sıralaması, saf Python, O(n^2)
  quick    -> Hızlı sıralama, saf Python, O(n log n)
  yerlesik -> Python'un yerleşik sorted() fonksiyonu (C ile yazılmış Timsort)

Üç varyant da AYNI veriyi (aynı tohum) sıralar, yani yapılan iş aynıdır.
Kullanım:  python s1_siralama.py bubble [--hizli]
"""
import argparse
import random
import time

VARYANTLAR = ["bubble", "quick", "yerlesik"]


def bubble_sort(a):
    a = list(a)
    n = len(a)
    for i in range(n):
        degisti = False
        for j in range(n - 1 - i):
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
                degisti = True
        if not degisti:
            break
    return a


def quick_sort(a):
    if len(a) <= 1:
        return list(a)
    pivot = a[len(a) // 2]
    kucuk = [x for x in a if x < pivot]
    esit = [x for x in a if x == pivot]
    buyuk = [x for x in a if x > pivot]
    return quick_sort(kucuk) + esit + quick_sort(buyuk)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("varyant", choices=VARYANTLAR)
    p.add_argument("--hizli", action="store_true", help="Sınıf demosu için küçük iş yükü")
    args = p.parse_args()

    n, tekrar = (2000, 4) if args.hizli else (3000, 8)
    rnd = random.Random(42)
    listeler = [[rnd.randint(0, 1_000_000) for _ in range(n)] for _ in range(tekrar)]

    fonk = {"bubble": bubble_sort, "quick": quick_sort, "yerlesik": sorted}[args.varyant]
    t0 = time.perf_counter()
    for lst in listeler:
        sonuc = fonk(lst)
        assert sonuc == sorted(lst)  # doğruluk kontrolü (her varyantta aynı ek maliyet)
    print(f"[s1_siralama/{args.varyant}] {tekrar} liste x {n} eleman, "
          f"süre: {time.perf_counter() - t0:.2f} sn")


if __name__ == "__main__":
    main()
