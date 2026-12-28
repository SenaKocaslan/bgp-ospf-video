import numpy as np
import matplotlib.pyplot as plt
from omnetpp.scave import results, chart, utils

props = chart.get_properties()
utils.preconfigure_plot(props)

df = results.get_vectors(props["filter"], include_attrs=True, include_runattrs=True, include_itervars=True)
if df.empty:
    raise chart.ChartScriptError("Filtre veri döndürmedi.")

# ---- Ayarlar ----
VERI_ESIK = 1000                 # 1000 B'tan büyük = video/veri paketi; küçükler = kontrol mesajı
PENCERE = (40.0, 400.0)          # ağ oturduktan sonraki 360 s (2, 10, 20, 60, 120 s periyotlarının tam katı)
EBGP = ['H3.ppp[2]', 'H4.ppp[2]', 'E1.ppp[0]', 'C2.ppp[0]']   # bu linklerde OSPF yok -> trafik = BGP
setler = [('1s', 'düşük\n(Hello 1 / KA 2)'), ('10s', 'varsayılan\n(Hello 10 / KA 60)'), ('20s', 'yüksek\n(Hello 20 / KA 120)')]
sure = PENCERE[1] - PENCERE[0]

ospf_pk, bgp_pk, ospf_b, bgp_b = [], [], [], []
for h, _ in setler:
    op = bp = ob = bb = 0
    for _, r in df[df['hello'] == h].iterrows():
        modul = r['module'].replace('SmallNetwork.', '').replace('.ppp.ppp', '').replace('].ppp', ']')
        if not modul.startswith(('H', 'E', 'C')):
            continue
        t = np.asarray(r['vectime'], dtype=float); b = np.asarray(r['vecvalue'], dtype=float)
        sec = (b < VERI_ESIK) & (t >= PENCERE[0]) & (t < PENCERE[1])
        if any(modul.startswith(e) for e in EBGP):
            bp += sec.sum(); bb += b[sec].sum()
        else:
            op += sec.sum(); ob += b[sec].sum()
    ospf_pk.append(op / sure); bgp_pk.append(bp / sure)
    ospf_b.append(ob * 8 / sure); bgp_b.append(bb * 8 / sure)

x = np.arange(len(setler))
ax = plt.gca()
b1 = ax.bar(x, ospf_pk, 0.55, color='#4c9be8', label='OSPF')
b2 = ax.bar(x, bgp_pk, 0.55, bottom=ospf_pk, color='#d04040', label='BGP')
for i in range(len(setler)):
    top = ospf_pk[i] + bgp_pk[i]
    kbit = (ospf_b[i] + bgp_b[i]) / 1000
    ax.text(x[i], top * 1.02, f"{top:.2f} paket/s",
            ha='center', va='bottom', fontsize=9)
ax.set_xticks(x); ax.set_xticklabels([a for _, a in setler])
ax.set_ylabel('Kontrol paketi/s')
ax.set_title('S1, arızasız: protokol overhead')
ax.set_ylim(0, max(o + b for o, b in zip(ospf_pk, bgp_pk)) * 1.25)
ax.legend(loc='upper right', fontsize=9)
ax.grid(axis='y', alpha=0.3)

utils.export_image_if_needed(props)
