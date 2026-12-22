"""Elektriğin ne kadarı sıcak hava yüzünden harcanıyor?

Çalıştırmak için: python src/klima.py
"""

from hava_durumu import sicaklik_oku
from temizle import birlestir, derece_gun, esik_bul, gunluk_tablo, zaman_sutunlari_ekle
from veri_yukle import tuketim_oku


def klima_payi(gunluk):
    """Her gün için sıcak havadan gelen ek tüketimi ve toplam içindeki payını tahmin eder."""
    # Eşikleri ve derece başına artışı iş günlerinden öğreniyoruz
    is_gunu = gunluk[~gunluk["hafta_sonu"] & (gunluk["tatil"] == "")]
    isitma, sogutma, model, _ = esik_bul(is_gunu["sicaklik"], is_gunu["tuketim"])
    derece_basina = model.coef_[1]

    sonuc = gunluk[["gun", "tuketim", "sicaklik"]].copy()
    dereceler = derece_gun(gunluk["sicaklik"], isitma, sogutma)["sogutma"]
    sonuc["klima"] = dereceler * derece_basina
    sonuc["pay_%"] = sonuc["klima"] / sonuc["tuketim"] * 100
    return sonuc, sogutma, derece_basina


def yaz_ozeti(sonuc):
    """Haziran-ağustos arasını yıl yıl özetler."""
    yaz = sonuc[sonuc["gun"].dt.month.isin([6, 7, 8])]
    ozet = yaz.groupby(yaz["gun"].dt.year)[["sicaklik", "tuketim", "klima"]].mean()
    ozet["pay_%"] = ozet["klima"] / ozet["tuketim"] * 100
    return ozet.rename_axis("yaz")


if __name__ == "__main__":
    gunluk = gunluk_tablo(zaman_sutunlari_ekle(birlestir(tuketim_oku(), sicaklik_oku())))
    sonuc, esik, derece_basina = klima_payi(gunluk)

    print(f"Soğutma etkisi {esik} °C üstünde başlıyor.")
    print(f"Bu sıcaklığın üstündeki her derece, saatlik tüketimi {derece_basina:.0f} MWh artırıyor.")
    print()
    print("Yazlara göre (saatlik ortalama, MWh)")
    print(yaz_ozeti(sonuc).round(1).to_string())
    print()
    print("Sıcak havanın payının en yüksek olduğu 5 gün")
    print(sonuc.nlargest(5, "pay_%").round(1).to_string(index=False))
    print()
    print("Not: Bu bir tahmin. Sıcakla birlikte artan sulama ve turizm gibi kullanımlar da içinde.")
