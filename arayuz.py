import os
import sys

import pandas as pd
import streamlit as st

sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), "src"))

import grafik
from grafik import AYLAR, sayi, yuzde
from gun_tahmini import GUN_TURLERI, gun_tahmin_et, gun_turu_ekle, model_kur
from hava_durumu import SICAKLIK_DOSYASI, sicaklik_indir, sicaklik_oku
from kesif import en_yuksek_gunler, olagandisi_gunler, sakin_saat
from sicaklik_karsilastir import karsilastir
from tahmin import senaryo, senaryo_modeli
from temizle import GUNLER, birlestir, gunluk_tablo, mevsim_bul, zaman_sutunlari_ekle
from veri_yukle import tuketim_oku

MEVSIMLER = ["Kış", "İlkbahar", "Yaz", "Sonbahar"]
UZUN_AYLAR = ["Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran", "Temmuz",
              "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık"]


# --- Veri hazırlama ---

@st.cache_data
def tuketim_hazirla():
    df = zaman_sutunlari_ekle(tuketim_oku())
    df["mevsim"] = df["ay"].map(mevsim_bul)
    return df


@st.cache_data
def olagandisi_hazirla():
    return olagandisi_gunler(tuketim_hazirla(), kac=2000)


@st.cache_data
def sicaklik_hazirla():
    return gunluk_tablo(zaman_sutunlari_ekle(birlestir(tuketim_oku(), sicaklik_oku())))


@st.cache_data
def karsilastirma_hazirla():
    return karsilastir(tuketim_oku(), sicaklik_oku())


@st.cache_resource
def model_hazirla():
    return senaryo_modeli(sicaklik_hazirla())


@st.cache_resource
def gun_modeli_hazirla():
    return model_kur(gun_turu_ekle(sicaklik_hazirla()))


def tarih_yaz(gun):
    return f"{gun.day} {UZUN_AYLAR[gun.month - 1]} {gun.year}, {GUNLER[gun.dayofweek]}"


def sicaklik_yoksa_dur():
    """Sıcaklık dosyası yoksa indirme düğmesi gösterir ve sayfayı orada bitirir."""
    if os.path.exists(SICAKLIK_DOSYASI):
        return
    with st.container(border=True):
        st.write("**Bu sayfa için sıcaklık verisi gerekiyor.**")
        st.write("7 şehrin 3 yıllık sıcaklığı bir kere indirilecek, sonra hep hazır olacak.")
        if st.button("Sıcaklık verisini indir", type="primary"):
            try:
                with st.spinner("İndiriliyor, biraz sürebilir..."):
                    sicaklik_indir()
            except Exception:
                st.error("İndirilemedi. İnternetini kontrol edip tekrar dene.")
                st.stop()
            st.rerun()
    st.stop()


# --- Sayfalar ---

def ozet_sayfasi():
    st.title("Türkiye elektriği ne zaman harcıyor?")
    st.write("Kasım 2023 ile Ekim 2026 arasındaki 26.304 saatin tüketimine baktık. Öne çıkanlar burada.")

    df = tuketim_hazirla()
    rekor = df.loc[df["tuketim"].idxmax()]
    mevsim_ort = df.groupby("mevsim")["tuketim"].mean()
    ici = df.loc[~df["hafta_sonu"], "tuketim"].mean()
    sonu = df.loc[df["hafta_sonu"], "tuketim"].mean()

    k1, k2, k3 = st.columns(3)
    with k1.container(border=True):
        st.metric("Rekor saat", f"{sayi(rekor['tuketim'])} MWh")
        st.caption(f"{tarih_yaz(rekor['zaman'])}, saat {rekor['saat']}:00")
    with k2.container(border=True):
        st.metric("Yaz, ilkbahara göre", yuzde((mevsim_ort["Yaz"] / mevsim_ort["İlkbahar"] - 1) * 100))
        st.caption("Zirve kışın değil, yazın yaşanıyor")
    with k3.container(border=True):
        st.metric("Hafta sonu, hafta içine göre", yuzde((sonu / ici - 1) * 100))
        st.caption("İş yerleri kapanınca tüketim düşüyor")

    st.subheader("Bir gün nasıl geçiyor?")
    st.write("Hafta içi mesai saatleri yüksek. Hafta sonu ise en yoğun saat akşama kayıyor.")
    egri = df.groupby(["hafta_sonu", "saat"], as_index=False)["tuketim"].mean()
    egri["tur"] = egri["hafta_sonu"].map({False: "Hafta içi", True: "Hafta sonu"})
    egri["deger"] = egri["tuketim"].map(sayi)
    st.altair_chart(grafik.saat_cizgileri(egri, ["Hafta içi", "Hafta sonu"]))


def zaman_sayfasi():
    st.title("Zaman içinde tüketim")
    st.write("Bir dönem seç, o dönemin tüketimini gör. Çizginin üstünde gezinince günün değeri çıkar.")

    df = tuketim_hazirla()
    ilk, son = df["gun"].min(), df["gun"].max()
    donemler = {
        "Tümü": (ilk, son),
        "Son 1 yıl": (son - pd.Timedelta(days=364), son),
        "Yaz 2025": (pd.Timestamp("2025-06-01"), pd.Timestamp("2025-08-31")),
        "Yaz 2026": (pd.Timestamp("2026-06-01"), pd.Timestamp("2026-08-31")),
    }
    secilen = st.segmented_control("Dönem", list(donemler) + ["Kendim seçeyim"], default="Tümü")
    if secilen == "Kendim seçeyim":
        aralik = st.date_input("Başlangıç ve bitiş", (ilk.date(), son.date()),
                               min_value=ilk.date(), max_value=son.date(), format="DD.MM.YYYY")
        if len(aralik) != 2:
            st.info("Şimdi bitiş tarihini seç.")
            st.stop()
        bas, bit = pd.Timestamp(aralik[0]), pd.Timestamp(aralik[1])
    else:
        bas, bit = donemler[secilen or "Tümü"]

    secim = df[df["gun"].between(bas, bit)]
    k1, k2, k3 = st.columns(3)
    k1.metric("Ortalama", f"{sayi(secim['tuketim'].mean())} MWh")
    k2.metric("En yüksek saat", f"{sayi(secim['tuketim'].max())} MWh")
    k3.metric("En düşük saat", f"{sayi(secim['tuketim'].min())} MWh")

    gunluk = secim.groupby("gun", as_index=False)["tuketim"].mean()
    gunluk["tarih"] = gunluk["gun"].map(tarih_yaz)
    gunluk["deger"] = gunluk["tuketim"].map(sayi)
    st.altair_chart(grafik.zaman_grafigi(gunluk))

    st.subheader("Bu dönemin en yoğun 10 günü")
    tablo = en_yuksek_gunler(secim)
    st.dataframe(
        pd.DataFrame({"Gün": tablo["gun"].map(tarih_yaz), "Ortalama (MWh)": tablo["tuketim"].map(sayi)}),
        hide_index=True,
    )


def sakin_sayfasi():
    st.title("Makineyi ne zaman çalıştırayım?")
    st.write("Çamaşır, bulaşık ya da araç şarjı. Şebekenin en rahat olduğu saatleri bulalım.")

    df = tuketim_hazirla()
    k1, k2, k3 = st.columns(3)
    mevsim = k1.selectbox("Hangi mevsim?", MEVSIMLER)
    gun_tipi = k2.selectbox("Hangi gün?", ["Hafta içi", "Hafta sonu"])
    sure = k3.selectbox("Kaç saat sürecek?", [1, 2, 3, 4, 5, 6], index=1)
    gunduz = st.toggle("Gece yarısından sabah 8'e kadar olan saatleri önerme", value=True)

    secim = df[(df["mevsim"] == mevsim) & (df["hafta_sonu"] == (gun_tipi == "Hafta sonu"))]
    bas, bit, ort = sakin_saat(secim, sure, gunduz)
    saatlik = secim.groupby("saat", as_index=False)["tuketim"].mean()
    fark = (1 - ort / saatlik["tuketim"].max()) * 100

    with st.container(border=True):
        st.metric("En sakin aralık", f"{bas:02d}:00 - {bit:02d}:00")
        st.write(f"Günün en yoğun saatine göre tüketim %{fark:.0f} daha az.")

    saatlik["secili"] = saatlik["saat"].between(bas, bit - 1)
    saatlik["deger"] = saatlik["tuketim"].map(sayi)
    st.altair_chart(grafik.saat_cubuklari(saatlik))
    st.caption("Yeşil saatler önerilen aralık. Bu bir fiyat bilgisi değil, sadece tüketim yoğunluğu.")


def olagandisi_sayfasi():
    st.title("Olağandışı günler")
    st.write("Takvimde resmi tatil değil ama tüketim beklenenden çok farklı. Sence o gün ne oldu?")

    bayram = st.segmented_control("Göster", ["Bayramla ilgisi olmayanlar", "Bayram çevresi"],
                                  default="Bayramla ilgisi olmayanlar")
    tablo = olagandisi_hazirla()
    tablo = tablo[tablo["bayrama_yakin"] == (bayram == "Bayram çevresi")].head(15).copy()
    tablo["tarih"] = tablo["gun"].map(lambda g: f"{g.day} {UZUN_AYLAR[g.month - 1]} {g.year}")
    tablo["fark"] = tablo["fark_%"]
    tablo["yazi"] = tablo["fark"].map(yuzde)
    tablo["deger"] = tablo["tuketim"].map(sayi)
    tablo["beklenen_yazi"] = tablo["beklenen"].map(sayi)
    sutunlar = ["tarih", "fark", "yazi", "deger", "beklenen_yazi"]
    st.altair_chart(grafik.fark_cubuklari(tablo[sutunlar]))
    st.caption("Turuncu: beklenenden fazla. Yeşil: beklenenden az. "
               "Beklenen değer, önceki ve sonraki 3 haftanın aynı günlerinin medyanı.")

    with st.expander("Bildiklerimiz"):
        st.write("- **31 Mart 2024:** Yerel seçim günü")
        st.write("- **28 Ekim 2024:** Cumhuriyet Bayramı'ndan önceki pazartesi")
        st.write("- **31 Aralık 2024:** Yılbaşından önceki gün")
        st.write("- **5-9 Haziran 2024:** Büyük olasılıkla sıcak hava ve klima kullanımı "
                 "([Habertürk, MGM verisi](https://www.haberturk.com/haziranda-53-yillik-sicaklik-rekoru-kirildi-son-dakika-haberleri-3702936))")
        st.write("- **13-14 Mart 2025:** Hava çevre haftalardan yaklaşık 8 °C sıcaktı, ısıtma ihtiyacı azaldı")
        st.write("- **21 Ocak 2026:** Hava çevre haftalardan yaklaşık 5,5 °C soğuktu, ısıtma ihtiyacı arttı")
        st.write("- **13 Eylül 2024 ve 13 Eylül 2025:** Hava biraz daha sıcaktı, ama farkın tamamını açıklamıyor")
        st.caption("Sıcaklıklar 7 şehrin ortalaması (Open-Meteo). Bunlar olası sebepler, kesin kanıt değil.")


def sicaklik_sayfasi():
    st.title("Hava tüketimi nasıl etkiliyor?")
    st.write("Her nokta bir iş günü. Hafta sonu ve tatiller çıkarıldı çünkü onlar zaten düşük.")
    sicaklik_yoksa_dur()

    gunluk = sicaklik_hazirla()
    is_gunu = gunluk[~gunluk["hafta_sonu"] & (gunluk["tatil"] == "")].copy()
    is_gunu["tarih"] = is_gunu["gun"].map(tarih_yaz)
    is_gunu["derece"] = is_gunu["sicaklik"].map(lambda s: f"{s:.1f} °C".replace(".", ","))
    is_gunu["deger"] = is_gunu["tuketim"].map(sayi)
    st.altair_chart(grafik.sicaklik_noktalari(is_gunu[["sicaklik", "tuketim", "tarih", "derece", "deger"]]))

    st.subheader("Hangi bölgenin havasına bakmalı?")
    st.write("Türkiye için tek sıcaklık seçmenin üç yolunu denedik. Yüzde ne kadar yüksekse "
             "o sıcaklık tüketimdeki değişimi o kadar iyi açıklıyor.")
    for sutun, (ad, r2) in zip(st.columns(3), karsilastirma_hazirla().items()):
        with sutun.container(border=True):
            st.metric(ad, f"%{r2 * 100:.1f}".replace(".", ","))


def senaryo_sayfasi():
    st.title("Ya hava değişirse?")
    st.write("Kaydırıcıyı oynat. Son 3 yılın her günü daha sıcak ya da daha soğuk olsaydı ne olurdu?")
    sicaklik_yoksa_dur()

    fark = st.slider("Hava kaç derece farklı olsun?", -5, 5, 2, format="%+d °C")
    sonuc = senaryo(sicaklik_hazirla(), *model_hazirla(), fark)
    sonuc["mevsim"] = sonuc["ay"].map(mevsim_bul)

    ort = sonuc.groupby("mevsim")[["simdiki", "senaryo"]].mean()
    for sutun, mevsim in zip(st.columns(4), MEVSIMLER):
        with sutun.container(border=True):
            st.metric(mevsim, yuzde((ort.loc[mevsim, "senaryo"] / ort.loc[mevsim, "simdiki"] - 1) * 100))

    aylik = sonuc.groupby("ay", as_index=False)[["simdiki", "senaryo"]].mean()
    aylik = aylik.rename(columns={"simdiki": "Şimdiki hava", "senaryo": "Senaryo"})
    aylik = aylik.melt("ay", var_name="tur", value_name="tuketim")
    aylik["ay_adi"] = aylik["ay"].map(lambda a: AYLAR[a - 1])
    aylik["deger"] = aylik["tuketim"].map(sayi)
    st.altair_chart(grafik.senaryo_cizgileri(aylik, ["Şimdiki hava", "Senaryo"]))
    st.caption("Bu bir tahmin. Geçmişteki ilişkinin aynı kaldığını varsayıyor, "
               "örneğin klima sayısının artmasını hesaba katmıyor.")


def gun_kur_sayfasi():
    st.title("Kendi gününü kur")
    st.write("Bir gün hayal et, o gün Türkiye'nin ne kadar elektrik harcayacağını tahmin edelim.")
    sicaklik_yoksa_dur()

    gunluk = gun_turu_ekle(sicaklik_hazirla())
    kurulan = gun_modeli_hazirla()

    k1, k2, k3 = st.columns(3)
    ay = UZUN_AYLAR.index(k1.selectbox("Hangi ay?", UZUN_AYLAR, index=6)) + 1
    haftanin_gunu = GUNLER.index(k2.selectbox("Hangi gün?", GUNLER))
    tur = k3.selectbox("Nasıl bir gün?", GUN_TURLERI)

    # Kaydırıcı, o ayda gerçekten görülen sıcaklıkların dışına çıkmıyor
    ay_sicaklik = gunluk.loc[gunluk["ay"] == ay, "sicaklik"]
    normal = int(round(ay_sicaklik.mean()))
    derece = st.slider("Türkiye ortalama sıcaklığı", int(ay_sicaklik.min()), int(ay_sicaklik.max()) + 1,
                       normal, format="%d °C", key=f"derece_{ay}")

    son_gun = gunluk["gun"].max()
    sonuc = gun_tahmin_et(kurulan, ay, haftanin_gunu, derece, tur, son_gun)
    siradan = gun_tahmin_et(kurulan, ay, haftanin_gunu, normal, "Normal gün", son_gun)
    hava_etkisi = gun_tahmin_et(kurulan, ay, haftanin_gunu, derece, "Normal gün", son_gun) - siradan
    tur_etkisi = sonuc - siradan - hava_etkisi

    with st.container(border=True):
        st.metric("Tahmin (saatlik ortalama)", f"{sayi(sonuc)} MWh")
        st.write(f"Bu ayın sıradan bir {GUNLER[haftanin_gunu].lower()} gününe göre "
                 f"**{yuzde((sonuc / siradan - 1) * 100)}**")

    k1, k2, k3 = st.columns(3)
    k1.metric("Sıradan gün", f"{sayi(siradan)} MWh")
    k2.metric("Havanın etkisi", f"{hava_etkisi:+,.0f} MWh".replace(",", "."))
    k3.metric("Gün türünün etkisi", f"{tur_etkisi:+,.0f} MWh".replace(",", "."))
    st.caption(f"Sıradan gün: {UZUN_AYLAR[ay - 1]} ayının ortalama sıcaklığı olan {normal} °C'de tatil olmayan bir gün. "
               "Tahmin, tüketimin 2026 sonundaki düzeyine göre yapılıyor.")


def karsilastir_sayfasi():
    st.title("İki günü karşılaştır")
    df = tuketim_hazirla()
    ilk, son = df["gun"].min().date(), df["gun"].max().date()

    # İki tarih kutusunu yan yana koy
    k1, k2 = st.columns(2)
    gun1 = k1.date_input("Birinci gün", pd.Timestamp("2025-07-28"),
                         min_value=ilk, max_value=son, format="DD.MM.YYYY")
    gun2 = k2.date_input("İkinci gün", pd.Timestamp("2025-06-06"),
                         min_value=ilk, max_value=son, format="DD.MM.YYYY")
    if gun1 == gun2:
        st.info("Karşılaştırmak için iki farklı gün seç.")
        st.stop()

    # Seçilen iki günün saatlik verisini al
    parcalar = []
    for gun, sutun in [(gun1, k1), (gun2, k2)]:
        parca = df[df["gun"] == pd.Timestamp(gun)].copy()
        parca["tur"] = tarih_yaz(pd.Timestamp(gun))
        parcalar.append(parca)
        sutun.metric("Günün ortalaması", f"{sayi(parca['tuketim'].mean())} MWh")

    # İki günü birleştirip üst üste çiz
    tablo = pd.concat(parcalar)
    tablo["deger"] = tablo["tuketim"].map(sayi)
    sira = [tarih_yaz(pd.Timestamp(gun1)), tarih_yaz(pd.Timestamp(gun2))]
    st.altair_chart(grafik.saat_cizgileri(tablo[["saat", "tuketim", "tur", "deger"]], sira))


# --- Menü ---

SAYFALAR = {
    "Özet": ozet_sayfasi,
    "Kendi gününü kur": gun_kur_sayfasi,
    "Zaman içinde tüketim": zaman_sayfasi,
    "İki günü karşılaştır": karsilastir_sayfasi,
    "Ne zaman çalıştırayım?": sakin_sayfasi,
    "Olağandışı günler": olagandisi_sayfasi,
    "Hava ve tüketim": sicaklik_sayfasi,
    "Ya hava değişirse?": senaryo_sayfasi,
}

st.set_page_config(page_title="Türkiye Elektrik Tüketimi", page_icon="⚡", layout="centered")
st.sidebar.markdown("## ⚡ Elektrik Tüketimi")
secilen_sayfa = st.sidebar.radio("Sayfalar", list(SAYFALAR), label_visibility="collapsed")
st.sidebar.caption("Veri: EPİAŞ ve Open-Meteo")
SAYFALAR[secilen_sayfa]()

