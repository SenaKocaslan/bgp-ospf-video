# GENEL ZAMAN GRAFİĞİ – her filtreyle çalışır (gecikme, sıra no, arayüz trafiği…)
# Arıza anlarını koşuların ${t} değişkeninden kendisi bulur, X eksenini arızanın çevresine ayarlar.
import math
import numpy as np
import matplotlib.pyplot as plt
from omnetpp.scave import results, chart, utils

props = chart.get_properties()
utils.preconfigure_plot(props)

df = results.get_vectors(props["filter"], include_attrs=True, include_runattrs=True, include_itervars=True)
if df.empty:
    raise chart.ChartScriptError("Filtre veri döndürmedi.")
df = utils.perform_vector_ops(df, props["vector_operations"])

# gecikme vektörlerini ms'ye çevir (diğerlerine dokunma)
for i, r in df.iterrows():
    if str(r['name']).startswith('endToEndDelay'):
        df.at[i, 'vecvalue'] = np.asarray(r['vecvalue']) * 1000

utils.add_legend_labels(df, props)
utils.sort_rows_by_legend(df, props)
utils.plot_vectors(df, props, sort=False)
utils.postconfigure_plot(props)

ax = plt.gca()
# ---- arıza anlarını işaretle (t itervar'ı olan koşularda) ----
arizalar = sorted({float(v) for v in df['t']}) if 't' in df.columns and df['t'].notna().any() else []
for t0 in arizalar:
    ax.axvline(t0, color='gray', linestyle='--', linewidth=0.8)
if arizalar:
    ax.text(arizalar[0], 1.01, ' arıza', color='gray', transform=ax.get_xaxis_transform(), fontsize=8)

# ---- X eksenini otomatik ayarla (⚙'da X min/max boşsa) ----
if not props.get("xaxis_min") and not props.get("xaxis_max") and arizalar:
    son_paket = 0
    for _, r in df.iterrows():
        t = np.asarray(r['vectime'], dtype=float)
        sonra = t[t > max(arizalar)]
        if len(sonra) > 1:
            k = np.diff(sonra).argmax()            # en büyük boşluğun sonu = toparlanma
            son_paket = max(son_paket, sonra[k + 1])
    ax.set_xlim(min(arizalar) - 20, max(son_paket, max(arizalar)) + 20)

# ---- gecikme grafiğiyse Y etiketini ms yap ----
if df['name'].astype(str).str.startswith('endToEndDelay').all() and not props.get("yaxis_title"):
    ax.set_ylabel('Uçtan uca gecikme [ms]')

utils.export_image_if_needed(props)
utils.export_data_if_needed(df, props)
