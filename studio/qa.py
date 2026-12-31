#!/usr/bin/env python3
"""Test automatique 9bel n-nchr. python3 studio/qa.py OUTDIR
Kay-ktb OUTDIR/qa.json o OUTDIR/sheet.jpg (8 tsawer bach Claude ychouf l-video b3inih).
PASS ghir ila daz kolchi; ila FAIL, ma ytnchrch."""
import sys, json, subprocess, re
OUT = sys.argv[1]; V = f'{OUT}/reel.mp4'; b = json.load(open(f'{OUT}/build.json'))
fails, notes = [], []
def run(c): return subprocess.run(c, capture_output=True, text=True)
p = run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height:format=duration', '-of', 'json', V])
info = json.loads(p.stdout); dur = float(info['format']['duration'])
vs = [s for s in info['streams'] if s['codec_type'] == 'video']; au = [s for s in info['streams'] if s['codec_type'] == 'audio']
if not (12 <= dur <= 60): fails.append(f'duration {dur:.1f}s (khass 12–60)')
if not vs or (vs[0]['width'], vs[0]['height']) != (1080, 1920): fails.append('video machi 1080x1920')
if not au: fails.append('ma kaynch audio')
# black frames
bd = run(['ffmpeg', '-i', V, '-vf', 'blackdetect=d=0.4:pic_th=0.97', '-an', '-f', 'null', '-']).stderr
blacks = re.findall(r'black_start:([\d.]+) black_end:([\d.]+)', bd)
long_black = [(float(a), float(c)) for a, c in blacks if float(c) - float(a) > 0.6 and float(a) > 0.3]
if long_black: fails.append(f'tsawer k7lin: {long_black}')
# audio levels: voice present + not silent
vol = run(['ffmpeg', '-i', V, '-af', 'volumedetect', '-vn', '-f', 'null', '-']).stderr
mean = float(re.search(r'mean_volume: ([-\d.]+)', vol).group(1)); peak = float(re.search(r'max_volume: ([-\d.]+)', vol).group(1))
if mean < -35: fails.append(f'sawt d3if bzaf ({mean} dB)')
if peak > -0.1: notes.append(f'peak {peak} dB')
# loudness for social (-14 LUFS target, true peak <= -1 dBTP)
eb = run(['ffmpeg', '-i', V, '-af', 'ebur128=peak=true', '-vn', '-f', 'null', '-']).stderr
m_i = re.findall(r'I:\s+([-\d.]+) LUFS', eb); m_tp = re.findall(r'Peak:\s+([-\d.]+) dBFS', eb)
lufs = float(m_i[-1]) if m_i else None; tp = float(m_tp[-1]) if m_tp else None
if lufs is not None and not (-17 <= lufs <= -11): fails.append(f'loudness {lufs} LUFS (khass bin -17 o -11)')
if tp is not None and tp > -0.5: fails.append(f'true peak {tp} dBTP (kay-clippi)')
# frame 0 is the thumbnail + hook: must not be dark
y0 = run(['ffmpeg', '-v', 'error', '-ss', '0.15', '-i', V, '-frames:v', '1', '-vf', 'signalstats,metadata=print:key=lavfi.signalstats.YAVG', '-f', 'null', '-']).stderr
ya = re.findall(r'YAVG=([\d.]+)', y0)
if ya and float(ya[0]) < 18: fails.append(f'frame 0 k7al ({ya[0]}): l-hook ma kaybanch')
if b.get('vo_len', 0) and b['vo_len'] > dur: fails.append('l-voice twil mn l-video')
if b.get('unsafe_layers'): fails.append(f"text barra safe zone: {b['unsafe_layers']}")
if [u for u in b.get('missing_users', []) if u]: fails.append(f"sokkan ma kaynin f derb: {b['missing_users']}")
# contact sheet for the visual check
ts = [0.8] + [dur * k / 7 for k in range(1, 7)] + [dur - 1.2]
args = []
for i, t in enumerate(ts):
    run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', f'{t:.2f}', '-i', V, '-frames:v', '1', '-vf', 'scale=270:-1', f'{OUT}/s{i}.jpg']); args += ['-i', f'{OUT}/s{i}.jpg']
run(['ffmpeg', '-y', '-loglevel', 'error'] + args + ['-filter_complex', 'hstack=8', f'{OUT}/sheet.jpg'])
res = {'pass': not fails, 'fails': fails, 'notes': notes, 'duration': round(dur, 1), 'mean_db': mean, 'lufs': lufs, 'true_peak': tp, 'sheet': f'{OUT}/sheet.jpg',
       'visual_check': 'Claude khasso ychouf sheet.jpg: wach text maqri, d-dwaw kay-ch3lo, ma kaynch 7ta 7aja mkhrbqa. Ila la, FAIL.'}
json.dump(res, open(f'{OUT}/qa.json', 'w'), ensure_ascii=False, indent=1)
print('QA', 'PASS' if res['pass'] else 'FAIL', fails, notes)
