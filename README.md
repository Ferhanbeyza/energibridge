# EnergiBridge ile Yazılımın Enerji Tüketimini Ölçmek

**Yeşil Yazılım dersi · Araç tanıtımı, canlı demo ve sonuçların yorumlanması**

Hazırlayan: Beyza Ferhan Bağdatlıoğlu · 23253059

Bu proje [EnergiBridge](https://github.com/tdurieux/EnergiBridge) aracını tanıtıyor ve
**aynı işi yapan farklı kodların ne kadar enerji harcadığını** dört senaryoda ölçüp
karşılaştırıyor. Ölçümler otomatik ve tekrarlı yapılıyor. Sonuçlar tablolar, grafikler ve
istatistiksel testlerle tek bir HTML raporda toplanıyor.

> **Demo ortamı:** Windows 11, Intel işlemcili dizüstü bilgisayar, Python 3

---

## İçindekiler
1. [Hızlı başlangıç: sınıf demosu](#1-hızlı-başlangıç-sınıf-demosu)
2. [EnergiBridge nedir?](#2-energibridge-nedir)
3. [Klasör yapısı](#3-klasör-yapısı)
4. [Kurulum (Windows)](#4-kurulum-windows)
5. [Çalıştırma](#5-çalıştırma)
6. [Senaryolar](#6-senaryolar)
7. [Deney yöntemi](#7-deney-yöntemi)
8. [Sonuçlarım ve yorumu](#8-sonuçlarım-ve-yorumu)
9. [Çıktı dosyaları ve metrikler](#9-çıktı-dosyaları-ve-metrikler)
10. [Sorun giderme](#10-sorun-giderme)
11. [Sınırlılıklar ve güvenlik notu](#11-sınırlılıklar-ve-güvenlik-notu)
12. [Kaynaklar](#12-kaynaklar)

---

## 1. Hızlı başlangıç: sınıf demosu

Kurulum (bölüm 4) tamamlandıktan sonra, **yönetici olarak açılmış PowerShell'de**:

```powershell
cd C:\energibridge-demo
sc.exe start rapl
.\energibridge\energibridge.exe --summary -o a.csv -- python senaryolar\s3_bekleme.py mesgul
.\energibridge\energibridge.exe --summary -o b.csv -- python senaryolar\s3_bekleme.py uyku
powershell -ExecutionPolicy Bypass -File sinif_demosu.ps1
```

| Komut | Ne yapar? |
|---|---|
| `sc.exe start rapl` | Ölçüm sürücüsünü başlatır. Bilgisayar her yeniden başladığında gerekir. "Zaten çalışıyor" (1056) uyarısı normaldir. |
| 1. `energibridge` komutu | 5 saniye **meşgul bekleyen** programı ölçer; sonunda toplam joule'ü yazar |
| 2. `energibridge` komutu | 5 saniye **uyuyarak bekleyen** programı ölçer. Süre aynı, enerji çok daha düşük |
| `sinif_demosu.ps1` | Kurulumu kontrol eder, dört senaryonun hepsini 3'er kez ölçer (yaklaşık 3 dk) ve raporu tarayıcıda açar |

---

## 2. EnergiBridge nedir?

EnergiBridge, herhangi bir programın çalışırken harcadığı enerjiyi ölçen, **platformlar
arası** bir komut satırı aracıdır. Rust diliyle yazılmış, açık kaynak (MIT lisansı) bir araçtır.
TU Delft ve KTH'den araştırmacılar (J. Sallou, L. Cruz, T. Durieux) tarafından geliştirilmiştir.

### Nasıl ölçüyor?

Modern işlemcilerin içinde, evdeki elektrik sayacına benzeyen bir **enerji sayacı** vardır.
Intel buna **RAPL** (Running Average Power Limit) der; AMD'de de benzeri bulunur. Sayacın
değeri işlemcinin içindeki **MSR** (Model-Specific Register) adlı özel yazmaçlarda tutulur.
Sıradan programlar bu yazmaçlara erişemez; erişim için işletim sisteminin izni gerekir. Bu
izni her işletim sistemi farklı biçimde verir:

| İşletim sistemi | Sayaçlara nasıl erişiliyor? |
|---|---|
| Linux | `/dev/cpu/*/msr` dosyaları; okuma izni ve programa özel yetki gerekir |
| **Windows** | Bir **sürücü** gerekir (`LibreHardwareMonitor.sys`). Sürücü, donanıma doğrudan erişebilen ve işletim sisteminin çekirdeğinde çalışan özel bir programdır. `rapl` adlı bir servis olarak kurulur ve yönetici yetkisi ister. |
| macOS | Güç bilgisini Mac'teki **SMC** (System Management Controller) adlı yardımcı çip tutar; ek kurulum gerekmez |

EnergiBridge bu farkları gizler ve her sistemde aynı komutu sunar. Adındaki "bridge"
(köprü) buradan gelir.

### Kullanımı

```
energibridge [SEÇENEKLER] -- <ölçülecek komut>
```

EnergiBridge şu dört adımı izler:
1. Verilen komutu başlatır.
2. Program çalıştığı sürece belirli aralıklarla (varsayılan 200 ms) sayaçları okur.
3. Her okumayı CSV dosyasına bir satır olarak yazar.
4. İstenirse sonunda toplam enerjiyi gösterir.

| Seçenek | Anlamı |
|---|---|
| `-o, --output <DOSYA>` | Ölçümleri CSV dosyasına yaz |
| `-i, --interval <MS>` | Ölçüm aralığı (ms), varsayılan 200 |
| `-m, --max-execution <SN>` | Programı en fazla bu kadar saniye çalıştır |
| `-g, --gpu` | NVIDIA GPU verilerini de topla |
| `--summary` | Sonunda toplam enerjiyi yazdır |

### CSV çıktısı

| Sütun | Anlamı |
|---|---|
| `Delta`, `Time` | Önceki ölçümden beri geçen ms ve zaman damgası |
| `CPU_USAGE_n`, `CPU_FREQUENCY_n` | Her çekirdeğin kullanım yüzdesi ve frekansı |
| `PACKAGE_ENERGY (J)` | Intel: işlemci paketinin toplam enerjisi (**bu projede kullanılan**) |
| `PP0` / `PP1` / `DRAM_ENERGY (J)` | Intel: çekirdekler, dahili GPU, bellek |
| `CPU_ENERGY (J)` | AMD: işlemcinin toplam enerjisi |

> ⚠️ Enerji sütunları **kümülatif sayaçtır**, tıpkı arabanın kilometre sayacı gibi. Bir
> ölçümün enerjisi `son satır − ilk satır` farkıdır. Sayaç 32 bittir ve uzun ölçümlerde
> başa sarabilir. `araclar/enerji.py` bu taşmayı algılayıp düzeltir.

**Güç ve enerji farkı:** **Güç (watt)** anlık tüketim hızıdır. **Enerji (joule)** toplam
tüketimdir ve **Enerji = Güç × Süre** ile hesaplanır. Faturayı ve pil ömrünü belirleyen
enerjidir.

---

## 3. Klasör yapısı

```
energibridge-demo/
├── README.md               ← bu dosya
├── requirements.txt        ← Python kütüphaneleri
├── calistir.py             ← tüm ölçümleri otomatik yapar (EnergiBridge'i çağırır)
├── analiz.py               ← özet tablo, istatistik, grafik ve HTML rapor üretir
├── sinif_demosu.ps1        ← sınıfta tek komutla demo: kontrol + ölçüm + rapor
├── senaryolar/
│   ├── s0_taban.py         ← boşta ölçüm (taban çizgisi)
│   ├── s1_siralama.py      ← bubble sort / quicksort / sorted()
│   ├── s2_veri_yapisi.py   ← list ve set ile arama
│   ├── s3_bekleme.py       ← meşgul bekleme ve time.sleep
│   └── s4_paralellik.py    ← tek çekirdek ve çok çekirdek
├── araclar/
│   └── enerji.py           ← EnergiBridge CSV'sinden enerji hesabı
├── kurulum/
│   ├── surucu_kur.ps1      ← Windows sürücüsünü kurar ve başlatır
│   └── surucu_kaldir.ps1   ← iş bitince sürücüyü kaldırır
├── sonuclar/               ← benim ölçüm sonuçlarım (bölüm 8)
│   ├── olcumler.csv, ozet.csv, testler.csv
│   ├── grafikler/*.png
│   └── rapor.html
└── energibridge/           ← (teslimde yok) indirilen energibridge.exe + .sys buraya
```

---

## 4. Kurulum (Windows)

### 4.1 Proje klasörü
Projeyi **OneDrive dışında**, kısa ve boşluksuz bir yola koy: `C:\energibridge-demo`.
OneDrive klasörlerinde dosyalar buluta taşınabilir ve Windows sürücüyü oradan yükleyemeyebilir.

### 4.2 Python
[python.org](https://www.python.org/downloads/) adresinden Python 3.10 veya üstünü kur. Kurulumda
**"Add python.exe to PATH"** kutusunu işaretle.

### 4.3 PowerShell'i yönetici olarak aç
Başlat → "PowerShell" yaz → sağ tıkla → **Yönetici olarak çalıştır**. Pencere başlığında
"Yönetici" ya da "Administrator" yazmalı. Sonraki bütün komutlar bu pencerede çalıştırılır.

```powershell
cd C:\energibridge-demo
pip install -r requirements.txt
```

### 4.4 EnergiBridge'i indir

> ⚠️ **Tarayıcı ya da Windows Defender indirmeyi "virüs algılandı" diyerek engelleyebilir.**
> Sebebi zip'in içindeki sürücü dosyası (bkz. [bölüm 11](#11-sınırlılıklar-ve-güvenlik-notu)).
> Bu yüzden önce sadece o klasör için bir Defender dışlaması eklenir.

```powershell
New-Item -ItemType Directory -Path C:\energibridge-demo\energibridge -Force
Add-MpPreference -ExclusionPath "C:\energibridge-demo\energibridge"
```

1. <https://github.com/tdurieux/EnergiBridge/releases> sayfasından Windows zip'ini
   (`energibridge-v…-x86_64-pc-windows-msvc.zip`) indir.
2. Zip'i doğrudan `C:\energibridge-demo\energibridge` klasörüne kaydet.
3. Klasörde iç içe yeni klasör oluşmaması için zip'i komutla çıkar:

```powershell
Get-ChildItem .\energibridge\*windows*.zip | Expand-Archive -DestinationPath .\energibridge -Force
dir .\energibridge      # energibridge.exe ve LibreHardwareMonitor.sys görünmeli
```

### 4.5 Sürücüyü kur ve kontrol et
```powershell
powershell -ExecutionPolicy Bypass -File kurulum\surucu_kur.ps1
python calistir.py --kontrol
```
Kurulum betiği arka planda şu iki komutu çalıştırır:
```bat
sc create rapl type= kernel binPath= "C:\energibridge-demo\energibridge\LibreHardwareMonitor.sys"
sc start rapl
```
`--kontrol` çıktısında `TAMAM! ... Enerji/güç sütunları: ['PACKAGE_ENERGY (J)', ...]` görünüyorsa
kurulum hazırdır.

> Bilgisayar yeniden başladığında sürücü kendiliğinden açılmaz. Her oturumda önce
> `sc.exe start rapl` çalıştırılmalıdır.

---

## 5. Çalıştırma

> Ölçümler sırasında bilgisayarı kullanma, diğer programları kapat ve dizüstü bilgisayarı **şarja tak**.

| Amaç | Komut | Süre |
|---|---|---|
| Kurulumu test et | `python calistir.py --kontrol` | 5 sn |
| **Tam deney** (10 tekrar) | `python calistir.py` sonra `python analiz.py` | ~15–20 dk |
| **Hızlı deney** (3 tekrar, küçük iş yükü) | `python calistir.py --hizli` sonra `python analiz.py` | ~3 dk |
| **Sınıf demosu** | `powershell -ExecutionPolicy Bypass -File sinif_demosu.ps1` | ~3 dk |
| Tek senaryo | `python calistir.py --hizli --senaryo s3_bekleme` | ~1 dk |
| Tek bir programı elle ölç | `.\energibridge\energibridge.exe --summary -o x.csv -- python senaryolar\s1_siralama.py bubble` | birkaç sn |

`calistir.py` seçenekleri:

| Seçenek | Açıklama | Varsayılan |
|---|---|---|
| `--senaryo s1_siralama s3_bekleme` | Sadece seçilen senaryolar | hepsi |
| `--tekrar N` | Her varyantın tekrar sayısı | 10 (hızlıda 3) |
| `--dinlenme SN` | Ölçümler arası bekleme | 5 (hızlıda 2) |
| `--isinma SN` | Başlangıç ısınması | 30 (hızlıda 5) |
| `--aralik MS` | EnergiBridge ölçüm aralığı | 100 |
| `--hizli` | Küçük iş yükü, az tekrar | kapalı |
| `--cikti KLASOR` | Sonuç klasörü | `sonuclar` |

---

## 6. Senaryolar

Her senaryoda bilgisayar **aynı işi** yapıyor; değişen tek şey o işi yapma yolu. Adil bir
karşılaştırma için bu şart.

### Senaryo 0: Taban çizgisi (`s0_taban.py`)
Bilgisayar hiçbir şey yapmazken ne kadar güç çekiyor? Bu değer diğer ölçümlerden
çıkarılarak programın kendisine ait **net enerji** bulunur.

### Senaryo 1: Algoritma seçimi (`s1_siralama.py`)
Aynı rastgele listeler üç yöntemle sıralanır:
- **`bubble`**: Kabarcık sıralaması. Yan yana elemanları tek tek karşılaştırır. Karmaşıklığı O(n²): veri iki katına çıkınca iş dört katına çıkar.
- **`quick`**: Quicksort, O(n log n), saf Python ile yazılmış.
- **`yerlesik`**: Python'un hazır `sorted()` fonksiyonu; C ile yazılmış, çok optimize edilmiş Timsort.

**Hipotez:** Bubble sort çok daha fazla enerji harcar; fark süreden gelir.

### Senaryo 2: Veri yapısı seçimi (`s2_veri_yapisi.py`)
Binlerce sayı arasında aynı aramalar yapılır:
- **`liste`**: `x in liste`. Baştan sona tek tek bakar, O(n).
- **`kume`**: `x in kume`. Hash tablosu ile doğrudan yerine gider, ortalama O(1).

Kütüphanedeki bütün rafları tek tek gezmekle kataloğa bakıp doğrudan rafa gitmek arasındaki fark gibi.
**Hipotez:** Tek kelimelik bir değişiklik (`list` yerine `set`) büyük enerji tasarrufu sağlar.

### Senaryo 3: Bekleme biçimi (`s3_bekleme.py`)
İki program da aynı süre (varsayılan 5 sn) bekler:
- **`mesgul`**: Meşgul bekleme (busy-wait). Döngü içinde sürekli "süre doldu mu?" diye bakar ve bir çekirdeği boşuna %100 kullanır.
- **`uyku`**: `time.sleep()`. İşletim sistemine "beni sonra uyandır" der; bu sırada işlemci dinlenir.

**Hipotez:** Süreler aynı, güç farklı olur. Dolayısıyla enerji de farklı çıkar. Yani **süre
ölçmek enerji ölçmenin yerini tutmaz.**

### Senaryo 4: Paralellik (`s4_paralellik.py`)
Belirli bir sınıra kadar asal sayılar sayılır:
- **`tek`**: Tek çekirdekte, sırayla.
- **`coklu`**: `multiprocessing` ile işlemcinin bütün çekirdeklerinde.

Dört aşçı tek aşçıdan hızlı bitirir ama aynı anda daha çok ocak yanar.
**Hipotez:** Çok çekirdek daha hızlıdır ama gücü de yüksektir; toplam enerjinin ne
olacağını donanım belirler. Tahmin etmek yerine ölçmek gerekir.

---

## 7. Deney yöntemi

Enerji ölçümleri **gürültülüdür**: arka plan işlemleri, işlemci sıcaklığı ve turbo frekansı
sonuçları etkiler. Bu yüzden `calistir.py` şu önlemleri alır:

| Önlem | Neden? |
|---|---|
| **Isınma** (30 sn) | Soğuk işlemcinin ilk ölçümü diğerlerinden farklı çıkar |
| **Tekrar** (10 kez) | Ortalama, standart sapma ve medyan raporlanır |
| **Karıştırma** | Ölçüm sırası rastgeledir. Zamanla değişen etkiler (ısınma vb.) tek bir varyanta binmez |
| **Dinlenme** (5 sn) | Önceki ölçümün ısısı sonrakini etkilemez |
| **Taban çizgisi** | Net enerji = ölçülen enerji − boştaki güç × süre |
| **İstatistik** | Welch t-testi, Mann-Whitney U testi ve Cohen's d ile farkın tesadüf olup olmadığı test edilir |
| **Ortam** | Diğer programlar kapalı, dizüstü şarjda |

**Neden 100 ms ölçüm aralığı?** EnergiBridge programı sürekli izlemez, belirli aralıklarla
fotoğraf çeker gibi bakar. Bazı varyantlar (`sorted()`, `set`) yalnızca 0,2 saniye sürüyor.
Varsayılan 200 ms ile bunlardan sadece 1–2 okuma alınabiliyordu; 100 ms ile daha fazla okuma
alınıyor. Daha da kısaltılmadı, çünkü çok sık ölçüm yapınca aracın kendi tüketimi sonuca karışır.

Yöntem, aracın geliştiricilerinden Luís Cruz'un enerji deneyleri için önerdiği pratiklere
dayanır (bkz. [Kaynaklar](#12-kaynaklar)).

---

## 8. Sonuçlarım ve yorumu

**Ortam:** Windows 11, Intel işlemcili dizüstü, şarjda · **Tarih:** 29.11.2026
**Mod:** Hızlı (`--hizli`): her varyant **3 tekrar**, küçültülmüş iş yükü, 100 ms aralık
**Boştaki güç:** 6,5 W

| Senaryo | Varyant | Enerji (J) ort ± std | Süre (sn) | Ort. güç (W) | En iyiye göre |
|---|---|---|---|---|---|
| 1 · Algoritma | bubble sort | 9,74 ± 0,56 | 0,97 | 10,1 | **6,61×** |
| | quicksort | 1,89 ± 0,17 | 0,20 | 9,4 | 1,28× |
| | sorted() | 1,47 ± 0,37 | 0,17 | 9,1 | 1,00× |
| 2 · Veri yapısı | list | 14,10 ± 0,94 | 1,41 | 10,1 | **7,09×** |
| | set | 1,99 ± 0,30 | 0,20 | 9,9 | 1,00× |
| 3 · Bekleme | meşgul bekleme | 35,80 ± 7,02 | 3,11 | 11,5 | **1,69×** |
| | time.sleep | 21,13 ± 1,25 | 3,15 | 6,7 | 1,00× |
| 4 · Paralellik | tek çekirdek | 24,41 ± 2,06 | 2,28 | 10,7 | 1,16× |
| | çok çekirdek* | 21,08 ± 5,01 | 1,01 | 21,0 | 1,00× |

\*Çok çekirdekte bir ölçüm eksik kaldı, ortalama 2 ölçümden. Tüm ham sayılar `sonuclar/olcumler.csv`,
özet `sonuclar/ozet.csv`, testler `sonuclar/testler.csv` dosyasında; grafikler `sonuclar/grafikler/` klasöründe.

### Yorum: enerji farkı süreden mi geliyor, güçten mi?

- **Senaryo 1 ve 2, fark süreden geliyor.** Bütün varyantlarda güç benzer (≈9–10 W).
  Bubble sort **6,6 kat**, `list` ile arama **7,1 kat** fazla enerji harcadı, çünkü o kadar
  uzun sürdüler. Verimli algoritma ve doğru veri yapısı işi kısaltıyor, enerji de aynı
  oranda düşüyor. Çok kısa varyantlarda (≈0,2 sn) ölçülen enerjinin büyük kısmı Python'un
  açılış maliyeti.
- **Senaryo 3, fark güçten geliyor.** İki program da 3,1 saniye sürdü. Ama meşgul bekleme
  11,5 W çekerken uyuyan program 6,7 W çekti; bu, bilgisayarın boştaki gücüne (6,5 W) çok
  yakın. Meşgul bekleme **1,7 kat** fazla enerji harcadı. **Süre ölçmek enerji ölçmenin
  yerini tutmaz.**
- **Senaryo 4, iki etki çarpışıyor.** Çok çekirdek **2,3 kat hızlı** bitti ama gücü yaklaşık
  **2 katına** çıktı (21 W). Toplamda **%14 daha az** enerji harcadı. Ancak boştaki tüketim
  çıkarılınca (net enerji: 14,5 J ve 9,7 J) çok çekirdek daha fazla harcıyor. Kazanç, programın
  daha verimli olmasından değil, iş çabuk bittiği için bilgisayarın daha kısa süre açık
  kalmasından geliyor ("race to idle").

### Ne kadar güvenilir?

| Karşılaştırma | Welch p | Cohen's d | Sonuç |
|---|---|---|---|
| bubble ve sorted() | 0,0001 | 17,3 | Anlamlı, çok büyük etki |
| list ve set | 0,0009 | 17,4 | Anlamlı, çok büyük etki |
| meşgul bekleme ve sleep | 0,065 | 2,9 | Etki büyük ama 3 tekrarla henüz anlamlı değil |
| tek ve çok çekirdek | 0,51 | 1,0 | Anlamlı değil, ölçümler dağınık |

Senaryo 3 ve 4'teki farkları netleştirmek için tekrar sayısını artırmak gerekir:
`python calistir.py` ile 10 tekrarlık tam deney.

---

## 9. Çıktı dosyaları ve metrikler

| Dosya | İçerik |
|---|---|
| `sonuclar/ham/*.csv` | EnergiBridge'in her ölçüm için ürettiği ham CSV (teslime dahil değil, deneyde oluşur) |
| `sonuclar/olcumler.csv` | Her ölçümün enerjisi, süresi, ortalama gücü |
| `sonuclar/ozet.csv` | Varyant başına ortalama, std, medyan, net enerji, değişkenlik |
| `sonuclar/testler.csv` | Varyant çiftleri için p-değerleri ve Cohen's d |
| `sonuclar/grafikler/enerji_*.png` | Enerji çubuk grafiği ve enerji-süre grafiği |
| `sonuclar/grafikler/guc_zaman_*.png` | Zamana göre anlık güç; **eğrinin altındaki alan = enerji** (ham CSV'ler varken üretilir) |
| `sonuclar/rapor.html` | Tümünü ve otomatik yorumları içeren tek sayfalık rapor |

| Metrik | Nasıl okunur? |
|---|---|
| Enerji (J) | Asıl karşılaştırma ölçütü; düşük olan daha yeşil |
| Ortalama güç (W) | Enerji farkının süreden mi güçten mi geldiğini gösterir |
| Değişkenlik (CV %) | std / ortalama. %5 altı iyi, %10 üstü gürültülü |
| p-değeri | 0,05'ten küçükse fark büyük olasılıkla tesadüf değil |
| Cohen's d | 0,2 küçük, 0,5 orta, 0,8 ve üstü büyük etki |

---

## 10. Sorun giderme

| Belirti | Çözüm |
|---|---|
| Tarayıcı "Virüs algılandı" diyerek indirmeyi engelliyor | Bölüm 4.4'teki Defender dışlamasını ekle, zip'i o klasöre indir |
| `Add-MpPreference: You don't have enough permissions` | PowerShell yönetici olarak açılmamış (satır başı `PS C:\Windows\system32>` olmalı) |
| `energibridge bulunamadı` | `energibridge\energibridge.exe` yolunu kontrol et; zip iç içe klasöre açılmış olabilir |
| `... running scripts is disabled` | `.ps1` dosyalarını `powershell -ExecutionPolicy Bypass -File ...` ile çalıştır |
| `enerji sütunu bulunamadı` / EnergiBridge çöküyor | Terminal yönetici mi? `sc query rapl` çıktısında `RUNNING` var mı? Yoksa `sc.exe start rapl` |
| `sc.exe start rapl` → 1056 | Sürücü zaten çalışıyor, sorun yok |
| `python` / `pip` tanınmıyor | Python'u "Add to PATH" ile yeniden kur ya da `py` / `py -m pip` kullan |
| Sonuçlar çok dağınık | Diğer programları kapat, şarja tak, `--tekrar 20 --dinlenme 10` dene |

---

## 11. Sınırlılıklar ve güvenlik notu

**Ölçümün sınırları**
- Yalnızca işlemci paketinin enerjisi ölçülüyor (Intel'de bellek de). Ekran, disk, ağ ve fan dahil değil.
- Sayaç **tüm sistemi** ölçüyor, sadece bizim programı değil. Bu yüzden tekrar ve boşta ölçüm yapıldı.
- 100 ms'den çok kısa işlemler hassas ölçülemiyor.
- Sonuçlar bu donanıma özel; başka işlemcide oranlar, özellikle Senaryo 4'te, değişebilir.
- Saf Python kullanıldı; derlenen dillerde mutlak değerler çok daha düşük olur.

**⚠️ Güvenlik notu: Windows sürücüsü.** EnergiBridge'in Windows'ta kullandığı sürücü
**WinRing0** tabanlıdır. Bu sürücünün bilinen bir güvenlik açığı vardır (CVE-2020-14979):
bilgisayardaki başka programlar da bu sürücü üzerinden donanıma ve belleğe erişebilir.
Microsoft Defender bu yüzden sürücüyü **"VulnerableDriver:WinNT/Winring0"** olarak işaretler.
Kurulum sırasında tarayıcım da zip'i "virüs algılandı" diyerek engelledi. Dosya kötü amaçlı
değil, ama risk gerçek. Bu yüzden:

- Sürücü sadece ölçüm süresince kurulu tutuldu.
- İş bitince kaldırılmalı:
  ```powershell
  powershell -ExecutionPolicy Bypass -File kurulum\surucu_kaldir.ps1
  Remove-MpPreference -ExclusionPath "C:\energibridge-demo\energibridge"
  ```
- macOS'ta bu sorun yok; orada sürücü gerekmiyor.

---

## 12. Kaynaklar

- EnergiBridge deposu: <https://github.com/tdurieux/EnergiBridge>
- J. Sallou, L. Cruz, T. Durieux. *EnergiBridge: Empowering Software Sustainability through
  Cross-Platform Energy Measurement.* arXiv:2312.13897, 2023. <https://arxiv.org/abs/2312.13897>
- L. Cruz. *Green Software Engineering Done Right: a Scientific Guide to Set Up Energy
  Efficiency Experiments*, 2021. <https://luiscruz.github.io/2021/10/10/scientific-guide.html>
- Microsoft: *Microsoft Defender Antivirus alert – VulnerableDriver:WinNT/Winring0*
- Intel 64 and IA-32 Architectures Software Developer's Manual, Vol. 3B (RAPL)

---

### GitHub'a yükleme
```powershell
cd C:\energibridge-demo
git init
git add .
git commit -m "EnergiBridge yeşil yazılım demosu"
git branch -M main
git remote add origin https://github.com/<kullanici-adin>/energibridge-demo.git
git push -u origin main
```
`energibridge/` klasörü (indirilen exe ve sürücü) `.gitignore` ile depo dışında tutulur;
isteyen kendisi indirmelidir.
