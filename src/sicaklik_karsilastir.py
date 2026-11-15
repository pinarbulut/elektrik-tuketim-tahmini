import pandas as pd

from hava_durumu import sicaklik_oku
from temizle import BOLGE_NUFUSU, esik_bul, gunluk_tablo, turkiye_sicakligi, zaman_sutunlari_ekle
from veri_yukle import tuketim_oku


def karsilastir(tuketim, sicaklik):
    """Hangi sıcaklık tüketimi daha iyi açıklıyor? Üç seçeneğin R2 değerini verir."""
    sehirler = list(BOLGE_NUFUSU)
    secenekler = {
        "Sadece İstanbul": sicaklik["İstanbul"],
        "7 şehrin düz ortalaması": sicaklik[sehirler].mean(axis=1),
        "Nüfusa göre ağırlıklı": turkiye_sicakligi(sicaklik)["sicaklik"],
    }
    sonuc = {}
    for ad, seri in secenekler.items():
        tablo = pd.DataFrame({"zaman": sicaklik["zaman"], "sicaklik": seri})
        df = zaman_sutunlari_ekle(tuketim.merge(tablo, on="zaman"))
        gunluk = gunluk_tablo(df)
        is_gunu = gunluk[~gunluk["hafta_sonu"] & (gunluk["tatil"] == "")]
        sonuc[ad] = esik_bul(is_gunu["sicaklik"], is_gunu["tuketim"])[3]
    return pd.Series(sonuc)


if __name__ == "__main__":
    print(karsilastir(tuketim_oku(), sicaklik_oku()).round(3))
