import holidays
import pandas as pd
from sklearn.linear_model import LinearRegression

# Bölge nüfusları, TÜİK ADNKS 2025 (illerin toplamı).
# Her şehrin ağırlığı temsil ettiği bölgenin nüfusu.
BOLGE_NUFUSU = {
    "İstanbul": 26711525,    # Marmara
    "Ankara": 13809574,      # İç Anadolu
    "İzmir": 11011261,       # Ege
    "Antalya": 11028175,     # Akdeniz
    "Samsun": 8041038,       # Karadeniz
    "Diyarbakır": 9587992,   # Güneydoğu Anadolu
    "Erzurum": 5902603,      # Doğu Anadolu
}

GUNLER = ["Pazartesi", "Salı", "Çarşamba", "Perşembe", "Cuma", "Cumartesi", "Pazar"]

# Ramazan ayının ilk ve son günü
RAMAZAN = [
    ("2024-03-11", "2024-04-09"),
    ("2025-03-01", "2025-03-29"),
    ("2026-02-19", "2026-03-19"),
]


def zaman_sutunlari_ekle(df):
    """Saat, gün, ay, hafta sonu, tatil ve Ramazan sütunlarını ekler."""
    df = df.copy()
    df["gun"] = df["zaman"].dt.normalize()
    df["saat"] = df["zaman"].dt.hour
    df["ay"] = df["zaman"].dt.month
    df["haftanin_gunu"] = df["zaman"].dt.dayofweek  # 0 = Pazartesi
    df["hafta_sonu"] = df["haftanin_gunu"] >= 5

    tatiller = holidays.Turkey(years=[2023, 2024, 2025, 2026], language="tr")
    df["tatil"] = df["zaman"].dt.date.map(lambda gun: tatiller.get(gun, ""))

    df["ramazan"] = False
    for ilk, son in RAMAZAN:
        df.loc[df["gun"].between(ilk, son), "ramazan"] = True
    return df


def turkiye_sicakligi(sicaklik):
    """7 şehrin sıcaklığını nüfusa göre ağırlıklandırıp tek sütuna indirir."""
    toplam_nufus = sum(BOLGE_NUFUSU.values())
    endeks = 0
    for sehir, nufus in BOLGE_NUFUSU.items():
        endeks = endeks + sicaklik[sehir] * nufus / toplam_nufus
    return pd.DataFrame({"zaman": sicaklik["zaman"], "sicaklik": endeks})


def birlestir(tuketim, sicaklik):
    """Tüketim ile Türkiye sıcaklığını aynı saatte eşleştirir."""
    return tuketim.merge(turkiye_sicakligi(sicaklik), on="zaman", how="inner")


def gunluk_tablo(df):
    """Saatlik tabloyu günlük ortalamaya çevirir."""
    return df.groupby("gun", as_index=False).agg(
        tuketim=("tuketim", "mean"),
        sicaklik=("sicaklik", "mean"),
        ay=("ay", "first"),
        haftanin_gunu=("haftanin_gunu", "first"),
        hafta_sonu=("hafta_sonu", "first"),
        tatil=("tatil", "first"),
    )


def derece_gun(sicaklik, isitma_esigi, sogutma_esigi):
    """Havanın eşiklerin kaç derece altında ya da üstünde olduğunu hesaplar."""
    return pd.DataFrame({
        "isitma": (isitma_esigi - sicaklik).clip(lower=0),
        "sogutma": (sicaklik - sogutma_esigi).clip(lower=0),
    })


def esik_bul(sicaklik, tuketim):
    """Bütün eşik çiftlerini dener, tüketimi en iyi açıklayanı döndürür."""
    en_iyi_r2 = -1
    for isitma_esigi in range(8, 21):
        for sogutma_esigi in range(isitma_esigi, 27):
            X = derece_gun(sicaklik, isitma_esigi, sogutma_esigi)
            model = LinearRegression().fit(X, tuketim)
            r2 = model.score(X, tuketim)
            if r2 > en_iyi_r2:
                en_iyi_r2 = r2
                en_iyi = (isitma_esigi, sogutma_esigi, model, r2)
    return en_iyi


def mevsim_bul(ay):
    """Ay numarasından mevsim adını döndürür."""
    if ay in [12, 1, 2]:
        return "Kış"
    elif ay in [3, 4, 5]:
        return "İlkbahar"
    elif ay in [6, 7, 8]:
        return "Yaz"
    else:
        return "Sonbahar"
