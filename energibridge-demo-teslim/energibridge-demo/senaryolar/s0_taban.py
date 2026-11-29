"""
Senaryo 0 - Taban çizgisi (boşta ölçüm).

Hiçbir iş yapmadan bekler. Bilgisayarın "hiçbir şey yapmazken" ne kadar güç
çektiğini (boşta güç, W) öğrenmek için kullanılır. Analizde diğer ölçümlerden
"boşta güç x süre" çıkarılarak programın kendine ait NET enerjisi de hesaplanır.
Kullanım:  python s0_taban.py bos [--sure 10]
"""
import argparse
import time

VARYANTLAR = ["bos"]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("varyant", choices=VARYANTLAR, nargs="?", default="bos")
    p.add_argument("--sure", type=float, default=10.0)
    p.add_argument("--hizli", action="store_true")
    args = p.parse_args()
    sure = 5.0 if args.hizli and args.sure == 10.0 else args.sure
    time.sleep(sure)
    print(f"[s0_taban/bos] {sure:.1f} sn boşta beklendi")


if __name__ == "__main__":
    main()
