"""Ay, gün, sıcaklık, gün türü ve yıllık artışa bakarak bir günün tüketimini tahmin eder.

Çalıştırmak için: python src/gun_tahmini.py
"""
import pandas as pd
from sklearn.linear_model import LinearRegression

from hava_durumu import sicaklik_oku
from tahmin import yuzde_hata
from temizle import birlestir, derece_gun, esik_bul, gunluk_tablo, zaman_sutunlari_ekle
from veri_yukle import tuketim_oku

DINI_BAYRAMLAR = ["Ramazan Bayramı", "Kurban Bayramı"]
GUN_TURLERI = ["Normal gün", "Arife", "Dini bayram", "Diğer resmi tatil", "Köprü günü"]
ILK_GUN = pd.Timestamp("2023-11-01")


def gun_turu_ekle(gunluk):
    """Her güne normal, arife, dini bayram ya da diğer tatil etiketi verir."""
    gunluk = gunluk.copy()
    bayram = gunluk["tatil"].isin(DINI_BAYRAMLAR)
    yarin_bayram = bayram.shift(-1, fill_value=False)

    gunluk["tur"] = "Normal gün"
    gunluk.loc[gunluk["tatil"] != "", "tur"] = "Diğer resmi tatil"
    # Köprü günü: iki boş gün arasındaki iş günü, en az biri resmi tatil
    resmi = gunluk["tatil"] != ""
    bos = resmi | gunluk["hafta_sonu"]
    arada = bos.shift(1, fill_value=False) & bos.shift(-1, fill_value=False)
    resmiye_komsu = resmi.shift(1, fill_value=False) | resmi.shift(-1, fill_value=False)
    gunluk.loc[~bos & arada & resmiye_komsu, "tur"] = "Köprü günü"
    gunluk.loc[yarin_bayram & ~bayram, "tur"] = "Arife"
    gunluk.loc[bayram, "tur"] = "Dini bayram"
    return gunluk


def sutunlari_hazirla(gunluk, isitma, sogutma, artis=True):
    """Kriterleri modelin anlayacağı sayılara çevirir."""
    X = derece_gun(gunluk["sicaklik"], isitma, sogutma)
    for ay in range(2, 13):
        X[f"ay_{ay}"] = (gunluk["ay"] == ay).astype(int)
    for gun in range(1, 7):
        X[f"gun_{gun}"] = (gunluk["haftanin_gunu"] == gun).astype(int)
    for tur in GUN_TURLERI[1:]:
        X[tur] = (gunluk["tur"] == tur).astype(int)
    if artis:
        # Başlangıçtan beri kaç yıl geçti? Tüketimin yıldan yıla büyümesini bu sütun taşıyor
        X["yil"] = (gunluk["gun"] - ILK_GUN).dt.days / 365
    return X


def model_kur(gunluk, artis=True):
    is_gunu = gunluk[~gunluk["hafta_sonu"] & (gunluk["tatil"] == "")]
    isitma, sogutma, _, _ = esik_bul(is_gunu["sicaklik"], is_gunu["tuketim"])
    X = sutunlari_hazirla(gunluk, isitma, sogutma, artis)
    return LinearRegression().fit(X, gunluk["tuketim"]), isitma, sogutma


def gun_tahmin_et(kurulan, ay, haftanin_gunu, sicaklik, tur, tarih):
    """Kullanıcının kurduğu gün için ortalama tüketimi (MWh) döndürür."""
    model, isitma, sogutma = kurulan
    satir = pd.DataFrame({
        "gun": [tarih], "ay": [ay], "haftanin_gunu": [haftanin_gunu],
        "sicaklik": [sicaklik], "tur": [tur],
    })
    return model.predict(sutunlari_hazirla(satir, isitma, sogutma))[0]


def hata_olc(gunluk, artis):
    """İlk 2 yılla öğrenir, son yılı görmeden tahmin eder."""
    egitim = gunluk["gun"] < "2025-11-01"
    model, isitma, sogutma = model_kur(gunluk[egitim], artis)
    tahmin = model.predict(sutunlari_hazirla(gunluk[~egitim], isitma, sogutma, artis))
    return yuzde_hata(gunluk.loc[~egitim, "tuketim"], tahmin)


if __name__ == "__main__":
    gunluk = gunluk_tablo(zaman_sutunlari_ekle(birlestir(tuketim_oku(), sicaklik_oku())))
    gunluk = gun_turu_ekle(gunluk)
    print("Yıllık artış kriteri olmadan: %", round(hata_olc(gunluk, artis=False), 2), "hata")
    print("Yıllık artış kriteriyle     : %", round(hata_olc(gunluk, artis=True), 2), "hata")

    model, _, _ = model_kur(gunluk)
    print("Tüketim yılda ortalama", round(model.coef_[-1]), "MWh artıyor (saatlik)")
