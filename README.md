# 🥩 Köfteci Yusuf Arena — Futsal Pro (%100 Dana Eti Garantili)

HaxBall Headless için otomatik 1v1–5v5 futsal sunucusu: kendi çizilmiş arena haritaları, canlı spiker, konfeti / havai fişek / top izi animasyonları, kalıcı istatistik + ELO, kazanan kalır sıra sistemi ve en ağır halısaha racon sistemi.

---

## 🚀 Başlatma

Bilgisayarda **Google Chrome, Chromium, Microsoft Edge, Brave veya Vivaldi**'den herhangi biri olması yeterli. Bot ne bulursa onu kullanır; biri açılmazsa sıradakini dener.

### 🪟 Windows
`start_server.bat` dosyasına çift tıklayın veya:
```cmd
python start_server.py
```
Token sayfası tarayıcıda otomatik açılır. "Ben robot değilim"i geçip tokeni terminale yapıştırın. Tokeni direkt de verebilirsiniz:
```cmd
python start_server.py thr1.XXXXXXXX
```
> ⚠️ Tokenler birkaç dakika içinde geçersiz olur. Aldıktan hemen sonra kullanın. Oda linki 45 saniye içinde gelmezse bot yeni token ister.

### 🐧 Linux / Termux / macOS
```bash
python3 start_server.py
```
Termux: `pkg install x11-repo && pkg install chromium`

### 🔧 Tarayıcıyı elle seçmek
```cmd
set CHROME_PATH=C:\Program Files\Google\Chrome\Application\chrome.exe
```

### 🌐 Manuel (konsol) yöntemi
[haxball.com/headless](https://www.haxball.com/headless) sayfasını açın, `bot_script.js` içindeki `BURAYA_ALDIĞINIZ_TOKENI_YAPIŞTIRIN` yerine tokeninizi yazın, F12 → Konsol'a tüm kodu yapıştırın.

---

## ⚙️ Ayarlar
`config.example.json` dosyasını `config.json` olarak kopyalayıp düzenleyin (oda adı, şifre, admin şifresi, skor/süre limiti, spiker/argo açık-kapalı, maksimum oyuncu).

İstatistikler ve kara liste `stats.json` dosyasında tutulur, sunucu yeniden açıldığında kaldığı yerden devam eder.

---

## 🌟 Özellikler

- 🏟️ **Köfteci Yusuf Arena haritaları (1v1–5v5)**: futsal ceza sahası yayları, penaltı noktaları, köşe yayları, takım renkli file dokulu kaleler, "KÖFTECİ YUSUF" / "HOŞGELDİN GÖT" LED reklam panoları, her boyut için diziliş (spawn) noktaları.
- 🎙️ **Canlı Spiker**: maç açılışı, uzun paslar, top kapmalar, çalımlar, tehlikeli ataklar, şutlar, kurtarışlar, direkler, kıl payı kaçanlar, beraberlik/geri dönüş/fark açılması anlatımı, son 1 dakika ve son 10 saniye uyarıları, uzatma, maç sonu. Sessiz anlarda topa sahip olma ve şut istatistiği yorumları.
- 🎆 **Animasyonlar**: golde ağların önünde takım renginde konfeti patlaması, top renk strobu, gol atana 👑→🔥→⚡→🐐 kutlaması, asist yapana 🎯, yiyen takıma 💀/🤡, kendi kalesine atana 💩. Hızlı şutlarda **kuyruklu top izi** ve **ateş rengine dönen top**. Maç sonunda **havai fişek gösterisi**, kazananlara 🏆 geçidi, MVP'ye ⭐.
- 💥 **Gerçek direk algılama**: top direkten döner ve gol olmazsa "DİREK!" anonsu (gol olursa iptal).
- 📊 **İstatistik + ELO**: gol, asist, kurtarış, kendi kalesine, galibiyet, seri, MVP, en sert şut (km/h), ELO puanı ve unvanlar (🌱 Çırak → 🐐 Yusuf Reis).
- 📋 **Maç özeti**: topa sahip olma yüzdesi, isabetli/toplam şut.
- 🔁 **Kazanan sahada kalır + adil sıra**: kaybeden takım sıranın sonuna geçer, izleyiciler sırayla girer. Maç ortasında gelen oyuncu eksik takımı tamamlar; harita büyütme maç arasında yapılır (maç bölünmez).
- 🏃 **Isınma modu**: tek oyuncu varken top koşturur, ikinci oyuncu gelince gerçek maç başlar.
- ⏳ **Altın gol uzatması**, 💤 **AFK koruması** (18 sn uyarı, 24 sn izleyiciye), 🔇 **flood koruması**.
- 🛡️ **Stabilite**: tüm olaylar hata yakalayıcıyla sarılı, tarayıcı çökerse otomatik yeniden başlatma, her çalıştırmada temiz tarayıcı profili.

---

## 🎮 Komutlar

| Komut | Açıklama |
|---|---|
| `!yardim` | Komut menüsü |
| `!stats [isim]` | İstatistik, unvan, ELO |
| `!top` | Gol kralları, en çok kazananlar, ELO liderleri |
| `!elo` | ELO puanın |
| `!skor` | Oynanan maçın skoru, topa sahip olma, şutlar |
| `!streak` | Galibiyet serisi |
| `!sira` | Sıradaki yerin |
| `!afk` | AFK aç / kapat |
| `!bb` | Vedalaşıp çık |
| `!admin <şifre>` | Admin ol |

**Admin:** `!harita <1-5>`, `!swap`, `!lock` / `!unlock` (otomatik takım dağıtımı), `!reset`, `!kick <id/isim>`, `!ban <id/isim>`, `!karaekle`, `!karasil`, `!mute`, `!unmute`, `!duyuru <mesaj>`, `!spiker [on/off]`, `!argo [on/off]`, `!kaydet`

---

## 🛠️ Geliştirici
Haritalar `tools/build_maps.py` ile üretilir (HaxBall sınırı: en fazla 255 vertex / 255 segment):
```bash
python tools/build_maps.py
```
Bu komut `scaled_maps.json` dosyasını ve `bot_script.js` içindeki `MAP_POOLS` satırını günceller.

## 📄 Lisans
MIT License. %100 Hakiki Dana Eti Garantili.
