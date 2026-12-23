import altair as alt

MAVI = "#0f766e"
TURUNCU = "#e8590c"
ACIK = "#c3cddb"
YAZI = "#4a5878"

AYLAR = ["Oca", "Şub", "Mar", "Nis", "May", "Haz", "Tem", "Ağu", "Eyl", "Eki", "Kas", "Ara"]

# Eksende 40,000 yerine 40.000, April yerine Nis yazdırmak için
SAYI_YAZ = "replace(format(datum.value, ','), ',', '.')"
AY_YAZ = f"{AYLAR}[month(datum.value)] + ' ' + year(datum.value)"
SAAT_YAZ = "pad(datum.value, 2, '0', 'left') + ':00'"


def sayi(deger):
    """38584.2 -> 38.584"""
    return f"{deger:,.0f}".replace(",", ".")


def yuzde(deger):
    """-9.35 -> -%9,4"""
    isaret = "-" if deger < 0 else "+"
    return f"{isaret}%{abs(deger):.1f}".replace(".", ",")


def y_ekseni(sutun="tuketim", sifirdan=False):
    return alt.Y(
        f"{sutun}:Q",
        title="MWh",
        scale=alt.Scale(zero=sifirdan),
        axis=alt.Axis(labelExpr=SAYI_YAZ, tickCount=5),
    )


def sade(grafik, yukseklik=340):
    """Bütün grafiklere aynı sade görünümü verir."""
    return (
        grafik.properties(height=yukseklik)
        .configure_view(strokeWidth=0)
        .configure_axis(
            labelColor=YAZI, titleColor=YAZI, labelFontSize=13, titleFontSize=13,
            gridColor="#e8edf3", domain=False, ticks=False, labelPadding=8,
        )
        .configure_axisX(grid=False)
        .configure_legend(orient="top", title=None, labelColor=YAZI, labelFontSize=14, symbolStrokeWidth=3)
    )


def zaman_grafigi(tablo):
    """Günlük tüketim çizgisi. Tabloda gun, tuketim, tarih ve deger sütunları olmalı."""
    x = alt.X("gun:T", title=None, axis=alt.Axis(labelExpr=AY_YAZ, tickCount=8, labelOverlap=True))
    ipucu = [alt.Tooltip("tarih:N", title="Gün"), alt.Tooltip("deger:N", title="Ortalama (MWh)")]
    cizgi = alt.Chart(tablo).mark_line(color=MAVI, strokeWidth=1.5).encode(x=x, y=y_ekseni())
    yakin = alt.selection_point(on="pointerover", nearest=True, fields=["gun"], empty=False)
    nokta = alt.Chart(tablo).mark_circle(color=TURUNCU, size=90).encode(
        x=x, y=y_ekseni(), tooltip=ipucu,
        opacity=alt.condition(yakin, alt.value(1), alt.value(0)),
    ).add_params(yakin)
    return sade(cizgi + nokta)


def saat_cizgileri(tablo, sira):
    """Saatlik eğriler. Tabloda saat, tuketim, tur ve deger sütunları olmalı."""
    return sade(
        alt.Chart(tablo).mark_line(strokeWidth=2.5, point=alt.OverlayMarkDef(size=45)).encode(
            x=alt.X("saat:Q", title=None, scale=alt.Scale(domain=[0, 23]),
                    axis=alt.Axis(values=list(range(0, 24, 3)), labelExpr=SAAT_YAZ)),
            y=y_ekseni(),
            color=alt.Color("tur:N", sort=sira, scale=alt.Scale(domain=sira, range=[MAVI, TURUNCU])),
            tooltip=[alt.Tooltip("tur:N", title="Gün"), alt.Tooltip("saat:Q", title="Saat"),
                     alt.Tooltip("deger:N", title="MWh")],
        )
    )


def saat_cubuklari(tablo):
    """Saatlik çubuklar. secili sütunu True olan saatler renkli görünür."""
    return sade(
        alt.Chart(tablo).mark_bar(cornerRadiusEnd=4).encode(
            x=alt.X("saat:O", title=None, scale=alt.Scale(paddingInner=0.2),
                    axis=alt.Axis(labelExpr=SAAT_YAZ, labelAngle=0, values=list(range(0, 24, 3)))),
            y=y_ekseni(sifirdan=True),
            color=alt.condition("datum.secili", alt.value(MAVI), alt.value(ACIK)),
            tooltip=[alt.Tooltip("saat:O", title="Saat"), alt.Tooltip("deger:N", title="MWh")],
        ),
        yukseklik=280,
    )


def fark_cubuklari(tablo):
    """Beklenenden sapan günler. Tabloda tarih, fark ve yazi sütunları olmalı."""
    sinir = tablo["fark"].abs().max() * 1.25
    taban = alt.Chart(tablo).encode(
        y=alt.Y("tarih:N", sort=None, title=None),
        x=alt.X("fark:Q", title=None, axis=None, scale=alt.Scale(domain=[-sinir, sinir])),
        tooltip=[alt.Tooltip("tarih:N", title="Gün"), alt.Tooltip("deger:N", title="Gerçek (MWh)"),
                 alt.Tooltip("beklenen_yazi:N", title="Beklenen (MWh)"), alt.Tooltip("yazi:N", title="Fark")],
    )
    cubuk = taban.mark_bar(cornerRadiusEnd=4, height=18).encode(
        color=alt.condition("datum.fark > 0", alt.value(TURUNCU), alt.value(MAVI))
    )
    sag = taban.transform_filter("datum.fark > 0").mark_text(align="left", dx=6, fontSize=13, color=YAZI)
    sol = taban.transform_filter("datum.fark < 0").mark_text(align="right", dx=-6, fontSize=13, color=YAZI)
    return sade(cubuk + sag.encode(text="yazi:N") + sol.encode(text="yazi:N"), yukseklik=34 * len(tablo))


def sicaklik_noktalari(tablo):
    """Her nokta bir iş günü."""
    return sade(
        alt.Chart(tablo).mark_circle(color=MAVI, size=55, opacity=0.45).encode(
            x=alt.X("sicaklik:Q", title="Türkiye sıcaklığı (°C)", scale=alt.Scale(zero=False)),
            y=y_ekseni(),
            tooltip=[alt.Tooltip("tarih:N", title="Gün"), alt.Tooltip("derece:N", title="Sıcaklık"),
                     alt.Tooltip("deger:N", title="MWh")],
        ),
        yukseklik=400,
    )


def senaryo_cizgileri(tablo, sira):
    """Şimdiki hava ile senaryonun aylık karşılaştırması."""
    return sade(
        alt.Chart(tablo).mark_line(strokeWidth=2.5, point=alt.OverlayMarkDef(size=60)).encode(
            x=alt.X("ay_adi:N", sort=AYLAR, title=None, axis=alt.Axis(labelAngle=0)),
            y=y_ekseni(),
            color=alt.Color("tur:N", sort=sira, scale=alt.Scale(domain=sira, range=[MAVI, TURUNCU])),
            tooltip=[alt.Tooltip("tur:N", title="Durum"), alt.Tooltip("ay_adi:N", title="Ay"),
                     alt.Tooltip("deger:N", title="MWh")],
        )
    )

