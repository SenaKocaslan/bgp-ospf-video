# Grafik Çizim Rehberi (sunumda canlı çizmek için)

Dosya: `proje/analiz.anf` · Girdiler: `results/*.vec`, `results/*.sca`
Script'ler: `~/omnet_ders/analiz/`

## Genel adımlar (her grafik için aynı)
1. `analiz.anf` → **Browse Data** → **Vectors** sekmesi
2. Sol baştaki **huni** simgesine tıkla (gelişmiş filtre) → filtreyi yapıştır → Enter
3. Satır sayısını kontrol et (aşağıda "beklenen")
4. **Ctrl+A** → sağ tık → **Plot using → Line Chart with Matplotlib**
5. Script gerekiyorsa: **{ }** → içeriğin tamamını sil → script dosyasını yapıştır → Ctrl+S
6. ⚙ → grafiğe ad ver → `analiz.anf`'te **Ctrl+S**

**Filtre sözdizimi notları**
- Senaryo adı: `runattr:experiment =~ "S4a"` (ya da `runattr:configname`; `config` diye alan YOK)
- Timer seti: kısa config'ler (S2a…S5b) = düşük set (iterasyon yok). Varsayılan/yüksek: `*_Uzun` config'leri + `itervar:hello =~ "10s"` / `"20s"`
- Arıza anı: kısa koşularda `itervar:t =~ "20"` (20, 20.4, 20.8, 21.2, 21.6); `_Uzun`'da `"100"` (100, 124, 148, 172, 196)
- Basit kutularla: experiment = `S4a`, result name = `endToEndDelay:vector`
- "Değil" için `!~` YOK → `NOT runattr:experiment =~ "S0"`

---

## Grafik 2 – Uçtan uca gecikme vs zaman
```
name =~ "endToEndDelay:vector" AND runattr:experiment =~ "S4a"
```
- Beklenen: **5 satır**
- Script: varsayılan script + ekler (aşağıda). Plot sekmesinde **X min 20, max 60**; Y boş (crop KULLANMA, Y ölçeği bozuluyor)
- `utils.postconfigure_plot(props)` ile `utils.export_image_if_needed(props)` arasına:
```python
import matplotlib.pyplot as plt
for t0 in [40, 41.3, 42.6, 43.9, 45.2]:
    plt.axvline(t0, color='gray', linestyle='--', linewidth=0.8)
plt.text(40.3, 9, 'arıza anları\n(H2 çöker)', color='gray')
plt.text(26, 6.4, 'ana yol', color='black')
plt.text(50, 12.2, 'yedek yol', color='black')
```
- Başka senaryo: `S4a` → `S3`, `S5a`… Başka timer: `S4a` → `S4a_Uzun` AND `itervar:hello =~ "10s"` (X: 90–250; BGP senaryolarında 90–600). Eksen ayarı: X 15–30, Y 50–140 ms

## Grafik 1 – Paket kaybı vs zaman
```
name =~ "endToEndDelay:vector" AND itervar:t =~ "20" AND (runattr:experiment =~ "S2a" OR runattr:experiment =~ "S4a" OR runattr:experiment =~ "S3")
```
- Beklenen: **3 satır**
- Script: `grafik1_kayip.py` (tamamını yapıştır). Dilim: `KUTU = 0.5` (keskin istersen 0.1)

## Grafik 3 – OSPF vs eBGP convergence (senaryo × timer, ort ± std)
```
name =~ "endToEndDelay:vector" AND NOT runattr:experiment =~ "S0"
```
- Beklenen: **105 satır**
- Script: `grafik3_convergence.py`

## Grafik 5 – Protokol overhead vs zaman (arıza çevresi)
```
name =~ "txPk:vector(packetBytes)" AND module =~ "*.ppp[*].ppp" AND itervar:t =~ "20" AND (runattr:experiment =~ "S4a" OR runattr:experiment =~ "S3")
```
- Beklenen: iki senaryodaki bütün PPP arayüzleri (birkaç düzine satır)
- Script: `grafik5_overhead.py`

## Grafik 5b – S1: arızasız overhead, timer setlerine göre
```
name =~ "txPk:vector(packetBytes)" AND module =~ "*.ppp[*].ppp" AND runattr:experiment =~ "S0"
```
- Beklenen: 3 koşunun PPP arayüzleri
- Script: `grafik5b_overhead_timer.py`

## Varsayılan "yol" grafiği (105 koşu üst üste, script'siz)
```
name =~ "endToEndDelay:vector" AND NOT runattr:experiment =~ "S0"
```
- Script değiştirmeden çiz: üç seviye = 5,96 ms ana yol / 12,74 ms yedek eBGP / 14,96 ms H3→H4 dolambaçlı yol


## ⭐ Genel zaman grafiği (sunumda canlı istek için)
Script: `grafik_genel.py` — her filtreyle çalışır. Arıza anlarını `${t}`'den bulup işaretler, X eksenini arızanın çevresine ayarlar (⚙'da X min/max boşsa), gecikmeyi ms'ye çevirir.
Hazırda tut; hoca isteyince sadece ⚙ → Input → filtrede senaryo/timer değiştir → Apply.
```
name =~ "endToEndDelay:vector" AND runattr:experiment =~ "S3_Uzun" AND itervar:hello =~ "20s"
```
| Kullan | Ne zaman |
|---|---|
| grafik_genel.py | herhangi bir senaryo/timer için zamana göre gecikme, sıra no, link trafiği |
| grafik1_kayip.py | kayıp yüzdesi–zaman |
| grafik3_convergence.py | senaryolar arası kesinti karşılaştırması |
| grafik5_overhead.py | kontrol trafiği–zaman |
| grafik5b_overhead_timer.py | timer setlerine göre arızasız overhead |

## Hoca "şunu çiz" derse hızlı tarifler
| İstek | Değiştir |
|---|---|
| Başka senaryo | `runattr:experiment =~ "S5b"` |
| Başka timer seti | senaryo adına `_Uzun` ekle + `itervar:hello =~ "10s"` |
| Tek bir tekrar | `AND itervar:t =~ "20.4"` (uzunlarda `"124"`) |
| Sadece toparlanma sonrası gecikme | X ekseni min/max |
| Sıra numarası (kayıp paketleri tek tek) | `name =~ "rcvdPkSeqNo:vector"` |
| Tek bir linkin trafiği | `name =~ "txPk:vector(packetBytes)" AND module =~ "*.H3.ppp[2].ppp"` (H3→E1 eBGP) |
| Ham değer tablosu | Browse Data'da satıra sağ tık → Show Output Vector View |

## Sonuçları baştan üretmek (terminal)
```bash
source ~/omnetpp-6.5.0/setenv; source ~/inet-4.7.0/setenv
cd ~/omnet_workspace/bgp_ospf_video
# 108 koşu, 4 paralel (~5 dk)
for c in S0 S2a S2b S3 S4a S4b S5a S5b S2a_Uzun S2b_Uzun S3_Uzun S4a_Uzun S4b_Uzun S5a_Uzun S5b_Uzun; do n=$(inet -u Cmdenv -n . -f omnetpp.ini -c $c -q numruns | awk '/Number of runs/{print $4}'); for r in $(seq 0 $((n-1))); do echo "$c $r"; done; done > runlist.txt
xargs -P 4 -n 2 sh -c 'inet -u Cmdenv -n . -f omnetpp.ini -c $0 -r $1 --cmdenv-express-mode=true > /dev/null 2>&1 || echo "HATA $0 $1"' < runlist.txt
python3 ~/omnet_ders/analiz/ozet.py results     # özet tablo + kosular.csv
```

## Grafik 4 – stall (donma)
- Chart: `stall` (script: `grafik4_stall.py`)
- Filtre: `type =~ vector AND name =~ "endToEndDelay:vector" AND runattr:experiment =~ "S*" AND NOT runattr:experiment =~ "S0"`
- `S*` koşulu, yanlışlıkla General/Video config'iyle yapılmış koşuları dışarıda bırakır (convergence grafiğinde de aynı).
