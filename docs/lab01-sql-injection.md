# LAB-01 — SQL Injection (login)

> faturam-lab üzerinde LAB-01'i yaparken tuttuğum notlar. `/login` · WSTG-INPV-05 · Kritik

SQL injection, saldırganın web yazılımı üzerinden veritabanı sorgusu çalıştırabilmesidir. Kendi kurduğum labda bu bulguyu en basit haliyle raporlamaya çalışıyorum.

![Kaynak kod](img/lab01-1-kaynak-kod.png)

Kaynak kodu satır satır okursak, `/login` adresinin hem GET hem POST kabul ettiğini görüyoruz. Kullanıcı sayfaya ilk girdiğinde (GET) boş giriş formu basılıyor. Asıl önemli kısım burada:

```python
email = request.form.get("email", "")
password = request.form.get("password", "")
```

POST geldiyse formdaki email ve password kutularının içeriği okunuyor. Buraya ne yazılacağını sunucu bilemez.

```python
query = f"SELECT * FROM users WHERE email='{email}' AND password='{password}'"
```

İşte bu satır, SQL injection zafiyetinin kalbi. Sorgu f-string ile kuruluyor; email ve password yerine kullanıcının yazdığı metin olduğu gibi yapıştırılıyor. Bunu Burp ile test ediyorum.

![Tek tırnak ile hata](img/lab01-2-tek-tirnak-hata.png)

Tek tırnak gönderdim; sunucu 500 döndü ve çalıştırdığı SQL sorgusunu ekrana bastı. Bu hem enjeksiyonu kanıtladı hem de sorgunun yapısını bana gösterdi. Şimdi payload'lar ile admin girişi deniyorum.

![Admin bypass isteği](img/lab01-3-admin-bypass.png)

`admin@corp.test'--+` payload'ı ile bir token dönüyor (302 + Set-Cookie). Payload'ı açıklarsam: tek tırnak e-postayı kapatır, `--` yorumu başlatır, `+` ise bir boşluk olur. Sorgu şuna dönüşür:

```sql
SELECT * FROM users WHERE email='admin@corp.test'-- ' AND password='x'
```

`--`'den sonrası (parola kontrolü dahil) yok sayılır.

Aynı payload'ı tarayıcıdaki giriş formuna da yazdım:

![Giriş formunda payload](img/lab01-4-giris-denemesi.png)

Ve panelde "Sistem Yöneticisi" olarak, rol `admin` ve kredi `999` ile karşılandım. Yani parolayı hiç bilmeden admin oldum.

![Admin paneli](img/lab01-5-admin-panel.png)

Aynı sonuca farklı payload'larla da ulaşılabilir. Mail adresini bilmeme gerek kalmadan `' OR 1=1-- ` ile, 1=1 her satır için doğru olduğundan doğrudan içeri girerim. Ya da `' OR role='admin'-- ` ile sadece rolü admin olan satırları döndürüp admin olurum.

## PoC

![PoC kodu](img/lab01-6-poc-kod.png)

PoC (Proof of Concept), açığın gerçekten var olduğunu göstermenin yolu. Açığı otomatik sömüren bir script, rapor için iyi bir kanıttır.

- Hedef adresi dışarıdan verebiliyoruz; verilmezse `localhost` varsayılıyor.
- Injection payload'ını giriyoruz.
- `requests.post` ile formu POST olarak gönderiyoruz; `data=payload` form alanlarını dolduruyor.
- Başarı ölçütünü kontrol edip, dönen token ile admin olarak giriş yaptığımızı doğruluyoruz.

![PoC çıktısı](img/lab01-7-poc-cikti.png)

Çıktıda `role: admin` ve `credits: 999` görünüyor; yani parolayı hiç bilmeden admin olduğum kodla kanıtlanmış oluyor.

## Nasıl düzeltilir

`fixed` dalında sorguyu parametreli hale getirdim: sabit sorguya `?` koydum, `email` ve `password`'ü ayrı bir liste olarak gönderdim. Böylece girdi her zaman veri olarak işleniyor, komut olarak çalışmıyor. Ayrıca hata mesajının sorguyu ekrana basmasını kaldırdım.
