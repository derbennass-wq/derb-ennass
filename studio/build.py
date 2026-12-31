#!/usr/bin/env python3
"""Derb Ennass studio: kay-sawb reel mn spec JSON.

python3 studio/build.py spec.json OUTDIR

spec = {
  "ep": 3, "plaque": "الحلقة 3", "vo": "vo.mp3" (optional), "dur": 32.0 (optional, default = VO + 4.5s),
  "beats": [  # kol beat 3ndo t0 (o t1 ila 7taj), b seconde, mrbout m3a l-kelmat dyal l-VO
    {"type":"hook",    "t0":0,   "t1":2.8, "text":"..."},            # derb mtfi, camera kat-t9rreb, carte fo9
    {"type":"ignite",  "t0":3.6, "u":"username", "job":"الحلاق", "emoji":"✂️"},  # whip l dar dyalo, d-dow kay-ch3el
    {"type":"rapid",   "t0":7.0, "t1":10.0, "us":["u1","u2",...]},  # bzaf dyal d-dwaw wra b3dhom + compteur
    {"type":"wide",    "t0":10,  "t1":12,  "text":"..."},            # derb kamel mn l-fo9
    {"type":"focus",   "t0":12,  "t1":15,  "u":"username", "text":"..."},  # l-camera 3la sakn (khbar 3lih)
    {"type":"mqaddem", "t0":15,  "t1":18,  "text":"..."},            # zoom 3la l'Mqaddem, lwan tfaw
    {"type":"door",    "t0":18,  "t1":22,  "text":"..."},            # l-bab l-msdoud, a7mer
    {"type":"street",  "t0":22,  "t1":24,  "row":4, "text":"..."},   # zan9a (row 0..n)
    {"type":"card",    "t0":24,  "t1":26,  "text":"...", "pos":"top|bottom"},  # carte bo7dha
    {"type":"end",     "t0":28,  "h1":"...", "sub":"...", "f":"السمية – الخدمة"}  # carte l-akhira
  ]
}
"""
import sys, os, re, json, base64, subprocess, threading, http.server, socketserver, functools
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
spec = json.load(open(sys.argv[1])); OUT = sys.argv[2]
os.makedirs(f'{OUT}/fr', exist_ok=True); os.makedirs(f'{OUT}/ov', exist_ok=True)
FPS = 30
ss = lambda u: u * u * (3 - 2 * u)
lerp = lambda a, b, u: tuple(a[i] + (b[i] - a[i]) * u for i in range(3))
AR = '٠١٢٣٤٥٦٧٨٩'; ar = lambda n: ''.join(AR[int(c)] for c in str(n))
beats = sorted(spec['beats'], key=lambda b: b['t0'])

# ---------- VO ----------
vo_len = 0
if spec.get('vo'):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', spec['vo'], '-ac', '1', '-ar', '48000', f'{OUT}/vo.wav'], check=True)
    sr_, v_ = wavfile.read(f'{OUT}/vo.wav'); vo_len = len(v_) / sr_
endb = next((b for b in beats if b['type'] == 'end'), None)
DUR = float(spec.get('dur') or max(vo_len + 1.2, (endb['t0'] + 4.5) if endb else vo_len + 4.5))
END = endb['t0'] if endb else DUR

# ---------- serve the derb ----------
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Q, directory=ROOT)); PORT = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()

from playwright.sync_api import sync_playwright
CH = next((p for p in ['/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser'] if os.path.exists(p)), None)

def launch(pw):
    return pw.chromium.launch(executable_path=CH, args=['--no-sandbox']) if CH else pw.chromium.launch(args=['--no-sandbox'])

with sync_playwright() as pw:
    br = launch(pw)
    pg = br.new_page(viewport={'width': 540, 'height': 960}, device_scale_factor=2)
    pg.route('**/fonts.googleapis.com/**', lambda r: r.abort()); pg.route('**/fonts.gstatic.com/**', lambda r: r.abort())
    pg.goto(f'http://127.0.0.1:{PORT}/index.html'); pg.wait_for_timeout(900)
    people = pg.evaluate("DERB.people.filter(p=>p.k!=='mqaddem').map(p=>({u:p.u, home:p.home}))")
    rows = pg.evaluate("Math.ceil(document.querySelectorAll('x').length)")  # placeholder
    HOME = {p['u']: p['home'] for p in people}
    def door(h):
        return ([1, 3, 5, 7, 11, 13, 15, 17][h % 8], 2 + 6 * (h // 8) + 3)
    def L(u, z=2.6):
        h = HOME.get(u)
        if h is None: return None
        x, y = door(h); return (x, y - 0.8, z)
    MQ = (17, 16.2); SIRR = door(31)
    nrows = max([h // 8 for h in HOME.values()] + [3]) + 1
    WIDE = (9, 2 + 3 * nrows, max(.5, .9 - .07 * (nrows - 4)))

    # new = residents lit inside the reel; others lit from the start
    new = []
    for b in beats:
        if b['type'] == 'ignite': new.append(b['u'])
        if b['type'] == 'rapid': new += b['us']
    new = [u for u in new if u in HOME]
    base_lit = [HOME[u] for u in HOME if u not in new]

    # camera keyframes + events
    KF = [(0, (WIDE[0], WIDE[1] - 1, WIDE[2] * .9))]; EV = []; IGN = []; CUTS = []; GRADE = []
    lit = list(base_lit)
    def add(t, c):
        if c: KF.append((t, c))
    for b in beats:
        t0 = b['t0']; t1 = b.get('t1', t0 + 1.2); ty = b['type']
        if ty == 'hook':
            add(t1, (WIDE[0] - 1, WIDE[1] - 2, WIDE[2] * 1.2))
        elif ty == 'ignite':
            c = L(b['u'])
            if c is None: continue
            CUTS.append(t0 - .35); add(t0 - .4, KF[-1][1]); add(t0 - .15, c); add(t0 + 1.3, (c[0] + .3, c[1], c[2] + .25))
            lit = lit + [HOME[b['u']]]; EV.append((t0, f"DERB.homes({lit}); DERB.show({json.dumps(b['u'])})")); IGN.append(t0)
        elif ty == 'rapid':
            us = [u for u in b['us'] if u in HOME]
            CUTS.append(t0); add(t0, KF[-1][1]); add(t0 + .6, WIDE); add(t1, (WIDE[0], WIDE[1], WIDE[2] * 1.06))
            for i, u in enumerate(us):
                tt = t0 + .5 + i * (t1 - t0 - .5) / max(1, len(us))
                lit = lit + [HOME[u]]; EV.append((tt, f"DERB.homes({lit}); DERB.show({json.dumps(u)})"))
            b['_times'] = [t0 + .5 + i * (t1 - t0 - .5) / max(1, len(us)) for i in range(len(us))]
        elif ty == 'wide':
            CUTS.append(t0); add(t0, KF[-1][1]); add(t0 + .7, WIDE); add(t1, (WIDE[0], WIDE[1], WIDE[2] * 1.08))
        elif ty == 'focus':
            c = L(b['u'], 2.7)
            if c is None: continue
            CUTS.append(t0); add(t0, KF[-1][1]); add(t0 + .25, c); add(t1, (c[0] + .3, c[1], 3.0))
        elif ty == 'mqaddem':
            CUTS.append(t0); add(t0, KF[-1][1]); add(t0 + .5, (MQ[0], MQ[1], 2.4)); add(t1, (MQ[0], MQ[1], 3.3)); GRADE.append(('desat', t0, t1))
        elif ty == 'door':
            CUTS.append(t0); add(t0, KF[-1][1]); add(t0 + .8, (SIRR[0] - 1.5, SIRR[1] - .7, 2.2)); add(t1 - .4, (SIRR[0], SIRR[1] - .6, 3.4)); add(t1, (SIRR[0], SIRR[1] - .6, 3.6))
            GRADE.append(('red', t1 - .9, t1 + 1.2)); IGN.append(t1 - .8)
        elif ty == 'street':
            r = b.get('row', 3); CUTS.append(t0); add(t0, KF[-1][1]); add(t0 + .8, (9, 2 + 6 * r + 1.6, 1.25)); add(t1, (9.4, 2 + 6 * r + 1.6, 1.32))
    KF.sort(key=lambda k: k[0]); EV.sort(key=lambda e: e[0])
    def cam(t):
        if t >= END: return lerp(WIDE, (WIDE[0], WIDE[1], WIDE[2] * 1.07), ss(min(1, (t - END) / max(.1, DUR - END))))
        for k in range(len(KF) - 1):
            a, A = KF[k]; bb, Bv = KF[k + 1]
            if t < bb: return lerp(A, Bv, ss((t - a) / max(1e-3, bb - a)))
        return KF[-1][1]

    pg.evaluate("document.body.classList.add('cine'); DERB.chatter(false); DERB.manual(true); DERB.time('night'); DERB.lamps(0); DERB.locks(false); DERB.place('mqaddem',17,17)")
    pg.evaluate(f"DERB.homes({base_lit}); DERB.people.forEach(p=>{{ if({json.dumps(new)}.includes(p.u)) p.hidden=true }})")
    ei = 0
    for f in range(int(DUR * FPS)):
        t = f / FPS
        while ei < len(EV) and EV[ei][0] <= t: pg.evaluate(EV[ei][1]); ei += 1
        x, y, z = cam(t); pg.evaluate(f"DERB.look({x},{y},{z},true)")
        url = pg.evaluate("(DERB.tick(1/30), document.getElementById('cv').toDataURL('image/jpeg',0.92))")
        open(f'{OUT}/fr/{f:04d}.jpg', 'wb').write(base64.b64decode(url.split(',')[1]))

    # ---------- overlays ----------
    CSS = open(f'{HERE}/ov.css').read()
    E = [("plaque", f'<div class="plq"><b>درب الناس</b><span class="ep">{spec.get("plaque", "")}</span></div>', 'r', 250, .2, END, 'fade')]
    for i, b in enumerate(beats):
        t0 = b['t0']; t1 = b.get('t1'); ty = b['type']
        nxt = next((x['t0'] for x in beats[i + 1:]), END)
        if ty == 'end':
            E.append(("end", f'<div class="end"><div class="star"><i></i><i></i></div><h1>{b.get("h1","")}</h1><p class="h">{b.get("sub","كتب فالكومنت:")}</p><div class="f">{b.get("f","السمية – الخدمة")}</div><p class="h">{b.get("sub2","")}</p><span class="t">تابع <bdi dir="ltr">@derb.ennass</bdi></span></div>', 'end', 0, t0, DUR, 'rise'))
            continue
        if ty == 'ignite':
            E.append((f"j{i}", f'<div class="card">{b.get("emoji","🏮")} {b.get("job","")}</div>', 'c', 1180, t0, min(nxt, t0 + 2.5), 'pop'))
            E.append((f"w{i}", f'<div class="who">@{b["u"]}</div>', 'c', 1310, t0 + .15, min(nxt, t0 + 2.5), 'pop'))
        if ty == 'rapid':
            ts = b['_times']
            for k, tt in enumerate(ts):
                e = ts[k + 1] if k < len(ts) - 1 else t1 + .3
                E.append((f"n{i}_{k}", f'<div class="big">{ar(b.get("start", 1) + k)}<small>ضو</small></div>', 'c', 360, round(tt, 3), round(e, 3), 'none'))
        if b.get('text'):
            pos = 1180 if b.get('pos') == 'bottom' else 400
            txt = re.sub(r'@([\w.]+)', r'<bdi dir="ltr">@\1</bdi>', b['text'])
            E.append((f"c{i}", f'<div class="card">{txt}</div>', 'c', pos, t0, t1 if t1 else min(nxt, t0 + 2.5), 'pop' if ty in ('door', 'card') else 'slide'))
    pg2 = br.new_page(viewport={'width': 1080, 'height': 1920}); layers = []; bad = []
    for name, h, xm, y, a, e, anim in E:
        pg2.set_content(f'<html><head><meta charset="utf-8"><style>{CSS}</style></head><body><div id="e">{h}</div></body></html>'); pg2.wait_for_timeout(60)
        bb = pg2.locator('#e').bounding_box(); w, hh = int(bb['width']), int(bb['height'])
        fn = f'{OUT}/ov/{name}.png'; pg2.locator('#e').screenshot(path=fn, omit_background=True)
        X = 1080 - 232 - w if xm == 'r' else 60 + (790 - w) // 2
        Y = 230 + (1210 - hh) // 2 if xm == 'end' else y
        l = dict(f=fn, x=max(X, 20), y=Y, w=w, h=hh, a=a, e=e, anim=anim, name=name); layers.append(l)
        if not (Y >= 230 and Y + hh <= 1440 and max(X, 20) + w <= 850): bad.append(name)
    br.close()
srv.shutdown()

# ---------- audio ----------
sr = 48000; N = int(DUR * sr); t = np.arange(N) / sr; rng = np.random.default_rng(7)
lp = lambda x, f: sosfilt(butter(2, f, 'low', fs=sr, output='sos'), x); hp = lambda x, f: sosfilt(butter(2, f, 'high', fs=sr, output='sos'), x)
bp = lambda x, a, b: sosfilt(butter(2, [a, b], 'band', fs=sr, output='sos'), x); hz = lambda n: 440 * 2 ** ((n - 69) / 12)
out = np.zeros(N)
def put(s, at, amp=1):
    i = int(at * sr); j = min(N, i + len(s))
    if 0 <= i < N: out[i:j] += s[:j - i] * amp
env = lambda a, b, fi=.4, fo=.8: np.clip((t - a) / fi, 0, 1) * np.clip((b - t) / fo, 0, 1)
def pad(ns):
    x = np.zeros(N)
    for n in ns: f = hz(n); x += np.sin(2 * np.pi * f * t + .3 * np.sin(2 * np.pi * .11 * t)) + .5 * np.sin(2 * np.pi * f * 1.005 * t) + .25 * np.sin(2 * np.pi * 2 * f * t)
    return x
dark = sum(env(a, b, .3, .3) for k, a, b in GRADE) if GRADE else 0
out += lp(pad([50, 53, 57]) * np.clip(env(0, END + .3) - .6 * dark, 0, 1) + pad([50, 54, 57, 62]) * env(END - .2, DUR, .3, 1.3), 1300) * .045
out += lp(np.sin(2 * np.pi * hz(38) * t) * env(0, DUR, .3, 1.2), 200) * .08
def ks(f, d=1.4):
    n = int(d * sr); p = int(sr / f); buf = rng.uniform(-1, 1, p); o = np.zeros(n)
    for i in range(n): o[i] = buf[i % p]; buf[i % p] = .996 * .5 * (buf[i % p] + buf[(i + 1) % p])
    return o * np.exp(-np.arange(n) / sr * 1.4)
def whoosh(at, d=.4, a=.18):
    n = int(d * sr); x = rng.standard_normal(n); tt = np.linspace(0, 1, n); y = np.zeros(n)
    for k, (lo, hi) in enumerate([(300, 900), (700, 2200), (1600, 5000)]): y += bp(x, lo, hi) * np.clip(1 - abs(tt - (k + .5) / 3) * 3, 0, 1)
    put(y * np.sin(np.pi * tt) ** 2, at - d / 2, a)
def boom(at, a=.5):
    n = int(2 * sr); tt = np.arange(n) / sr; f = 55 * np.exp(-tt * 1.5) + 35; put(np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-tt * 2.4), at, a)
def doum(at, a=.4):
    n = int(.45 * sr); tt = np.arange(n) / sr; f = 95 * np.exp(-tt * 9) + 65; put(np.sin(2 * np.pi * np.cumsum(f) / sr) * np.exp(-tt * 9) + lp(rng.standard_normal(n), 300) * np.exp(-tt * 40) * .4, at, a)
def tak(at, a=.2):
    n = int(.15 * sr); tt = np.arange(n) / sr; put(bp(rng.standard_normal(n), 1800, 6000) * np.exp(-tt * 45) + np.sin(2 * np.pi * 520 * tt) * np.exp(-tt * 60) * .5, at, a)
# ---- real CC0 sounds (assets/sfx, Freesound/Kenney) rotated so no cut repeats the same take ----
SFX = f'{HERE}/assets/sfx'
_cache = {}
def samp(rel):
    if rel not in _cache:
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{SFX}/{rel}', '-ac', '1', '-ar', str(sr), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
        x = np.frombuffer(raw, np.float32).astype(np.float64); _cache[rel] = x / max(1e-9, np.abs(x).max())
    return _cache[rel]
KIT = {'whoosh': ['kit/whoosh.ogg', 'whoosh/fs830856.ogg', 'whoosh/fs810485.ogg', 'transition/fs-786514-swoosh-v2.ogg', 'transition/fs-816262-broomstick-whoosh-3-quiet-okm1.ogg'],
       'hit': ['impact/kenney-impact-impactsoft-heavy-000.ogg', 'impact/kenney-impact-impactsoft-heavy-001.ogg', 'kit/impact.ogg', 'impact/fs524817.ogg'],
       'big': ['impact/fs-177242-cinematic-impact.ogg', 'impact/fs-222517-dramatic-hit.ogg'],
       'riser': ['kit/riser.ogg', 'riser/fs867126.ogg', 'riser/fs-685256-riser-sound-effect-short-wav.ogg'],
       'pop': ['kit/pop.ogg', 'pop/fs527522.ogg', 'pop/fs323738.ogg', 'pop/fs202230.ogg']}
_rot = {k: 0 for k in KIT}
def sfx(kind, at, amp, lead=0.0, end_on=False):
    rel = KIT[kind][_rot[kind] % len(KIT[kind])]; _rot[kind] += 1
    try: x = samp(rel)
    except Exception: return
    put(x, (at - len(x) / sr) if end_on else (at - lead), amp)
USED = set()
_sfx0 = sfx
def sfx(kind, at, amp, lead=0.0, end_on=False):
    USED.add(KIT[kind][_rot[kind] % len(KIT[kind])]); _sfx0(kind, at, amp, lead, end_on)
for c in CUTS: sfx('whoosh', c, .32, lead=2 / 30)
notes = [62, 65, 69, 67, 70, 74]
for i, at in enumerate(IGN):
    sfx('riser', at, .16, end_on=True); sfx('hit', at + 1 / 30, .5); boom(at, .22); put(ks(hz(notes[i % 6]), 1.6), at, .28)
for b in beats:
    if b['type'] == 'rapid':
        for i, at in enumerate(b['_times']): tak(at, .2); put(ks(hz(62 + (i * 2) % 24), .7), at, .09)
        sfx('hit', b['t1'] + 1 / 30, .6); boom(b['t1'], .3)
    if b['type'] == 'door': sfx('big', b['t0'] + 1 / 30, .55)
    if b['type'] == 'card': sfx('pop', b['t0'] + 1 / 30, .25)
# light groove outside the dark parts
k = 0; g0 = next((b['t0'] for b in beats if b['type'] not in ('hook',)), 3)
while g0 + k * .6 < END - .3:
    at = g0 + k * .6
    if not any(a <= at <= bb for _, a, bb in GRADE): (doum if k % 2 == 0 else tak)(at, .26 if k % 2 == 0 else .1)
    k += 1
sfx('big', END + 1 / 30, .5); boom(END, .25)
for k in range(int((DUR - END) / .6)): doum(END + k * .6, .32) if k % 2 == 0 else tak(END + k * .6, .18)
out += lp(rng.standard_normal(N), 450) * .04
out *= np.clip(t / .1, 0, 1) * np.clip((DUR - t) / .9, 0, 1); out = out / max(1e-9, np.abs(out).max()) * .55
if vo_len:
    _, vo = wavfile.read(f'{OUT}/vo.wav'); vo = vo.astype(np.float64); vo = hp(vo / max(1, np.abs(vo).max()), 90)
    VOA = np.zeros(N); VOA[:min(N, len(vo))] = vo[:N]
    e = np.convolve(np.abs(VOA), np.ones(7200) / 7200, 'same'); duck = 1 - .6 * np.clip(e / .08, 0, 1); duck = np.convolve(duck, np.ones(4800) / 4800, 'same')
    VOA = np.tanh(VOA * 1.8) / np.tanh(1.8); out = out * duck * .8 + VOA
out = out / max(1e-9, np.abs(out).max()) * .9
wavfile.write(f'{OUT}/audio.wav', sr, np.stack([out, np.concatenate([np.zeros(60), out[:-60]])], 1).astype(np.float32))

# ---------- comp ----------
inp = ["-framerate", "30", "-i", f"{OUT}/fr/%04d.jpg", "-i", f"{HERE}/assets/dust.mov"]
for l in layers: inp += ["-loop", "1", "-framerate", "30", "-t", str(DUR), "-i", l['f']]
inp += ["-i", f"{OUT}/audio.wav"]; na = len(layers) + 2
whip = "+".join(f"between(t,{c-.08:.2f},{c+.1:.2f})" for c in CUTS) or "0"
shake = "+".join(f"between(t,{a:.2f},{a+.3:.2f})" for a in IGN + [END]) or "0"
fx = "".join(f"eq=brightness=0.15:enable='between(t,{a},{a+.1})'," for a in IGN)
for k, a, bb in GRADE:
    fx += f"eq=saturation=0.45:enable='between(t,{a},{bb})'," if k == 'desat' else f"colorbalance=rs=0.18:gs=-0.05:bs=-0.08:enable='between(t,{a},{bb})',"
f = ["[1:v]scale=1080:1920,format=rgba,colorchannelmixer=aa=0.5[dust]",
     "[0:v]format=gbrp,split[b0][b1];[b1]gblur=sigma=30,eq=brightness=-0.05[bl];[b0][bl]blend=all_mode=screen:all_opacity=0.3,format=yuv420p,"
     "eq=contrast=1.07:saturation=1.12:gamma=0.97,colorbalance=rs=-0.04:bs=0.07:rh=0.07:bh=-0.05,"
     f"gblur=sigma=20:steps=2:enable='{whip}',rgbashift=rh=-10:bh=10:enable='{whip}'," + fx +
     "scale=1120:1992,crop=1080:1920:x='20+if(" + shake + "\\,14*sin(t*63)\\,0)':y='36+if(" + shake + "\\,12*cos(t*71)\\,0)',"
     "format=yuva420p[pre];[pre][dust]overlay=0:0:shortest=1,vignette=PI/4.2,noise=alls=6:allf=t+u,format=yuva420p[v0]"]
prev = "v0"
for i, l in enumerate(layers, 2):
    a, e = l['a'], l['e']; d = .22
    if l['anim'] == 'none': f.append(f"[{i}:v]format=rgba[l{i}]")
    elif l['anim'] == 'pop': f.append(f"[{i}:v]format=rgba,fade=t=in:st={a}:d=0.12:alpha=1[l{i}]")
    else: f.append(f"[{i}:v]format=rgba,fade=t=in:st={a}:d={d}:alpha=1,fade=t=out:st={max(a,e-d):.2f}:d={d}:alpha=1[l{i}]")
    y = {'slide': f"{l['y']}-30*max(0\\,1-(t-{a})/0.35)", 'rise': f"{l['y']}+60*max(0\\,1-(t-{a})/0.45)", 'pop': f"{l['y']}+40*max(0\\,1-(t-{a})/0.18)"}.get(l['anim'], str(l['y']))
    f.append(f"[{prev}][l{i}]overlay=x={l['x']}:y='{y}':eval=frame:enable='between(t,{a},{e})'[v{i}]"); prev = f"v{i}"
f.append(f"[{prev}]fade=t=in:st=0:d=0.12,fade=t=out:st={DUR-.5}:d=0.5,format=yuv420p[vout]"); f.append(f"[{na}:a]loudnorm=I=-15:TP=-4:LRA=11,aresample=48000,alimiter=limit=0.63:level=false[aout]")
subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"] + inp + ["-filter_complex", ";".join(f), "-map", "[vout]", "-map", "[aout]", "-t", str(DUR),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", f"{OUT}/reel.mp4"], check=True)
json.dump({'dur': DUR, 'end': END, 'vo_len': vo_len, 'unsafe_layers': bad, 'missing_users': [b.get('u') for b in beats if b.get('u') and b['u'] not in HOME],
           'new': new, 'sfx_used': sorted(USED)}, open(f'{OUT}/build.json', 'w'), ensure_ascii=False)
print('BUILD OK', OUT, round(DUR, 1), 's', 'unsafe:', bad)
