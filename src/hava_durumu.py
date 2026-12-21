import os
import time
import pandas as pd
import requests

ANA_KLASOR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SICAKLIK_DOSYASI = os.path.join(ANA_KLASOR, "veri", "sicaklik.csv")

ADRES = "https://archive-api.open-meteo.com/v1/archive"
BASLANGIC = "2023-11-01"
BITIS = "2026-10-31"

# Her bölgeden bir temsilci şehir: (enlem, boylam)
SEHIRLER = {
    "İstanbul": (41.01, 28.98),
    "Ankara": (39.93, 32.86),
    "İzmir": (38.42, 27.14),
    "Antalya": (36.90, 30.70),
    "Samsun": (41.29, 36.33),
    "Diyarbakır": (37.91, 40.24),
    "Erzurum": (39.90, 41.27),
}


def sehir_sicakligi(enlem, boylam):
    """Bir şehrin saatlik sıcaklığını Open-Meteo'dan çeker."""
    ayarlar = {
        "latitude": enlem,
        "longitude": boylam,
        "start_date": BASLANGIC,
        "end_date": BITIS,
        "hourly": "temperature_2m",
        "timezone": "Europe/Istanbul",  # yazılmazsa veri 3 saat kayar
    }
    cevap = requests.get(ADRES, params=ayarlar, timeout=60)
    cevap.raise_for_status()
    return cevap.json()["hourly"]


def sicaklik_indir():
    """7 şehri sırayla indirir, her şehir bir sütun olacak şekilde kaydeder."""
    df = pd.DataFrame()
    for sehir, (enlem, boylam) in SEHIRLER.items():
        print(sehir, "indiriliyor...")
        saatlik = sehir_sicakligi(enlem, boylam)
        if df.empty:
            df["zaman"] = pd.to_datetime(saatlik["time"])
        df[sehir] = saatlik["temperature_2m"]
        time.sleep(1)  # siteye art arda yüklenmemek için

    df.to_csv(SICAKLIK_DOSYASI, index=False, encoding="utf-8-sig")
    return df


def sicaklik_oku():
    """Dosya daha önce indirildiyse onu okur, yoksa indirir."""
    if not os.path.exists(SICAKLIK_DOSYASI):
        return sicaklik_indir()
    return pd.read_csv(SICAKLIK_DOSYASI, encoding="utf-8-sig", parse_dates=["zaman"])


if __name__ == "__main__":
    df = sicaklik_oku()
    print("Satır sayısı:", len(df))
    print("İlk saat    :", df["zaman"].min())
    print("Son saat    :", df["zaman"].max())
    print("Boş değer   :", df.isna().sum().sum())
    print(df.describe().round(1))
