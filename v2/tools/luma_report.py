"""Phone-readability check: luminance statistics at 360 px wide, V1 vs V2.

    python3 luma_report.py --v1 <v1_frames_dir> --v2 <v2_frames_dir> --out ../out/LUMA.md

Each frame is downscaled to 360 px wide (roughly how a feed thumbnail / small phone view samples it)
and measured on Rec.709 luma Y' (0-255, display-referred). Thresholds below are the pass rules for a
dark horror look that still reads on a phone screen at typical (not max) brightness:

  mean Y'          30 .. 110   too dark under 30 = mud on an iPhone at 50 % brightness; over 110 = not night
  p95 Y'           >= 110      there must be readable highlights (eyes, rims, practicals) in every shot
  crushed (<8)     <= 40 %     share of the frame with no recoverable detail
  clipped (>250)   <= 2 %      blown highlights (glows excluded by the threshold being tiny)
  RMS contrast     >= 0.30     std(Y')/mean(Y'): separation of subject from background
"""
import argparse, glob, os, json
import numpy as np
from PIL import Image

RULES = dict(mean=(30, 110), p95=110, crushed=0.40, clipped=0.02, contrast=0.30)


def stats(path):
    im = Image.open(path).convert('RGB')
    w, h = im.size
    im = im.resize((360, int(round(h * 360 / w))), Image.LANCZOS)
    a = np.asarray(im).astype(np.float64)
    y = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    m = y.mean()
    return dict(mean=m, p5=np.percentile(y, 5), p50=np.percentile(y, 50), p95=np.percentile(y, 95),
                crushed=float((y < 8).mean()), clipped=float((y > 250).mean()), contrast=float(y.std() / max(m, 1e-6)))


def verdict(s):
    fails = []
    if not RULES['mean'][0] <= s['mean'] <= RULES['mean'][1]:
        fails.append('mean')
    if s['p95'] < RULES['p95']:
        fails.append('p95')
    if s['crushed'] > RULES['crushed']:
        fails.append('crushed')
    if s['clipped'] > RULES['clipped']:
        fails.append('clipped')
    if s['contrast'] < RULES['contrast']:
        fails.append('contrast')
    return fails


def run(d, step):
    fs = sorted(glob.glob(os.path.join(d, 'f[0-9][0-9][0-9][0-9].png')))[::step]
    return [(int(os.path.basename(f)[1:5]), stats(f)) for f in fs]


def summarize(rows):
    keys = ['mean', 'p95', 'crushed', 'clipped', 'contrast']
    agg = {k: float(np.mean([s[k] for _, s in rows])) for k in keys}
    agg['pass_rate'] = float(np.mean([not verdict(s) for _, s in rows]))
    return agg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--v1', required=True)
    ap.add_argument('--v2', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--step', type=int, default=3)
    ap.add_argument('--shots', default='', help='episode shot table name=f0-f1,... for per-shot rows')
    a = ap.parse_args()
    r1, r2 = run(a.v1, a.step), run(a.v2, a.step)
    s1, s2 = summarize(r1), summarize(r2)
    L = ['# Phone readability: luminance at 360 px wide (V1 vs V2)', '',
         'Measured by `v2/tools/luma_report.py` on every %d. frame. Y\' = Rec.709 luma, 0-255.' % a.step, '',
         'Pass rules (per frame): mean %d-%d, p95 >= %d, crushed(<8) <= %d %%, clipped(>250) <= %d %%, RMS contrast >= %.2f.' % (
             RULES['mean'][0], RULES['mean'][1], RULES['p95'], RULES['crushed'] * 100, RULES['clipped'] * 100, RULES['contrast']), '',
         '| | mean Y\' | p95 Y\' | crushed | clipped | RMS contrast | frames passing |', '|---|---|---|---|---|---|---|']
    for name, s, r in (('V1 (%s)' % os.path.basename(a.v1.rstrip('/')), s1, r1), ('V2 (%s)' % os.path.basename(a.v2.rstrip('/')), s2, r2)):
        L.append('| %s | %.1f | %.1f | %.1f %% | %.2f %% | %.2f | %.0f %% of %d |' % (
            name, s['mean'], s['p95'], s['crushed'] * 100, s['clipped'] * 100, s['contrast'], s['pass_rate'] * 100, len(r)))
    if a.shots:
        L += ['', '## V2 per shot', '', '| shot | frames | mean | p95 | crushed | contrast | failing frames (rule) |', '|---|---|---|---|---|---|---|']
        for part in a.shots.split(','):
            nm, rng_ = part.split('=')
            f0, f1 = map(int, rng_.split('-'))
            rows = [(f, s) for f, s in r2 if f0 <= f <= f1]
            if not rows:
                continue
            ag = summarize(rows)
            bad = ['%d(%s)' % (f, '/'.join(verdict(s))) for f, s in rows if verdict(s)]
            L.append('| %s | %d-%d | %.1f | %.1f | %.0f %% | %.2f | %s |' % (nm, f0, f1, ag['mean'], ag['p95'], ag['crushed'] * 100,
                                                                     ag['contrast'], ', '.join(bad) or 'none'))
    open(a.out, 'w').write('\n'.join(L) + '\n')
    json.dump(dict(v1=s1, v2=s2, rules=RULES), open(os.path.splitext(a.out)[0] + '.json', 'w'), indent=1)
    print('\n'.join(L))


if __name__ == '__main__':
    main()
