# GRAFİK 4 – Stall (video donma) süresi: senaryo × timer seti (5 tekrar, ort ± std)
# Donma tanımı (takım arkadaşının Olcum modülüyle aynı):
#   son sağlam paketten, kayıptan sonraki İLK ANAHTAR KAREYE kadar geçen süre; 0,3 s'den kısası sayılmaz (VLC tamponu).
# Test akışından model:
#   kayıp  = gönderim zamanlarında (vectime − gecikme) 1,5 × gönderim aralığından büyük boşluk
#   donma  = G + 0,5 s     G: son sağlam paketin gelişi → kayıp sonrası ilk paketin gelişi
#            0,5 s: anahtar kare beklemesinin beklenen değeri (GOP 1 s → 0…1 s, düzgün dağılım)
#   kayıp yoksa (yalnızca yol uzadıysa, ör. S2a) donma = 0
# Doğrulama: gerçek VLC koşusunda (S4a, düşük timer) alınan videodaki boşluk 3,93 s; model 3,6 s (3,1–4,1).
import numpy as np
import matplotlib.pyplot as plt
from omnetpp.scave import results, chart, utils

props = chart.get_properties()
utils.preconfigure_plot(props)

df = results.get_vectors(props["filter"], include_attrs=True, include_runattrs=True, include_itervars=True)
if df.empty:
    raise chart.ChartScriptError("Filtre veri döndürmedi.")

ESIK, GOP = 0.3, 1.0
def sim_sonu(e):
    if not e.endswith('_Uzun'): return 60.0
    return 210.0 if e.startswith('S2') else 640.0
def aralik(e):                                   # test akışının gönderim aralığı
    return 0.1 if (e.endswith('_Uzun') and not e.startswith('S2')) else 0.01

kayit, on_gecikme, sorunlu = [], {}, []
for _, r in df.iterrows():
    e = r['experiment']
    if not str(e).startswith('S') or e.startswith('S0'):
        continue
    t = np.asarray(r['vectime'], float); d = np.asarray(r['vecvalue'], float); gonder = t - d
    s = e.replace('_Uzun', '')
    h = r['hello'] if isinstance(r.get('hello'), str) else '1s'
    ft = float(r['t'])
    j = np.where((np.diff(gonder) > 1.5 * aralik(e)) & (gonder[:-1] > ft - 0.2))[0]   # kayıp boşlukları
    donma = 0.0
    for k in j:
        g = t[k + 1] - t[k]
        if g + GOP / 2 > ESIK:
            donma += g + GOP / 2
    if t[-1] < sim_sonu(e) - 2:                     # akış hiç geri gelmedi
        donma = np.nan; sorunlu.append(f"{s} {h} t={ft:g} (toparlanmadı)")
    i = np.searchsorted(t, ft)
    on_gecikme[(s, h, ft)] = np.median(d[(t > ft - 5) & (t < ft)]) if i > 0 else np.nan
    kayit.append([s, h, ft, donma])

normal = np.nanmin(list(on_gecikme.values()))
for k in kayit:                                    # arızadan ÖNCE yedek yolda olan koşu: ortalamaya katılmaz
    if on_gecikme[(k[0], k[1], k[2])] > normal + 0.001:
        sorunlu.append(f"{k[1]} t={k[2]:g}"); k[3] = np.nan

senaryolar = ['S2a', 'S2b', 'S4a', 'S4b', 'S5a', 'S3', 'S5b']
etiket = {'S2a': 'S2a\nOSPF link\n(H2–H3)', 'S2b': 'S2b\nOSPF link\n(C1–E3)', 'S4a': 'S4a\nOSPF node\n(H2)',
          'S4b': 'S4b\nOSPF node\n(C1)', 'S5a': 'S5a\neBGP node\n(H3)', 'S3': 'S3\neBGP link\n(H3–E1)', 'S5b': 'S5b\neBGP node\n(E1)'}
setler = [('1s', 'düşük'), ('10s', 'varsayılan'), ('20s', 'yüksek')]
renk = ['#4c9be8', '#3aa655', '#d04040']

x = np.arange(len(senaryolar)); w = 0.27
ax = plt.gca()
for jj, (h, ad) in enumerate(setler):
    ort, std = [], []
    for s in senaryolar:
        v = np.array([k[3] for k in kayit if k[0] == s and k[1] == h], float)
        v = v[~np.isnan(v)]
        ort.append(v.mean() if len(v) else np.nan); std.append(v.std(ddof=1) if len(v) > 1 else 0)
    ciz = [m if m > 0 else np.nan for m in ort]          # log eksende 0 çizilemez
    bars = ax.bar(x + (jj - 1) * w, ciz, w, yerr=[0 if m == 0 else sd for m, sd in zip(ort, std)],
                  capsize=3, label=ad, color=renk[jj])
    for b, m in zip(bars, ort):
        xc = b.get_x() + b.get_width() / 2
        if m == 0:
            ax.text(xc, 0.07, '0', ha='center', va='bottom', fontsize=8, color=renk[jj], fontweight='bold')
        elif not np.isnan(m):
            ax.text(xc, m * 1.15, f"{m:.1f}" if m < 10 else f"{m:.0f}", ha='center', va='bottom', fontsize=7, rotation=90)

ax.axhline(ESIK, color='gray', linestyle='--', linewidth=0.8)
ax.text(0.5, ESIK * 1.1, 'eşik 0,3 s', ha='center', fontsize=7, color='gray')
ax.set_yscale('log')
ax.set_ylim(0.05, 2000)
ax.set_xticks(x); ax.set_xticklabels([etiket[s] for s in senaryolar], fontsize=8)
ax.set_ylabel('Donma süresi [s]')
ax.set_title('Video donma süresi (stall)')
ax.axvline(4.5, color='gray', linestyle=':')
ax.legend(fontsize=8, loc='upper left')
ax.grid(axis='y', which='both', alpha=0.3)
if sorunlu:
    print("Ortalamaya katılmayan koşular:", ", ".join(sorted(set(sorunlu))))

utils.export_image_if_needed(props)
