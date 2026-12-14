# BankTech · Kampanya analizi

Bu arayüz, bankanın pazarlama ekibine bir kampanya teklifini kabul etme olasılığına göre arama listesi hazırlamada yardımcı olur. Sonuçlar model tahminidir. Uygulama müşterileri aramaz.

## Çalıştırma

1. Proje kökünde Python ortamını kurun ve proje bağımlılıklarını yükleyin. Mevcut ortam hazırsa bu adımı geçin.
2. Kendi oluşturduğunuz `models/final_model.joblib` dosyasını kullanın. Bu dosya yoksa ve 7. ve 8. hafta özetleriyle ham veri hazırsa proje kökünde `python notebooks/build_model_kaydi.py` çalıştırın. Bu komut modeli eğitir ve 9. hafta çıktılarını yazar. Güvenmediğiniz model dosyalarını açmayın.
3. Windows'ta proje kökündeki `.venv` ortamıyla çalıştırmak için `BankTech.cmd` dosyasını açın. Diğer sistemlerde proje ortamından `python BankTech-Final/baslat.py` çalıştırın.
4. Tarayıcı otomatik açılmazsa terminalde yazan yerel adresi açın. Kapatmak için terminalde Ctrl+C kullanın.

Yalnızca bu bilgisayarda çalışan bir sunum uygulamasıdır. İnternete açmayın. Örneklerde anonimleştirilmiş proje verisini kullanın.

## Kullanım

- **Genel Bakış** ekranından oturumdaki analizlere ve rapor özetine ulaşın.
- **Müşteri Analizi** ekranında bir profil seçin veya bilgileri girip analiz edin. Bir alanın değiştirilmesiyle gözlenen fark, modelin verdiği puandaki değişimi gösterir. Nedensellik göstermez.
- **Toplu Analiz** ekranında 200 kişilik örneği deneyin veya şablona göre hazırlanmış bir CSV yükleyin. Kayıt numarası giriş sırasını gösterir. Seçili grup tabloya, plana ve dışa aktarıma uygulanır. Beklenen kabul sayısı, seçilen müşterilerin tahmini olasılıklarının toplamıdır. Rastgele seçim için aynı grubun ortalama olasılığı ile aranacak kişi sayısı çarpılır.
- **Model Performansı** ekranında kayıtlı test sonuçlarını inceleyin. Yeni analizler bu değerleri değiştirmez.

## Veri kaynakları

Yerel uygulama `src/predict_service.py` üzerinden puanlama yapar. Örnekler `data/raw/bank-full.csv` test bölümünden alınır. Test sonuçları `reports/haftalik/hafta8_ozet.json`, karşılaştırmalar 5. hafta özeti ve grafikler `reports/figures` altından okunur. Modelin kayıtlı ayarları veya karar eşiği raporla çelişirse rapor gösterilmez. Aynı ayarlarda bile kütüphane sürümü ve çalışma ortamına bağlı küçük farklar olabilir. Raporu ve modeli aynı çalıştırmadan alın.

Yazı tipinin lisansı [OFL.txt](ui/OFL.txt) dosyasındadır.
