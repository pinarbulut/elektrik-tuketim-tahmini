import pandas as pd
from sklearn.linear_model import LinearRegression

from temizle import derece_gun, esik_bul


def yuzde_hata(gercek, tahmin):
    """Ortalama yüzde hata (MAPE)."""
    return ((gercek - tahmin).abs() / gercek).mean() * 100


def gecen_hafta_tahmini(seri, haftalik_adim):
    """En basit tahmin: geçen hafta aynı gün ne olduysa bugün de o olur."""
    return seri.shift(haftalik_adim)


def takvim_sutunlari(gunluk):
    """Ay, haftanın günü ve tatil bilgisini modele uygun 0/1 sütunlarına çevirir."""
    takvim = pd.get_dummies(gunluk[["ay", "haftanin_gunu"]].astype(str), dtype=int)
    # Bayramlardaki düşüş diğer tatillerden çok daha büyük, o yüzden ayrı sütun
    bayram = gunluk["tatil"].isin(["Ramazan Bayramı", "Kurban Bayramı"])
    takvim["bayram"] = bayram.astype(int)
    takvim["diger_tatil"] = ((gunluk["tatil"] != "") & ~bayram).astype(int)
    return takvim


def senaryo_modeli(gunluk):
    """Takvim + sıcaklık modelini bütün günlerle kurar."""
    is_gunu = gunluk[~gunluk["hafta_sonu"] & (gunluk["tatil"] == "")]
    isitma, sogutma, _, _ = esik_bul(is_gunu["sicaklik"], is_gunu["tuketim"])
    X = takvim_sutunlari(gunluk).join(derece_gun(gunluk["sicaklik"], isitma, sogutma))
    model = LinearRegression().fit(X, gunluk["tuketim"])
    return model, isitma, sogutma


def senaryo(gunluk, model, isitma, sogutma, derece_farki):
    """Hava her gün derece_farki kadar farklı olsaydı tüketim ne olurdu?"""
    takvim = takvim_sutunlari(gunluk)
    X_bugun = takvim.join(derece_gun(gunluk["sicaklik"], isitma, sogutma))
    X_yeni = takvim.join(derece_gun(gunluk["sicaklik"] + derece_farki, isitma, sogutma))
    return pd.DataFrame({
        "gun": gunluk["gun"],
        "ay": gunluk["ay"],
        "simdiki": model.predict(X_bugun),
        "senaryo": model.predict(X_yeni),
    })
