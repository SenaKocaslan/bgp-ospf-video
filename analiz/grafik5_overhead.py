import numpy as np
import matplotlib.pyplot as plt
from omnetpp.scave import results, chart, utils

props = chart.get_properties()
utils.preconfigure_plot(props)

df = results.get_vectors(props["filter"], include_attrs=True, include_runattrs=True, include_itervars=True)
if df.empty:
    raise chart.ChartScriptError("Filtre veri döndürmedi.")

# ---- Ayarlar ----
VERI_ESIK = 1000        # 1000 bayttan büyük paket = video/veri (1316 B); küçükler = kontrol mesajı
KUTU = 1.0              # 1 saniyelik dilimler
BASLA, BITIR = 0.0, 40.0
ARIZA = 20.0
# eBGP linklerinin arayüzleri (NED'e göre): bu linklerde OSPF çalışmıyor -> buradaki kontrol trafiği = BGP
EBGP = ['H3.ppp[2]', 'H4.ppp[2]', 'E1.ppp[0]', 'C2.ppp[0]']
ROUTER = ('H', 'E', 'C')

ad = {'S4a': 'S4a – OSPF node arızası (H2 çöker)', 'S3': 'S3 – eBGP link arızası (H3–E1 kopar)'}
kenarlar = np.arange(BASLA, BITIR + KUTU, KUTU)

fig = plt.gcf(); fig.clf()
senaryolar = [s for s in ['S4a', 'S3'] if s in set(df['experiment'])]
for k, s in enumerate(senaryolar):
    ax = fig.add_subplot(len(senaryolar), 1, k + 1)
    ospf = np.zeros(len(kenarlar) - 1); bgp = np.zeros(len(kenarlar) - 1)
    for _, r in df[df['experiment'] == s].iterrows():
        modul = r['module'].replace('SmallNetwork.', '').replace('.ppp.ppp', '').replace('].ppp', ']')
        if not modul.startswith(ROUTER):
            continue                                            # sadece router arayüzleri
        t = np.asarray(r['vectime'], dtype=float)
        b = np.asarray(r['vecvalue'], dtype=float)
        t = t[b < VERI_ESIK]                                    # sadece kontrol paketleri
        say, _ = np.histogram(t, bins=kenarlar)
        if any(modul.startswith(e) for e in EBGP):
            bgp += say
        else:
            ospf += say
    ax.step(kenarlar[:-1], ospf / KUTU, where='post', color='#4c9be8', label='OSPF')
    ax.step(kenarlar[:-1], bgp / KUTU, where='post', color='#d04040', label='BGP')
    ax.axvline(ARIZA, color='gray', linestyle='--', linewidth=1)
    ax.axvspan(0, 20, color='gray', alpha=0.08)
    ax.text(ARIZA + 0.4, ax.get_ylim()[1] * 0.85, 'arıza', color='gray', fontsize=8)
    ax.set_xlim(BASLA, BITIR)
    ax.set_ylabel('Kontrol paketi/s')
    ax.set_title(ad.get(s, s), fontsize=10)
    ax.legend(loc='upper right', fontsize=8)
    ax.grid(alpha=0.3)
ax.set_xlabel('Simülasyon zamanı [s]')
fig.suptitle('Protokol overhead – zaman (router arayüzlerinden gönderilen kontrol paketleri)')
fig.tight_layout()

utils.export_image_if_needed(props)
