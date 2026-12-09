"""Encode rendered frames + the sound track into a phone-ready MP4 (1080x1920, 30 fps, H.264 + AAC).

    python3 encode_episode.py --frames ../render/animatic --audio ../render/ep01_sfx.wav \
        --out ../out/ep01_animatic.mp4 [--captions] [--episode ep01_midnight] [--crf 18] [--label "ANIMATIC"]

* frames are upscaled (lanczos + light unsharp) to 1080x1920 whatever their render size; the true
  render size is printed and written into the label so a preview is never mistaken for native 1080p
* frames after the last rendered one are hard black up to META['frames'] (the cut to black)
* --captions burns the DIALOGUE lines in a TikTok/Shorts-safe area (out of the bottom 20 % and right
  15 % used by the app UI), so the story reads with the sound off
* audio: two-pass EBU R128 loudness normalisation to -14 LUFS / -1.5 dBTP
* H.264 High@4.2, yuv420p, BT.709, AAC-LC 48 kHz stereo, +faststart (streams on iPhone)
"""
import argparse, glob, json, os, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'episodes'))
FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'
W, H = 1080, 1920
MAX_CHARS = 20          # ~62 px DejaVu Sans Bold: 20 chars stay inside ~70 % of the width


def episode_tables(name):
    """Read META/DIALOGUE without importing (the episode module needs Blender's mathutils)."""
    src = open(os.path.join(HERE, '..', 'episodes', name + '.py')).read()
    frames = int(re.search(r"frames=(\d+)", src).group(1))
    fps = int(re.search(r"fps=(\d+)", src).group(1))
    lines = re.findall(r"dict\(t0=([\d.]+), t1=([\d.]+), who='[^']*', line='([^']*)'\)", src)
    return frames, fps, [(float(a), float(b), c) for a, b, c in lines]


def esc(s):
    return s.replace('\\', '\\\\').replace(':', '\\:').replace("'", "’").replace('%', '\\%')


def caption_filters(dialogue, tmp):
    out = []
    for i, (t0, t1, line) in enumerate(dialogue):
        # break long lines at the ellipsis so each caption row stays inside ~70 % of the width
        rows = []
        for part in re.split(r'(?<=\.\.\.)\s+', line):
            cur = ''
            for wd in part.split():
                if cur and len(cur) + 1 + len(wd) > MAX_CHARS:
                    rows.append(cur)
                    cur = wd
                else:
                    cur = (cur + ' ' + wd).strip()
            rows.append(cur)
        for j, row in enumerate(rows):
            y = int(H * 0.72) + j * 86 - (len(rows) - 1) * 43
            out.append("drawtext=fontfile={f}:text='{t}':fontsize=62:fontcolor=white:borderw=5:bordercolor=black@0.85:"
                       "x=(w-text_w)/2-40:y={y}:y_align=baseline:enable='between(t,{a:.2f},{b:.2f})'".format(f=FONT, t=esc(row), y=y, a=t0, b=t1))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--frames', required=True)
    ap.add_argument('--audio', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--episode', default='ep01_midnight')
    ap.add_argument('--captions', action='store_true')
    ap.add_argument('--label', default='')
    ap.add_argument('--crf', default='18')
    ap.add_argument('--start', type=int, default=1)
    ap.add_argument('--count', type=int, default=0, help='frames to encode (default: the whole episode)')
    a = ap.parse_args()
    total, fps, dialogue = episode_tables(a.episode)
    pngs = sorted(glob.glob(os.path.join(a.frames, 'f[0-9][0-9][0-9][0-9].png')))
    have = [int(os.path.basename(p)[1:5]) for p in pngs]
    last = max(have)
    span = a.count or (total - a.start + 1)
    missing = [f for f in range(a.start, min(last, a.start + span - 1) + 1) if f not in have]
    if missing:
        sys.exit('missing frames: %s' % missing[:20])
    from PIL import Image
    rw, rh = Image.open(pngs[0]).size
    n_img = min(last, a.start + span - 1) - a.start + 1
    pad = span - n_img
    dur = span / fps
    print('render size %dx%d -> %dx%d | %d frames + %d black = %.3f s' % (rw, rh, W, H, n_img, pad, dur))

    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-ss', '%.4f' % ((a.start - 1) / fps), '-t', '%.4f' % dur,
                        '-i', a.audio, '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True)
    m = json.loads(r.stderr[r.stderr.rfind('{'):r.stderr.rfind('}') + 1])
    ln = ('loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={input_i}:measured_TP={input_tp}:measured_LRA={input_lra}:'
          'measured_thresh={input_thresh}:offset={target_offset}:linear=true').format(**m)
    vf = ['scale=%d:%d:flags=lanczos' % (W, H)]
    if (rw, rh) != (W, H):
        vf.append('unsharp=5:5:0.55:5:5:0.0')
    vf += ['noise=alls=4:allf=t', 'vignette=angle=PI/4.6']
    if pad:
        vf.append('tpad=stop=%d:stop_mode=add:color=black' % pad)
    tmp = tempfile.mkdtemp()
    if a.captions:
        vf += caption_filters([(t0 - (a.start - 1) / fps, t1 - (a.start - 1) / fps, l) for t0, t1, l in dialogue], tmp)
    if a.label:
        vf.append("drawtext=fontfile={f}:text='{t}':fontsize=30:fontcolor=white@0.55:x=40:y=150".format(
            f=FONT, t=esc(a.label + '  |  rendered %dx%d, upscaled' % (rw, rh))))
    vf += ['scale=out_color_matrix=bt709:out_range=tv', 'format=yuv420p']
    fc = '[0:v]' + ','.join(vf) + '[v];[1:a]' + ln + ',aresample=48000,atrim=0:%.4f,apad=whole_dur=%.4f[a]' % (dur, dur)
    cmd = ['ffmpeg', '-hide_banner', '-y', '-framerate', str(fps), '-start_number', str(a.start),
           '-i', os.path.join(a.frames, 'f%04d.png'), '-ss', '%.4f' % ((a.start - 1) / fps), '-i', a.audio,
           '-filter_complex', fc, '-map', '[v]', '-map', '[a]', '-frames:v', str(span),
           '-c:v', 'libx264', '-preset', 'slow', '-crf', a.crf, '-profile:v', 'high', '-level', '4.2',
           '-pix_fmt', 'yuv420p', '-r', str(fps), '-g', str(fps),
           '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
           '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-t', '%.4f' % dur, '-movflags', '+faststart', a.out]
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode:
        print(p.stderr[-3000:])
        sys.exit(p.returncode)
    print('encoded', a.out, os.path.getsize(a.out), 'bytes')


if __name__ == '__main__':
    main()
