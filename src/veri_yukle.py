import os
import pandas as pd

ANA_KLASOR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VERI_KLASORU = os.path.join(ANA_KLASOR, "veri")

DOSYALAR = [
    "tuketim_2023_2024.csv",
    "tuketim_2024_2025.csv",
    "tuketim_2025_2026.csv",
]


def tuketim_oku():
    """EPİAŞ'tan indirilen 3 dosyayı okur, temizler ve tek tablo olarak döndürür."""
    tablolar = []
    for dosya in DOSYALAR:
        yol = os.path.join(VERI_KLASORU, dosya)
        # EPİAŞ dosyasında ayraç ";", binlik "." ve ondalık "," geliyor.
        # Sütun adlarının başında görünmeyen karakter olduğu için adları biz veriyoruz.
        tablo = pd.read_csv(
            yol,
            sep=";",
            decimal=",",
            thousands=".",
            encoding="utf-8",
            header=0,
            names=["tarih", "saat", "tuketim"],
            dtype={"tarih": str, "saat": str},
        )
        tablolar.append(tablo)

    df = pd.concat(tablolar, ignore_index=True)

    # Tarih ve saat ayrı sütunlarda, ikisini birleştirip gerçek tarihe çeviriyoruz
    df["zaman"] = pd.to_datetime(df["tarih"] + " " + df["saat"], format="%d.%m.%Y %H:%M")
    df = df[["zaman", "tuketim"]]

    # 1 Kasım günleri iki dosyada birden var
    df = df.drop_duplicates(subset="zaman")

    # 1 Kasım 2026'nın sadece ilk 4 saati var, yarım günü almıyoruz
    df = df[df["zaman"] < "2026-11-01"]

    return df.sort_values("zaman").reset_index(drop=True)


def eksik_saatler(df):
    """Arada atlanmış saat varsa listesini döndürür."""
    olmasi_gereken = pd.date_range(df["zaman"].min(), df["zaman"].max(), freq="h")
    return olmasi_gereken.difference(pd.DatetimeIndex(df["zaman"]))


if __name__ == "__main__":
    df = tuketim_oku()
    print("Satır sayısı:", len(df))
    print("İlk saat    :", df["zaman"].min())
    print("Son saat    :", df["zaman"].max())
    print("Boş değer   :", df["tuketim"].isna().sum())
    print("Eksik saat  :", len(eksik_saatler(df)))
