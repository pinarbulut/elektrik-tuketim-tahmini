"""Her bölgeyi tek şehirle değil, 3 şehrin ortalamasıyla temsil eder.

Çalıştırmak için: python src/bolgeler.py
"""
import os
import time

import pandas as pd
import requests

from hava_durumu import ANA_KLASOR, sehir_sicakligi, sicaklik_oku
from sicaklik_karsilastir import karsilastir
from temizle import BOLGE_NUFUSU
from veri_yukle import tuketim_oku

BOLGE_DOSYASI = os.path.join(ANA_KLASOR, "veri", "sicaklik_bolgeler.csv")

# Her bölgenin ilk şehri zaten sicaklik.csv içinde var, onu tekrar indirmiyoruz
BOLGELER = {
    "Marmara": ["İstanbul", "Bursa", "Kocaeli"],
    "İç Anadolu": ["Ankara", "Konya", "Kayseri"],
    "Ege": ["İzmir", "Manisa", "Denizli"],
    "Akdeniz": ["Antalya", "Adana", "Mersin"],
    "Karadeniz": ["Samsun", "Trabzon", "Zonguldak"],
    "Güneydoğu Anadolu": ["Diyarbakır", "Gaziantep", "Şanlıurfa"],
    "Doğu Anadolu": ["Erzurum", "Van", "Malatya"],
}

# Yeni eklenen şehirler: (enlem, boylam)
YENI_SEHIRLER = {
    "Bursa": (40.19, 29.06),
    "Kocaeli": (40.77, 29.94),
    "Konya": (37.87, 32.48),
    "Kayseri": (38.73, 35.48),
    "Manisa": (38.61, 27.43),
    "Denizli": (37.77, 29.09),
    "Adana": (37.00, 35.32),
    "Mersin": (36.80, 34.63),
    "Trabzon": (41.00, 39.72),
    "Zonguldak": (41.45, 31.79),
    "Gaziantep": (37.07, 37.38),
    "Şanlıurfa": (37.16, 38.79),
    "Van": (38.49, 43.38),
    "Malatya": (38.35, 38.31),
}


def sehir_indir(sehir):
    """Bir şehri indirir. Site 'çok hızlı istek attın' derse bekleyip tekrar dener."""
    enlem, boylam = YENI_SEHIRLER[sehir]
    for deneme in range(3):
        try:
            return sehir_sicakligi(enlem, boylam)["temperature_2m"]
        except requests.HTTPError as hata:
            if hata.response.status_code != 429 or deneme == 2:
                raise
            print("  Site biraz beklememizi istiyor, 1 dakika sonra tekrar deneyeceğim.")
            time.sleep(60)


def tum_sehirler():
    """21 şehrin sıcaklığını döndürür. Eksik şehir varsa indirir, her şehirden sonra kaydeder."""
    if os.path.exists(BOLGE_DOSYASI):
        df = pd.read_csv(BOLGE_DOSYASI, encoding="utf-8-sig", parse_dates=["zaman"])
    else:
        df = sicaklik_oku()

    for sehir in YENI_SEHIRLER:
        if sehir in df.columns:
            continue
        print(sehir, "indiriliyor...")
        df[sehir] = sehir_indir(sehir)
        df.to_csv(BOLGE_DOSYASI, index=False, encoding="utf-8-sig")
        time.sleep(10)  # siteyi art arda yormamak için
    return df


def bolge_ortalamalari(sehirler):
    """Her bölgenin 3 şehrinin ortalamasını alır, 7 sütunlu tablo döndürür."""
    bolgeler = pd.DataFrame({"zaman": sehirler["zaman"]})
    for bolge, liste in BOLGELER.items():
        bolgeler[bolge] = sehirler[liste].mean(axis=1)
    return bolgeler


def yontemleri_karsilastir(tuketim, sehirler):
    """Tek şehirli ve 3 şehirli yöntemlerin R2 değerlerini yan yana verir."""
    bolgeler = bolge_ortalamalari(sehirler)
    # karsilastir fonksiyonu şehir adı beklediği için bölgeye ilk şehrinin adını veriyoruz
    adlar = {bolge: liste[0] for bolge, liste in BOLGELER.items()}
    uc_sehir = karsilastir(tuketim, bolgeler.rename(columns=adlar))
    tek_sehir = karsilastir(tuketim, sehirler[["zaman"] + list(BOLGE_NUFUSU)])

    return pd.DataFrame({
        "Bölge başına 1 şehir": tek_sehir,
        "Bölge başına 3 şehir": uc_sehir,
    }).drop("Sadece İstanbul").rename({"7 şehrin düz ortalaması": "Bölgelerin düz ortalaması"})


if __name__ == "__main__":
    sehirler = tum_sehirler()
    bolgeler = bolge_ortalamalari(sehirler)

    print("Şehir sayısı:", len(sehirler.columns) - 1, "| Boş değer:", sehirler.isna().sum().sum())
    print()
    print("Bölgelerin ortalama sıcaklığı (°C)")
    for bolge, liste in BOLGELER.items():
        tek = sehirler[liste[0]].mean()
        print(f"  {bolge:<18} sadece {liste[0]}: {tek:5.1f}   3 şehir: {bolgeler[bolge].mean():5.1f}")
    print()
    print("Hangi yöntem tüketimi daha iyi açıklıyor? (R2, 1'e yakın olan iyi)")
    print(yontemleri_karsilastir(tuketim_oku(), sehirler).round(3).to_string())
