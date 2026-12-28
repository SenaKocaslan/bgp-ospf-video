import math
import numpy as np
import matplotlib.pyplot as plt
from omnetpp.scave import results, chart, utils

props = chart.get_properties()
utils.preconfigure_plot(props)

df = results.get_vectors(props["filter"], include_attrs=True, include_runattrs=True, include_itervars=True)
if df.empty:
    raise chart.ChartScriptError("Filtre veri döndürmedi.")

# ---- Her koşu için kesinti (convergence) süresini hesapla ----
# Kısa koşular (S2a…S5b): düşük timer, 60 s.  *_Uzun: varsayılan/yüksek timer, 640 s (S2'lerde 210 s).
def sim_sonu(e):
    if not e.endswith('_Uzun'): return 60.0
    return 210.0 if e.startswith('S2') else 640.0
kayit, sorunlu = [], []
on_gecikme = {}
for _, r in df.iterrows():
    t = np.asarray(r['vectime'], dtype=float); d = np.asarray(r['vecvalue'], dtype=float)
    e = r['experiment']; s = e.replace('_Uzun', '')
    h = r['hello'] if isinstance(r.get('hello'), str) else '1s'   # kısa koşularda iterasyon yok = düşük set
    ft = float(r['t'])                                  # arıza anı
    toparlandi = t[-1] > sim_sonu(e) - 2                # son paket simülasyon sonuna yakınsa toparlanmış
    i = np.searchsorted(t, ft)
    kesinti = np.diff(t[i-1:]).max() if toparlandi else np.nan
    on_gecikme[(s, h, ft)] = np.median(d[(t > ft - 5) & (t < ft)]) if i > 0 else np.nan
    kayit.append([s, h, kesinti, ft])
# Arızadan ÖNCE zaten yedek yolda olan koşu (açılış sınırlılığı) ortalamaya katılmaz
normal = np.nanmin(list(on_gecikme.values()))
for k in kayit:
    if on_gecikme[(k[0], k[1], k[3])] > normal + 0.001:
        sorunlu.append(f"{k[0]}/{k[1]}/t={k[3]:g}"); k[2] = np.nan
    elif np.isnan(k[2]):
        sorunlu.append(f"{k[0]}/{k[1]}/t={k[3]:g} (toparlanmadı)")
kayit = [tuple(k[:3]) for k in kayit]

# ---- Senaryo × timer seti için ortalama ve standart sapma ----
senaryolar = ['S2a', 'S2b', 'S4a', 'S4b', 'S5a', 'S3', 'S5b']
etiket = {'S2a': 'S2a\nOSPF link\n(H2–H3)', 'S2b': 'S2b\nOSPF link\n(C1–E3)', 'S4a': 'S4a\nOSPF node\n(H2)',
          'S4b': 'S4b\nOSPF node\n(C1)', 'S5a': 'S5a\neBGP node\n(H3)', 'S3': 'S3\neBGP link\n(H3–E1)', 'S5b': 'S5b\neBGP node\n(E1)'}
setler = [('1s', 'düşük'), ('10s', 'varsayılan'), ('20s', 'yüksek')]
renk = ['#4c9be8', '#3aa655', '#d04040']

x = np.arange(len(senaryolar)); w = 0.27
ax = plt.gca()                      # IDE grafik başına tek figür izin veriyor; mevcut olanı kullan
for j, (h, ad) in enumerate(setler):
    ort, std = [], []
    for s in senaryolar:
        v = np.array([k for (e, hh, k) in kayit if e == s and hh == h], dtype=float)
        v = v[~np.isnan(v)]
        ort.append(v.mean()); std.append(v.std(ddof=1) if len(v) > 1 else 0)
    bars = ax.bar(x + (j - 1) * w, ort, w, yerr=std, capsize=3, label=ad, color=renk[j])
    for b, m in zip(bars, ort):
        ax.text(b.get_x() + b.get_width() / 2, m * 1.15, f"{m:.2f}" if m < 10 else f"{m:.0f}",
                ha='center', va='bottom', fontsize=7, rotation=90)

ax.set_yscale('log')
ax.set_ylim(0.005, 2000)
ax.set_xticks(x); ax.set_xticklabels([etiket[s] for s in senaryolar], fontsize=8)
ax.set_ylabel('Convergence süresi [s]')
ax.set_title('OSPF vs eBGP convergence')
ax.axvline(4.5, color='gray', linestyle=':')
ax.text(2, 900, 'OSPF tespit eder', ha='center', color='gray')
ax.text(5.5, 900, 'BGP tespit eder', ha='center', color='gray')
ax.legend(fontsize=8, loc='upper left')
ax.grid(axis='y', which='both', alpha=0.3)

# ortalamaya katılmayan koşular (arızadan önce yedek yolda) grafikte yazılmaz, raporda açıklanır: print ile konsola
if sorunlu:
    print("Ortalamaya katılmayan koşular:", ", ".join(sorunlu))

utils.export_image_if_needed(props)
