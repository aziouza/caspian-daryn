# Caspian Daryn

Bu sürüm Flask ile çalışır. Statik GitHub Pages yalnızca önceki siteyi sunar. Yeni uygulama kök dizinde app.py kullanır ve eski statik yönetici panelini sunmaz.

## Yerel kurulum (Python 3.12, Linux)

    python -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    export DARYN_DATA="$HOME/.caspian-daryn"
    python -m flask --app app admin
    LOCAL_HTTP=1 python -m flask --app app run

http://127.0.0.1:5000 üzerinden admin ve belirlediğiniz parolayla giriş yapın. Aynı komut parolayı yeniler. Öğrenciler takma adla kayıt olur. Yeni giriş eski oturumu kapatır. Çerez süresi iki saattir. Dil değiştirme ana sayfaya döndürür. Her seferinde tek açık sınav desteklenir.

## İçerik

/admin/ sayfasından takvim, haber, belge, herkese açık sonuç ve sınav kaydı oluşturabilirsiniz. Takvim için tarih zorunlu. Metni tek dilde veya Kazakça|Rusça|İngilizce sırasıyla girin. Her soru ayrı satırda olmalı. Son sayı doğru seçeneğin 1 ile 3 arasındaki sıra numarasıdır.

    5 + 3 = ?;7;8;9;2
    9 − 4 = ?;5;6;7;1

Sınav düzenlendiğinde açık denemeler geçersiz olur. Önceki sonuçlar korunur. Başlangıçta üç örnek test vardır. Denemeler tekrarlanabilir. Belgeler katılımı gösterir ve resmî başarı belgesi değildir. Yönetici son 100 sonucu görür. Kişisel öğrenci verilerini halka açık bölümde paylaşmayın. Yalnızca denetlenmiş PDF yükleyin. Sunucu boyut ve başlık kontrolü yapar, virüs taraması yapmaz.

## Test

    pip install playwright
    python -m playwright install chromium
    python check.py

## Sunucu

Tek sunucuda kalıcı, web kökü dışında ve sadece hizmet hesabının erişebildiği DARYN_DATA dizinini kullanın. Yönetici hesabını ilk çalıştırmadan önce aynı dizinle oluşturun. LOCAL_HTTP değişkenini kaldırın. HTTPS ve gerçek istemci IP hız sınırı olan ters vekil arkasında çalıştırın.

    gunicorn --bind 127.0.0.1:8000 --workers 2 app:app

Vekil arkasında uygulamanın 5 dakikada 25 kimlik doğrulama isteği sınırı ortak IP üzerinden uygulanabilir. Üretim öncesi güvenilen vekil ayarlarını, yedeklemeyi, veri silme ve veli onayı süreçlerini yapılandırın. SQLite yedekleme API'siyle portal.db dosyasını yedekleyin. Gizli anahtarı repoya eklemeyin. Mevcut boş content.json yeni veritabanına bağlı değildir.

## Arşiv
ZIP paketinde static/archive.json bulunur. GitHub kopyasında arşivi oluşturmak için proje dizininde pip install lxml ve ardından python build_archive.py çalıştırın. Bu işlem iki kurumun açık metinlerini yeniden indirir ve yerel arşivi değiştirir. Arşiv asıl dilde ve salt okunurdur. Ek dosyalar ve medya dahil değildir. Kayıtlarda öğrenci adları bulunabilir. Herkese açık dağıtımdan önce kişisel verileri ve yeniden yayın izinlerini inceleyin.
