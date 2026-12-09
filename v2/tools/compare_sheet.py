"""Side-by-side sheet: V1 frames (top row) vs matching V2 story beats (bottom row).

    python3 compare_sheet.py --v1 <dir> --v2 <dir> --pairs 20:293,60:20,140:151,180:210,250:262 \
        --labels "eye ECU,over the bed,low angle,face CU,at the ear" --out ../out/compare/V1_vs_V2.png
"""
import argparse, os
from PIL import Image, ImageDraw, ImageFont

FONT = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--v1', required=True)
    ap.add_argument('--v2', required=True)
    ap.add_argument('--pairs', required=True)
    ap.add_argument('--labels', default='')
    ap.add_argument('--v1-note', default='V1')
    ap.add_argument('--v2-note', default='V2')
    ap.add_argument('--out', required=True)
    ap.add_argument('--w', type=int, default=324)
    a = ap.parse_args()
    pairs = [tuple(int(x) for x in p.split(':')) for p in a.pairs.split(',')]
    labels = a.labels.split(',') if a.labels else [''] * len(pairs)
    w = a.w
    h = int(w * 16 / 9)
    top, gap, side = 54, 40, 0
    S = Image.new('RGB', (w * len(pairs), top + 2 * h + gap), (12, 12, 14))
    d = ImageDraw.Draw(S)
    f1 = ImageFont.truetype(FONT, 22)
    f2 = ImageFont.truetype(FONT, 17)
    for i, ((p1, p2), lb) in enumerate(zip(pairs, labels)):
        for row, (dd, fr) in enumerate(((a.v1, p1), (a.v2, p2))):
            im = Image.open(os.path.join(dd, 'f%04d.png' % fr)).convert('RGB').resize((w, h), Image.LANCZOS)
            y = top + row * (h + gap)
            S.paste(im, (i * w, y))
            d.text((i * w + 8, y + 6), ('V1 f%d' if row == 0 else 'V2 f%d') % fr, font=f2, fill=(255, 255, 255))
        d.text((i * w + 8, 16), lb, font=f1, fill=(235, 235, 235))
    d.text((8, top + h + 10), a.v1_note + '   ↑      ↓   ' + a.v2_note, font=f2, fill=(200, 200, 200))
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    S.save(a.out)
    print('wrote', a.out, S.size)


if __name__ == '__main__':
    main()
