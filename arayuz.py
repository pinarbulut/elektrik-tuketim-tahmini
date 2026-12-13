import os
import sys

import pandas as pd
import streamlit as st

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

from hava_durumu import SICAKLIK_DOSYASI, sicaklik_indir, sicaklik_oku
from kesif import en_yuksek_gunler, olagandisi_gunler, sakin_saat
from sicaklik_karsilastir import karsilastir
from tahmin import senaryo, senaryo_modeli
from temizle import birlestir, gunluk_tablo, mevsim_bul, zaman_sutunlari_ekle
from veri_yukle import tuketim_oku

MAVI = "#257de0"
TURUNCU = "#f47230"
MEVSIMLER = ["Kış", "İlkbahar", "Yaz", "Sonbahar"]


def sayi(deger):
    """38584.2 -> 38.584"""
    return f"{deger:,.0f}".replace(",", ".")


@st.cache_data
def tuketim_hazirla():
    df = zaman_sutunlari_ekle(tuketim_oku())
    df["mevsim"] = df["ay"].map(mevsim_bul)
    return df


@st.cache_data
def sicaklik_hazirla():
    return gunluk_tablo(zaman_sutunlari_ekle(birlestir(tuketim_oku(), sicaklik_oku())))


@st.cache_data
def karsilastirma_hazirla():
    return karsilastir(tuketim_oku(), sicaklik_oku())


@st.cache_resource
def model_hazirla():
    return senaryo_modeli(sicaklik_hazirla())


st.set_page_config(page_title="Türkiye Elektrik Tüketimi", layout="wide")
st.title("Türkiye Elektrik Tüketimi")
st.caption("EPİAŞ saatlik tüketim verisi, Kasım 2023 - Ekim 2026")

df = tuketim_hazirla()

ilk_gun = df["gun"].min().date()
son_gun = df["gun"].max().date()
aralik = st.sidebar.date_input(
    "Tarih aralığı", (ilk_gun, son_gun), min_value=ilk_gun, max_value=son_gun, format="DD.MM.YYYY"
)
st.sidebar.caption("Tarih aralığı sadece Tüketim sekmesini değiştirir.")
if len(aralik) != 2:
    st.info("Bitiş tarihini de seç.")
    st.stop()

sekme1, sekme2, sekme3, sekme4, sekme5 = st.tabs(
    ["Tüketim", "Sıcaklık", "Ya hava değişirse?", "Olağandışı günler", "Sakin saat"]
)

with sekme1:
    secim = df[df["gun"].between(pd.Timestamp(aralik[0]), pd.Timestamp(aralik[1]))]
    k1, k2, k3 = st.columns(3)
    k1.metric("Ortalama (MWh)", sayi(secim["tuketim"].mean()))
    k2.metric("En yüksek saat (MWh)", sayi(secim["tuketim"].max()))
    k3.metric("En düşük saat (MWh)", sayi(secim["tuketim"].min()))

    st.subheader("Günlük ortalama tüketim")
    st.line_chart(secim.groupby("gun")["tuketim"].mean(), color=MAVI, x_label="Tarih", y_label="MWh")

    st.subheader("Saatlere göre ortalama")
    st.line_chart(secim.groupby("saat")["tuketim"].mean(), color=MAVI, x_label="Saat", y_label="MWh")

    st.subheader("En çok tüketilen 10 gün")
    tablo = en_yuksek_gunler(secim)
    tablo["gun"] = tablo["gun"].dt.strftime("%d.%m.%Y")
    tablo["tuketim"] = tablo["tuketim"].map(sayi)
    st.dataframe(tablo.rename(columns={"gun": "Gün", "tuketim": "Ortalama (MWh)"}), hide_index=True)

sicaklik_var = os.path.exists(SICAKLIK_DOSYASI)

with sekme2:
    if not sicaklik_var:
        st.info("Sıcaklık verisi henüz indirilmemiş.")
        if st.button("Sıcaklık verisini indir"):
            with st.spinner("7 şehir indiriliyor..."):
                sicaklik_indir()
            st.rerun()
    else:
        gunluk = sicaklik_hazirla()
        is_gunu = gunluk[~gunluk["hafta_sonu"] & (gunluk["tatil"] == "")]
        st.subheader("Sıcaklığa göre günlük tüketim")
        st.caption("Her nokta bir iş günü. Hafta sonu ve tatiller çıkarıldı.")
        st.scatter_chart(
            is_gunu, x="sicaklik", y="tuketim", color=MAVI,
            x_label="Türkiye sıcaklığı (°C)", y_label="Ortalama tüketim (MWh)",
        )
        st.subheader("Hangi sıcaklık tüketimi daha iyi açıklıyor?")
        st.caption("R2 ne kadar 1'e yakınsa o sıcaklık tüketimi o kadar iyi açıklıyor.")
        r2 = karsilastirma_hazirla()
        for sutun, (ad, deger) in zip(st.columns(3), r2.items()):
            sutun.metric(ad, f"{deger:.3f}".replace(".", ","))

with sekme3:
    if not sicaklik_var:
        st.info("Bu bölüm için önce Sıcaklık sekmesinden veriyi indir.")
    else:
        fark = st.slider("Hava her gün kaç derece farklı olsaydı?", -5, 5, 2)
        gunluk = sicaklik_hazirla()
        model, isitma, sogutma = model_hazirla()
        sonuc = senaryo(gunluk, model, isitma, sogutma, fark)
        sonuc["mevsim"] = sonuc["ay"].map(mevsim_bul)

        ort = sonuc.groupby("mevsim")[["simdiki", "senaryo"]].mean()
        for sutun, mevsim in zip(st.columns(4), MEVSIMLER):
            degisim = (ort.loc[mevsim, "senaryo"] / ort.loc[mevsim, "simdiki"] - 1) * 100
            sutun.metric(mevsim, f"%{degisim:+.1f}".replace(".", ","))

        aylik = sonuc.groupby("ay")[["simdiki", "senaryo"]].mean()
        aylik.columns = ["Şimdiki hava", "Senaryo"]
        st.line_chart(aylik, color=[MAVI, TURUNCU], x_label="Ay", y_label="Ortalama tüketim (MWh)")
        st.caption(
            "Bu bir tahmin. Model geçmişteki ilişkinin aynı kaldığını varsayıyor. "
            "Örneğin klima sayısının artmasını hesaba katmıyor."
        )

with sekme4:
    st.subheader("Takvimde tatil görünmüyor ama tüketim beklenenden çok farklı")
    st.caption("Beklenen değer, önceki ve sonraki 3 haftanın aynı günlerinin medyanı.")
    bayram_haric = st.checkbox("Bayram çevresindeki günleri gizle")
    tablo = olagandisi_gunler(df, kac=1000)
    if bayram_haric:
        tablo = tablo[~tablo["bayrama_yakin"]]
    tablo = tablo.head(15).copy()
    tablo["gun"] = tablo["gun"].dt.strftime("%d.%m.%Y")
    tablo["tuketim"] = tablo["tuketim"].map(sayi)
    tablo["beklenen"] = tablo["beklenen"].map(sayi)
    tablo["fark_%"] = tablo["fark_%"].map(lambda f: f"{f:+.1f}".replace(".", ","))
    tablo["bayrama_yakin"] = tablo["bayrama_yakin"].map({True: "Evet", False: "Hayır"})
    tablo.columns = ["Gün", "Gerçek (MWh)", "Beklenen (MWh)", "Fark (%)", "Bayrama yakın mı?"]
    st.dataframe(tablo, hide_index=True)

with sekme5:
    st.subheader("Çamaşır makinesini ne zaman çalıştırayım?")
    st.caption("Şebekenin en az yüklü olduğu saatleri bulur. Fiyat değil, tüketim yoğunluğu.")
    k1, k2, k3 = st.columns(3)
    mevsim = k1.selectbox("Mevsim", MEVSIMLER)
    gun_tipi = k2.selectbox("Gün", ["Hafta içi", "Hafta sonu"])
    sure = k3.slider("Kaç saat sürecek?", 1, 6, 2)
    gunduz = st.checkbox("Sadece 08:00 - 24:00 arası olsun", value=True)

    secim = df[(df["mevsim"] == mevsim) & (df["hafta_sonu"] == (gun_tipi == "Hafta sonu"))]
    bas, bit, ort = sakin_saat(secim, sure, gunduz)
    st.metric("En sakin aralık", f"{bas:02d}:00 - {bit:02d}:00")
    zirve = secim.groupby("saat")["tuketim"].mean().max()
    st.write(f"Bu aralıkta tüketim, günün en yoğun saatine göre %{(1 - ort / zirve) * 100:.0f} daha düşük.")
    st.bar_chart(secim.groupby("saat")["tuketim"].mean(), color=MAVI, x_label="Saat", y_label="MWh")
