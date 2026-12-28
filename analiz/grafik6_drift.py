# GRAFİK 6 – Real-time drift: simülasyon saati (t_sim) ile gerçek saat (t_wall)
# Veri: gerçek zamanlı Video koşusunun (VLC + S4a, düşük timer) Cmdenv durum satırları
#       (--cmdenv-status-frequency=1s) -> drift_video_S4a.csv
import numpy as np
import matplotlib.pyplot as plt
from omnetpp.scave import chart, utils

props = chart.get_properties()
utils.preconfigure_plot(props)

CSV = 'analiz/drift_video_S4a.csv'
v = np.genfromtxt(CSV, delimiter=',', names=True)
v = v[v['t_sim'] > 0]                   # t=0 satırı: sayaçlar başlamadan önce, atla
t, w = v['t_sim'], v['t_wall']
drift = (w - t) * 1000                    # ms; pozitif = simülasyon gerçek saatin GERİSİNDE
taban = np.median(drift)           # sabit başlangıç farkı (sayaçların başlama anı)
goreli = drift - taban

fig = plt.gcf(); fig.clf()
ax1 = fig.add_subplot(2, 1, 1)
ax1.plot(t, w, '.-', color='#4c9be8', label='gerçek saat')
ax1.plot([0, t.max()], [0, t.max()], '--', color='gray', label='ideal')
ax1.set_ylabel('Gerçek saat [s]')
ax1.set_title('S4a, gerçek video: simülasyon saati – gerçek saat', fontsize=10)
ax1.legend(fontsize=8); ax1.grid(alpha=0.3)

ax2 = fig.add_subplot(2, 1, 2)
ax2.plot(t, goreli, '.-', color='#d04040')
ax2.axhline(0, color='gray', linewidth=0.8)
ax2.axvline(20, color='gray', linestyle='--', linewidth=0.8)
ax2.text(20.5, ax2.get_ylim()[1] * 0.8 if ax2.get_ylim()[1] > 0 else 1, 'arıza', color='gray', fontsize=8)
i = np.argmax(np.abs(goreli))
ax2.annotate(f'maks. {goreli[i]:+.1f} ms', (t[i], goreli[i]),
             xytext=(10, 10), textcoords='offset points', fontsize=8)
ax2.set_xlabel('Simülasyon zamanı [s]')
ax2.set_ylabel('Drift [ms]')
ax2.grid(alpha=0.3)
fig.tight_layout()

utils.export_image_if_needed(props)
