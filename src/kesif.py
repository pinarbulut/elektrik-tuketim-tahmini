import pandas as pd

BAYRAMLAR = ["Ramazan Bayramı", "Kurban Bayramı"]


def en_yuksek_gunler(df, kac=10):
    """Günlük ortalaması en yüksek günleri döndürür."""
    gunluk = df.groupby("gun")["tuketim"].mean()
    return gunluk.nlargest(kac).reset_index()


def bayrama_yakin(gun, bayram_gunleri, uzaklik=4):
    """Gün, bir bayrama en fazla 4 gün uzaktaysa True döndürür."""
    farklar = abs((bayram_gunleri - gun).days)
    return farklar.min() <= uzaklik


def olagandisi_gunler(df, kac=10):
    """Resmi tatil olmadığı halde beklenenden çok sapan günleri bulur.

    Beklenen değer, önceki ve sonraki 3 haftanın aynı günlerinin medyanı.
    """
    gunluk = df.groupby("gun").agg(tuketim=("tuketim", "mean"), tatil=("tatil", "first"))
    bayram_gunleri = gunluk.index[gunluk["tatil"].isin(BAYRAMLAR)]

    # Bayram haftaları normal olmadığı için karşılaştırmada kullanılmıyor
    normal_gunler = {}
    for gun, satir in gunluk.iterrows():
        if satir["tatil"] == "" and not bayrama_yakin(gun, bayram_gunleri):
            normal_gunler[gun] = satir["tuketim"]

    satirlar = []
    for gun, satir in gunluk.iterrows():
        if satir["tatil"] != "":
            continue
        komsular = []
        for hafta in [-3, -2, -1, 1, 2, 3]:
            komsu = gun + pd.Timedelta(weeks=hafta)
            if komsu in normal_gunler:
                komsular.append(normal_gunler[komsu])
        if len(komsular) < 3:
            continue
        beklenen = pd.Series(komsular).median()
        fark = (satir["tuketim"] / beklenen - 1) * 100
        yakin = bayrama_yakin(gun, bayram_gunleri)
        satirlar.append([gun, satir["tuketim"], beklenen, fark, yakin])

    sonuc = pd.DataFrame(satirlar, columns=["gun", "tuketim", "beklenen", "fark_%", "bayrama_yakin"])
    sira = sonuc["fark_%"].abs().sort_values(ascending=False).index
    return sonuc.loc[sira].head(kac).reset_index(drop=True)


def sakin_saat(df, sure, sadece_gunduz=False):
    """Şebekenin en az yüklü olduğu, verilen saat uzunluğundaki aralığı bulur."""
    saatlik = df.groupby("saat")["tuketim"].mean()
    ilk_saat = 8 if sadece_gunduz else 0

    en_dusuk = None
    for baslangic in range(ilk_saat, 24 - sure + 1):
        ortalama = saatlik.loc[baslangic:baslangic + sure - 1].mean()
        if en_dusuk is None or ortalama < en_dusuk:
            en_dusuk = ortalama
            en_iyi = baslangic
    return en_iyi, en_iyi + sure, en_dusuk
