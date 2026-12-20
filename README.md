# Türkiye Elektrik Tüketimi ve Hava Durumu Analizi

YMS 301 Python'a Hızlı Geçiş dersi dönem projesi.

## Projenin Amacı

Türkiye'nin saatlik elektrik tüketimi gün içinde, hafta içinde ve mevsimlere göre ciddi şekilde değişiyor. Bu değişimin en önemli nedenlerinden biri hava durumu. Kışın ısınma, yazın da klima kullanımı tüketimi yukarı çekiyor.

Bu projenin amacı, Türkiye geneli elektrik tüketimi ile hava sıcaklığı arasındaki ilişkiyi veriye dayanarak ortaya koymak ve tüketimi etkileyen diğer faktörleri (saat, gün, mevsim, resmi tatiller) incelemektir.

## Temel Problem: Hangi Bölgenin Havası?

Türkiye'de 7 coğrafi bölge var ve aynı saatte her birinin sıcaklığı birbirinden çok farklı olabiliyor. Elimizdeki tüketim verisi ise Türkiye geneli için tek bir değer. Bu yüzden tek bir şehrin sıcaklığını kullanmak yanıltıcı olur.

Bu sorunu çözmek için her bölgeden bir temsilci şehir seçip bu şehirlerin sıcaklıklarını ağırlıklı ortalama ile tek bir **Türkiye sıcaklık endeksi**ne çeviriyoruz. Ağırlık olarak her bölgenin nüfusunu kullanıyoruz (TÜİK ADNKS 2025, illerin toplamı). Böylece tüketimin yoğun olduğu batı bölgelerinin sıcaklığı endekste daha fazla söz sahibi oluyor.

Temsilci şehirler: İstanbul (Marmara), Ankara (İç Anadolu), İzmir (Ege), Antalya (Akdeniz), Samsun (Karadeniz), Erzurum (Doğu Anadolu), Diyarbakır (Güneydoğu Anadolu).

## Hedefler

1. EPİAŞ Şeffaflık Platformu'ndan 3 yıllık saatlik tüketim verisini toplamak ve temizlemek
2. 7 temsilci şehrin aynı döneme ait saatlik sıcaklık verisini toplamak
3. Ağırlıklı Türkiye sıcaklık endeksini oluşturmak
4. Tüketimin saatlik, haftalık ve mevsimsel örüntülerini görselleştirmek
5. Sıcaklık ile tüketim arasındaki ilişkiyi incelemek ve ısıtma/soğutma etkisinin hangi sıcaklıklarda başladığını bulmak
6. Resmi tatil ve bayramların tüketime etkisini göstermek
7. (İleri aşama) Sıcaklık bilgisinin basit bir tüketim tahminine ne kadar katkı sağladığını ölçmek

## Araştırma Soruları

- Tüketim günün hangi saatlerinde en yüksek, hangi saatlerinde en düşük?
- Hafta içi ile hafta sonu arasında ne kadar fark var?
- Sıcaklık ile tüketim arasındaki ilişki doğrusal mı, yoksa hem soğukta hem sıcakta artan U şeklinde mi?
- Bayramlarda tüketim ne kadar düşüyor?

## Veri Kaynakları

| Veri | Kaynak | Dönem | Çözünürlük |
|---|---|---|---|
| Elektrik tüketimi (MWh) | EPİAŞ Şeffaflık Platformu, Gerçek Zamanlı Tüketim | Kasım 2023 – Ekim 2026 | Saatlik |
| Hava sıcaklığı (°C) | Open-Meteo geçmiş hava verisi | Kasım 2023 – Ekim 2026 | Saatlik |
| Bölge nüfusları | TÜİK ADNKS | 2025 | İl bazında |
| Resmi tatiller | `holidays` Python kütüphanesi | 2023 – 2026 | Günlük |

## Yöntem

1. **Veri toplama:** Tüketim verisi EPİAŞ'tan CSV olarak indirildi. Sıcaklık verisi `src/hava_durumu.py` ile Open-Meteo'dan çekiliyor.
2. **Temizleme:** Tarih-saat formatının düzeltilmesi, çakışan kayıtların silinmesi, eksik saatlerin kontrolü.
3. **Birleştirme:** Tüketim ve sıcaklık verilerinin tarih-saat üzerinden eşleştirilmesi.
4. **Sıcaklık endeksi:** Şehir sıcaklıklarının ağırlıklı ortalaması.
5. **Keşifsel veri analizi:** Saatlik, günlük ve mevsimsel grafikler.
6. **Sıcaklık etkisi:** Isıtma ve soğutma derece-gün (HDD/CDD) değişkenleri ile ilişkinin incelenmesi.
7. **Tahmin:** "Geçen hafta aynı gün", sadece takvim ve takvim + sıcaklık tahminlerinin son yıl üzerinde karşılaştırılması.

## Projeye Eklediğimiz Fikirler

- **Ya hava değişirse?** Havanın birkaç derece ısınması ya da soğuması tüketimi mevsim mevsim nasıl değiştirir?
- **Olağandışı günler:** Takvimde tatil görünmediği halde tüketimi beklenenden çok sapan günleri bulur. Arifeler, köprü günleri ve 31 Mart 2024 yerel seçimi bu listede kendiliğinden çıkıyor.
- **Sakin saat:** Seçilen mevsim ve gün için şebekenin en az yüklü olduğu saat aralığını önerir.

## Klasör Yapısı

```
elektrik-tuketim-tahmini/
├── veri/            tüketim csv dosyaları ve indirilen sicaklik.csv
├── src/
│   ├── veri_yukle.py    tüketim verisini okuma, birleştirme, temizleme
│   ├── hava_durumu.py   şehirlerin sıcaklık verisini çekme
│   ├── temizle.py       zaman sütunları, sıcaklık endeksi, eşik hesabı
│   ├── kesif.py         rekor günler, olağandışı günler, sakin saat
│   ├── sicaklik_karsilastir.py   İstanbul, düz ve ağırlıklı ortalama karşılaştırması
│   └── tahmin.py        tahmin ve "ya hava değişirse" hesabı
├── notebooks/
│   ├── analiz_tuketim.ipynb    saat, gün, mevsim, tatil, Ramazan ve olağandışı günler
│   ├── analiz_sicaklik.ipynb   sıcaklık-tüketim ilişkisi
│   └── analiz.ipynb            tahmin karşılaştırması ve sıcaklık senaryosu
├── arayuz.py        Streamlit arayüzü
├── grafikler/       kaydedilen grafik çıktıları
└── requirements.txt
```

## Kurulum

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Çalıştırma

```
python src/veri_yukle.py      (tüketim verisini kontrol eder, 26304 satır yazmalı)
python src/hava_durumu.py     (sıcaklık verisini bir kere indirir)
```

Sonra notebook'lar şu sırayla çalıştırılır: `analiz_tuketim`, `analiz_sicaklik`, `analiz`.

Arayüz:

```
python -m streamlit run arayuz.py
```

## Kullanılan Kütüphaneler

pandas, matplotlib, requests, holidays, scikit-learn, jupyter, streamlit

## İş Planı

| Aşama | İçerik | Hedef |
|---|---|---|
| 1 | Tüketim verisinin okunması ve temizlenmesi | Vize öncesi |
| 2 | Sıcaklık verisinin çekilmesi ve endeksin oluşturulması | Vize öncesi |
| 3 | İlk görselleştirmeler (tüketim-sıcaklık grafiği) | Vize öncesi |
| 4 | Detaylı analiz, tatil etkisi, HDD/CDD | Final öncesi |
| 5 | Basit tahmin modeli ve rapor | Final öncesi |

## Ekip

- Güldane Pınar Bulut
- Kardelen (soyad eklenecek)

## Kaynakça

- EPİAŞ Şeffaflık Platformu, Gerçek Zamanlı Tüketim. https://seffaflik.epias.com.tr
- Open-Meteo, Historical Weather API. https://open-meteo.com
- TÜİK, Adrese Dayalı Nüfus Kayıt Sistemi Sonuçları, 2025.
- Yüksel Haliloğlu, E. ve Tutu, B. E. (2018). Türkiye İçin Kısa Vadeli Elektrik Enerjisi Talep Tahmini. Journal of Yasar University, 13(51), 243-255. https://dergipark.org.tr/tr/download/article-file/531966
- Küçükbahar, D. (2008). Modeling Monthly Electricity Demand in Turkey for 1990-2006. Yüksek lisans tezi, ODTÜ. https://open.metu.edu.tr/bitstream/handle/11511/17529/index.pdf
- Ember. Solar and flexibility: key to Türkiye's rising cooling challenge. https://ember-energy.org/latest-insights/solar-and-flexibility-key-to-turkiyes-rising-cooling-challenge/supporting-materials