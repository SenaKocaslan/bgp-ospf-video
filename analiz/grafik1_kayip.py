import numpy as np
import matplotlib.pyplot as plt
from omnetpp.scave import results, chart, utils

props = chart.get_properties()
utils.preconfigure_plot(props)

df = results.get_vectors(props["filter"], include_attrs=True, include_runattrs=True, include_itervars=True)
if df.empty:
    raise chart.ChartScriptError("Filtre veri döndürmedi.")

# ---- Ayarlar ----
GONDERIM_ARALIGI = 0.010        # kaynak her 10 ms'de 1 paket gönderiyor (ini: sendInterval)
KUTU = 0.5                       # kaybı 0,5 s'lik dilimlerde hesapla
BASLA, BITIR = 8.0, 40.0         # trafik 8 s'de başlıyor; 40 s'ye kadar göster
ARIZA = 20.0                     # bu grafikteki koşuların arıza anı

ad = {'S2a': 'S2a – OSPF link (H2–H3 kopar)', 'S4a': 'S4a – OSPF node (H2 çöker)',
      'S3': 'S3 – eBGP link (H3–E1 kopar)'}
renk = {'S2a': '#4c9be8', 'S4a': '#3aa655', 'S3': '#d04040'}

ax = plt.gca()
kenarlar = np.arange(BASLA, BITIR + KUTU, KUTU)
beklenen = KUTU / GONDERIM_ARALIGI                        # bir dilimde gelmesi gereken paket: 50
for _, r in df.sort_values('experiment').iterrows():
    t = np.asarray(r['vectime'], dtype=float) - np.asarray(r['vecvalue'], dtype=float)   # gönderim anı = varış − gecikme (≈70 ms kaymayı giderir)
    gelen, _ = np.histogram(t, bins=kenarlar)              # her dilimde kaç paket geldi
    kayip = 100 * (1 - gelen / beklenen)                   # kayıp yüzdesi
    kayip = np.clip(kayip, 0, 100)
    e = r['experiment']
    ax.step(kenarlar[:-1], kayip, where='post', color=renk.get(e), linewidth=1.6,
            label=ad.get(e, e))

ax.axvline(ARIZA, color='gray', linestyle='--', linewidth=1)
ax.text(ARIZA + 0.3, 103, 'arıza', color='gray', va='bottom')
ax.set_xlim(BASLA, BITIR)
ax.set_ylim(-3, 112)
ax.set_xlabel('Simülasyon zamanı [s]')
ax.set_ylabel('Paket kaybı [%]')
ax.set_title('Düşük timer: paket kaybı')
ax.legend(loc='upper right', fontsize=8)
ax.grid(alpha=0.3)

utils.export_image_if_needed(props)
