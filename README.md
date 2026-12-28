# Küçük topoloji: OSPF + eBGP ağında video ve arıza senaryoları

BIL4045 Ağ Benzetimi projesinin küçük topoloji kısmı. Ağ OMNeT++ 6.5.0 ve INET 4.7.0 ile kuruldu.
8 router ve 2 otonom sistem var. Video, Linux'taki iki sanal ağ kartı (TAP) üzerinden VLC ile simülasyona girip çıkıyor.

## Topoloji

| Router | Şehir | Otonom sistem | Görevi |
|---|---|---|---|
| H1 | İstanbul | AS 65001 | Kaynağın bağlı olduğu router |
| H2 | Atina | AS 65001 | Ana yoldaki iç router |
| H3 | Marsilya | AS 65001 | Sınır router'ı, ana eBGP hattı |
| H4 | Lizbon | AS 65001 | Sınır router'ı, yedek eBGP hattı |
| E1 | Mumbai | AS 65002 | Sınır router'ı, ana eBGP hattı |
| C1 | Haydarabad | AS 65002 | Merkez router |
| C2 | Chennai | AS 65002 | Merkez ve yedek sınır router'ı |
| E3 | Delhi | AS 65002 | İzleyicinin bağlı olduğu router |

Ana yol: source, H1, H2, H3, E1, C1, E3, sink. Normal gecikme yaklaşık 70 ms.
Router'lar arası hatlar PPP, kaynak ve izleyici tarafı Ethernet. Bütün hatlar 100 Mb/s.

## Gerekenler

- Linux (Ubuntu 22.04 ile denendi)
- OMNeT++ 6.5.0
- INET 4.7.0. Gerçek video için INET'te **Network Emulation Support** özelliği açık olmalı:
  IDE'de INET projesine sağ tık, Properties, OMNeT++, Project Features, `Network emulation support` işaretle, sonra INET'i yeniden derle.
- VLC: `sudo apt install vlc`
- Grafikler için ek bir şey gerekmez, OMNeT++'ın kendi Python ortamı yeterli.

## 1. Projeyi IDE'ye almak

1. Zip'i açın.
2. IDE'de File, Import, General, Existing Projects into Workspace, açtığınız `bgp_ospf_video` klasörünü seçin.
3. Proje INET'e bağlı. INET sizin çalışma alanınızda farklı bir adla duruyorsa projeye sağ tık, Properties, Project References'tan INET'i işaretleyin.
4. Projeye sağ tık, Build Project.

## 2. Senaryoları çalıştırmak

`omnetpp.ini` içindeki config'ler:

| Config | Ne yapıyor | Koşu sayısı |
|---|---|---|
| S0 | Arıza yok, üç timer kümesi | 3 |
| S2a | H2-H3 iç hattı kopuyor | 5 |
| S2b | C1-E3 iç hattı kopuyor | 5 |
| S3 | H3-E1 eBGP hattı kopuyor | 5 |
| S4a | H2 çöküyor | 5 |
| S4b | C1 çöküyor | 5 |
| S5a | H3 çöküyor | 5 |
| S5b | E1 çöküyor | 5 |
| S2a_Uzun … S5b_Uzun | Aynı arızalar, varsayılan ve yüksek timer kümeleriyle | her biri 10 |
| Video | S4a'nın gerçek videolu hali, gerçek zamanlı çalışır | 1 |

- Kısa config'lerde düşük timer kullanılıyor ve arıza 20. saniyede oluyor. Her koşuda arıza anı 0,4 s kayıyor: 20,0 / 20,4 / 20,8 / 21,2 / 21,6 s.
- `_Uzun` config'lerde arıza 100-196 s arasında, simülasyon 640 s sürüyor.
- `UzunOrtak` tek başına çalıştırılmaz, uzun config'lerin ortak ayarlarını tutar.
- `General`'ı da tek başına çalıştırmayın, arıza içermez.

IDE'den tek bir koşu: `omnetpp.ini`'ye sağ tık, Run As, OMNeT++ Simulation, config ve run numarasını seçin. Qtenv ile ağı ve paketleri görerek izleyebilirsiniz.

Bütün koşular terminalden, yaklaşık 2 dakika:

```bash
source ~/omnetpp-6.5.0/setenv
source <INET klasörü>/setenv
cd bgp_ospf_video
for c in S0 S2a S2b S3 S4a S4b S5a S5b S2a_Uzun S2b_Uzun S3_Uzun S4a_Uzun S4b_Uzun S5a_Uzun S5b_Uzun; do
  inet -u Cmdenv -n . -f omnetpp.ini -c $c --cmdenv-express-mode=true
done
```

Sonuçlar `results/` klasörüne yazılır. Toplam 108 koşu, yaklaşık 300 MB.

## 3. Gerçek videoyu çalıştırmak

TAP kartları bir kez oluşturulur, bilgisayar yeniden başlayınca silinir:

```bash
sudo ip tuntap add mode tap dev tapa user $USER
sudo ip tuntap add mode tap dev tapb user $USER
sudo ip addr add 192.168.2.20/24 dev tapa
sudo ip addr add 192.168.3.20/24 dev tapb
sudo ip link set tapa up
sudo ip link set tapb up
```

Çalıştırma sırası:

1. Terminalde proje klasöründe: `bash video_vlc.sh`. İzleyen VLC penceresi açılır, siyah bekler.
2. IDE'de Run Configurations, config adı `Video`, run 0, arayüz `Cmdenv`. Run.
3. Simülasyon 8. saniyeye gelince script gönderen VLC'yi kendisi açar. İki pencerede gönderilen ve alınan video yan yana görünür.
4. 20. saniyede H2 çöker, alınan video yaklaşık 4 saniye donar. Komşular arızayı 23,1. saniyede fark eder ve yol Lizbon üzerinden kurulur.
5. Terminalde simülasyonun önemli olayları da akar: arıza, OSPF komşuluklarının düşmesi, rota değişimi, BGP mesajları. Tam log `results/video_log.txt` dosyasındadır.
6. Simülasyon 60 saniyede biter, VLC'ler kendiliğinden kapanır. Erken bitirmek için Ctrl+C.

Video için Qtenv yerine Cmdenv kullanın. Grafik arayüz gerçek zamanı yakalayamıyor, video takılıyor.

## 4. Grafikler

`analiz.anf` dosyasını IDE'de açın, alttaki Charts sekmesinden bir grafiğe çift tıklayın. Grafikler `results/` klasöründeki sonuçları okur, yani önce 2. adımdaki koşular yapılmalı.

| Grafik | İçerik |
|---|---|
| package lost | Düşük timer'da zamana göre paket kaybı |
| e2e delay | Uçtan uca gecikme, arızadan önce ve sonra |
| OSPF eBGP convergence | Senaryo ve timer kümesine göre toparlanma süresi |
| stall | Video donma süresi |
| overhead | S4a'da OSPF ve BGP kontrol trafiği |
| arızasız overhead | S0'da timer kümesine göre kontrol trafiği |
| real-time drift | Gerçek video deneyinde simülasyon saati ile gerçek saatin farkı |

Filtrelerin açıklaması ve grafiği sıfırdan çizme adımları `analiz/GRAFIK_REHBERI.md` dosyasında. `analiz/` klasöründeki `.py` dosyaları grafiklerin içine gömülü script'lerin kopyaları. `ozet.py` bütün koşuların kesinti, kayıp ve gecikme özetini terminale yazar:

```bash
python3 analiz/ozet.py results
```

## Dosyalar

| Dosya | İçerik |
|---|---|
| `kücüktopoloji.ned` | Ağın çizimi: router'lar, hatlar, gecikmeler |
| `omnetpp.ini` | Bütün senaryolar, timer kümeleri, video ayarları |
| `IPv4Config.xml` | IP adresleri ve router'ların loopback adresleri |
| `OSPFConfig.xml` | OSPF alanı, arayüzler ve maliyetler |
| `BGPConfig.xml` | Otonom sistemler ve eBGP komşulukları |
| `analiz.anf` | 7 OMNeT++ grafiği |
| `analiz/` | Grafik script'leri, özet script'i, drift verisi, grafik rehberi |
| `video_vlc.sh` | VLC'leri açar, simülasyon logunu süzerek gösterir |
| `video/test.mp4` | Test videosu, H.264, saniyede bir anahtar kare |
