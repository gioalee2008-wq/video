"""Encode rendered PNG frames + synthesized audio into the deliverable MP4.

    python3 encode.py <frames_dir> <audio.wav> <out.mp4>

* frames f0001..f0279 (9.3 s) + 21 frames of hard black = 300 frames = 10.000 s @ 30 fps
* light film grain + vignette applied to picture only (the black tail stays pure black)
* audio: two-pass EBU R128 loudness normalisation to -14 LUFS / -1.5 dBTP (TikTok / Shorts target)
* H.264 High@4.2, yuv420p, BT.709, AAC-LC 48 kHz stereo, +faststart (streams on iPhone)
"""
import json
import subprocess
import sys

LAST = 279
TOTAL = 300


def run(cmd):
    print('$', ' '.join(cmd))
    return subprocess.run(cmd, check=True, capture_output=True, text=True)


def main(frames, wav, out, crf='16'):
    # pass 1: measure loudness
    r = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', wav, '-af',
                        'loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json', '-f', 'null', '-'],
                       capture_output=True, text=True)
    txt = r.stderr[r.stderr.rfind('{'):r.stderr.rfind('}') + 1]
    m = json.loads(txt)
    ln = ('loudnorm=I=-14:TP=-1.5:LRA=11:measured_I={input_i}:measured_TP={input_tp}:'
          'measured_LRA={input_lra}:measured_thresh={input_thresh}:offset={target_offset}:linear=true'
          ).format(**m)
    vf = ('[0:v]noise=alls=4:allf=t,vignette=angle=PI/4.6,'
          'tpad=stop={pad}:stop_mode=add:color=black,'
          'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v]').format(pad=TOTAL - LAST)
    af = '[1:a]{ln},aresample=48000,atrim=0:10,apad=whole_dur=10[a]'.format(ln=ln)
    cmd = ['ffmpeg', '-hide_banner', '-y', '-framerate', '30', '-start_number', '1',
           '-i', frames + '/f%04d.png', '-i', wav,
           '-filter_complex', vf + ';' + af, '-map', '[v]', '-map', '[a]',
           '-c:v', 'libx264', '-preset', 'slow', '-crf', crf, '-profile:v', 'high', '-level', '4.2',
           '-pix_fmt', 'yuv420p', '-r', '30', '-g', '30',
           '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
           '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2',
           '-t', '10', '-movflags', '+faststart', out]
    run(cmd)
    print('encoded', out)


if __name__ == '__main__':
    main(*sys.argv[1:4], *(sys.argv[4:5] or []))
