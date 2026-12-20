# Diploma ve sertifika doğrulama — kurulum

1. Kurum tarafından onaylanmış ve kişisel veri saklamaya uygun Supabase projesi oluşturun. Gerçek öğrenci verisi yüklemeden önce kurumun veri yayımlama yetkisini, barındırma konumunu ve saklama politikasını doğrulayın. QR bağlantısını elinde tutan herkes ad, belge numarası, kurum, etkinlik, başarı ve tarih alanlarını okuyabilir; QR bağlantısı erişim anahtarıdır, kimlik doğrulaması değildir.
2. Supabase SQL Editor'de `certificates.sql` dosyasını tamamıyla **bir kez** çalıştırın. Migration yeni, bağımsız tablolar oluşturur; önce mevcut proje yedeğini alın.
3. Authentication > Users'dan kurumun yetkilendirdiği kullanıcıyı oluşturun. Açık kayıt özelliğini kapatın, güçlü benzersiz parola kullanın. Kullanıcının UUID'sini kopyalayın ve SQL Editor'de (örnek UUID'yi değiştirerek) çalıştırın:

   ```sql
   insert into certificate_private.admins(user_id) values ('00000000-0000-0000-0000-000000000000');
   ```

4. `certificates/config.js` içindeki `url` değerini proje URL'si (https://PROJECT.supabase.co), `key` değerini **publishable key** (veya eski anon key), `verificationUrl` değerini kesin yayın adresi olarak ayarlayın. Örn. `https://aziouza.github.io/caspian-daryn/verify/` veya, alan adı gerçekten yayında ise, `https://caspiandaryn.edu.kz/verify/`. Sonda / bulunsun. Service-role/secret key **asla** buraya yazılmaz. Site URL'si değişirse eski basılı QR'lar için eski adresi çalışır tutun.
5. GitHub Pages ana dalına değişiklikleri yayınlayın; HTTPS ile sitenin çalıştığını kontrol edin. `certificates/` sayfasında kullanıcıyla giriş yapın. Mevcut `admin/` içerik editörü ayrı kalır.
6. İlk önce sahte test kaydı oluşturun, QR PNG'yi telefonla okutun; PDF'yi açın ve belgeyi iptal ederek QR'ın iptal durumu gösterdiğini doğrulayın. Gerçek veriden önce aşağıdaki güvenlik testlerini çalıştırın. Supabase Auth ve API loglarını, kullanıcı izinlerini ve kota tüketimini izleyin. Proje erişimi verilmediği için canlı Supabase testi bu değişiklikle otomatik gerçekleşmez.

## Excel formatı

İlk sayfa, ilk satırda bu başlıkları taşımalıdır (sıra değişebilir):

| number | recipient | kind | issuer | purpose | achievement | issued_on |
|---|---|---|---|---|---|---|
| TEST-001 | Test Öğrenci (örnek) | diploma | Caspian Daryn | Test etkinliği | I орын | 2026-12-21 |

- `kind`: diploma veya certificate. `number` boşsa benzersiz numara otomatik oluşturulur; kendi numaranızı giriyorsanız Excel'de metin olarak biçimlendirerek baştaki sıfırları koruyun.
- Tarih ISO YYYY-MM-DD (veya standart 1900 tarih sistemindeki Excel seri tarihi) olarak girilir. Formül hücreleri kabul edilmez. .xlsx ve UTF-8 .csv, en fazla 1000 kayıt ve 10 MB. Eski .xls desteklenmez. İçe aktarmadan önce önizlemeyi kontrol edin.
- Her yükleme tek veritabanı isteğidir; numara çakışması ya da hatalı kayıt tüm ekleme işlemini geri alır.
- Her resmi belgeye sunucu rastgele UUID üretir. QR kod oluşturma ve A4 yatay PDF üretme tarayıcıda gerçekleşir, harici QR/PDF servisi yoktur. PDF standart yeni şablondur, kurumun mevcut tasarımına özel şablon yükleme özelliği henüz yoktur. QR PNG mevcut tasarıma elle eklenebilir.
- Belgeler değiştirilemez; yanlış kayıt iptal edilir ve yeni numarayla düzenlenir. İptal edilmiş belgelerin kişisel verileri kamuya gösterilmez. Fiziksel belgeyle doğrulama ekranındaki verileri karşılaştırın; QR başka bir belgeye kopyalanabilir.
- Yönetim oturumu sekme belleğindedir; yenilemede ve zaman aşımında yeniden giriş gerekir. Öğrenci bilgileri GitHub'a, localStorage'a veya dış scriptlere gönderilmez. İndirilen PDF ve PNG'leri kurumun güvenli depolama koşullarında tutun. Kimlik ve diğer hassas verileri eklemeyin.

## Canlı güvenlik kontrolü

SQL Editor'de `security-tests.sql` çalıştırın (test tamamen rollback olur). Ayrıca yönetici olmayan ayrı bir Auth hesabının yönetim paneline erişemediğini, anonim API'nin listeleme/ekleme/güncelleme yapamadığını ve yalnızca doğru UUID ile RPC sonucu geldiğini doğrulayın. Kamu RPC'si için trafik/rate limit izleme kurun; yüksek hacim varsa kurumun onaylı sunucu/Edge Function üzerinden ek hız sınırlaması uygulayın. JWT süre aşımı ve kullanıcı izinlerini izleyin. Supabase Auth/RLS: https://supabase.com/docs/guides/database/postgres/row-level-security

## Geliştirici testleri

- `node tests/certificates-unit.cjs` — doğrulama, CSV, API yanıtı ve QR matrisi.
- `pip install playwright openpyxl pymupdf && python -m playwright install chromium`
- `python -m http.server 8765` ardından başka terminalde `python tests/certificates.py http://127.0.0.1:8765/` — sahte HTTP sunucusuyla tarayıcı akışı. Kurulu başka Chromium kullanmak için CHROMIUM_PATH ayarlanabilir.
- `python tests/pages.py http://127.0.0.1:8765/` — mevcut site regresyon testi (Chromium gerekli).
