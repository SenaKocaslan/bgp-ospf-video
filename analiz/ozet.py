#!/usr/bin/env python3
"""Sonuç özeti: her koşu için kesinti, kayıp, gecikme, jitter; senaryo×timer için ortalama±std.
Kullanım: python3 ozet.py <results klasörü>"""
import csv, sys, subprocess, glob, re, os, statistics as st, tempfile
csv.field_size_limit(sys.maxsize)
RES = sys.argv[1]
SET = {'1s': 'düşük', '10s': 'varsayılan', '20s': 'yüksek'}
SEND_START = 8.0
tmp = tempfile.mktemp(suffix='.csv')
rows_out = []
for f in sorted(glob.glob(os.path.join(RES, 'S*.vec'))):
    base = os.path.basename(f)[:-4]
    cfg = base.split('-')[0]
    mh = re.search(r'hello=(\w+)', base); hello = mh.group(1) if mh else '1s'   # kısa koşular: düşük set
    PERIOD = 0.1 if (cfg.endswith('_Uzun') and not cfg.startswith('S2')) else 0.01
    cfg = cfg.replace('_Uzun', '')
    m = re.search(r't=([\d.]+)', base); ft = float(m.group(1)) if m else None
    subprocess.run(['opp_scavetool', 'export', '-f', 'module=~*sink.app[0] AND name=~endToEndDelay:vector',
                    '-F', 'CSV-R', '-o', tmp, f], capture_output=True)
    v = [r for r in csv.DictReader(open(tmp)) if r['type'] == 'vector']
    sca = f[:-4] + '.sca'
    simend = float(re.search(r'sim-time-limit\s+(\S+?)s', open(sca, errors='ignore').read()).group(1)) if os.path.exists(sca) and re.search(r'sim-time-limit\s+(\S+?)s', open(sca, errors='ignore').read()) else 60.0
    t = list(map(float, v[0]['vectime'].split())) if v and v[0]['vectime'].strip() else []
    d = list(map(float, v[0]['vecvalue'].split())) if t else []
    basla = t[0] if t else SEND_START                 # kayıp, ağ oturup ilk paket geldikten sonra sayılır (açılış kaybı hariç)
    sent = int(round((simend - basla) / PERIOD)) + 1
    ref = ft if ft else 20.0
    pre = [x for tt, x in zip(t, d) if ref - 10 < tt < ref]
    post = [x for tt, x in zip(t, d) if tt > simend - 10]
    gaps = [(t[i+1] - t[i], t[i]) for i in range(len(t) - 1) if t[i] >= ref - PERIOD]
    gap = max(gaps) if gaps else (0, 0)
    last = t[-1] if t else 0
    recovered = bool(post) or ft is None
    outage = gap[0] if recovered else (simend - ref)
    jit = lambda xs: st.mean(abs(xs[i+1]-xs[i]) for i in range(len(xs)-1))*1000 if len(xs) > 2 else float('nan')
    onpath = pre and abs(st.mean(pre)*1000 - 69.66) < 0.1
    rows_out.append(dict(senaryo=cfg, timer=SET.get(hello, hello), ariza_t=ft if ft else '',
        kayip=sent - len(t), kayip_orani=round(100*(sent-len(t))/sent, 2),
        kesinti_s=round(outage, 3) if ft else 0, toparlandi='evet' if recovered else 'HAYIR',
        delay_once_ms=round(st.mean(pre)*1000, 2) if pre else '', delay_sonra_ms=round(st.mean(post)*1000, 2) if post else '',
        jitter_once_ms=round(jit(pre), 4) if pre else '', ana_yolda='evet' if onpath else 'HAYIR'))
os.remove(tmp)
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'kosular.csv')
with open(out, 'w', newline='') as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows_out[0].keys())); w.writeheader(); w.writerows(rows_out)
order = ['S0', 'S2a', 'S2b', 'S3', 'S4a', 'S4b', 'S5a', 'S5b']; tord = ['düşük', 'varsayılan', 'yüksek']
print('| Senaryo | Timer | Kesinti (s) ort ± std [min–maks] | Kayıp (paket) ort | Delay önce → sonra (ms) | Sorun |')
print('|---|---|---|---|---|---|')
for s in order:
    for tm in tord:
        g = [r for r in rows_out if r['senaryo'] == s and r['timer'] == tm]
        if not g: continue
        iyi = [r for r in g if r['ana_yolda'] == 'evet' or s == 'S0'] or g   # arızadan önce yedek yolda olan koşu ortalamaya katılmaz
        k = [r['kesinti_s'] for r in iyi]
        sd = st.stdev(k) if len(k) > 1 else 0
        bad = [str(r['ariza_t']) + (' toparlanmadı' if r['toparlandi'] == 'HAYIR' else '') + (' arızadan önce yedek yolda (katılmadı)' if r['ana_yolda'] == 'HAYIR' else '')
               for r in g if s != 'S0' and (r['toparlandi'] == 'HAYIR' or r['ana_yolda'] == 'HAYIR')]
        ds = [r['delay_sonra_ms'] for r in iyi if r['delay_sonra_ms'] != '']
        print(f"| {s} | {tm} | {st.mean(k):.2f} ± {sd:.2f} [{min(k):.2f}–{max(k):.2f}] | {st.mean(r['kayip'] for r in iyi):.0f} | "
              f"{g[0]['delay_once_ms']} → {st.mean(ds) if ds else float('nan'):.2f} | {'; '.join(bad)} |")
print(f"\nKoşu başına ayrıntı: {out}")
