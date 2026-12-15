"""Verify profiled stills and encode matched production frames at their actual cadence."""
import hashlib
import json
import math
import subprocess
from pathlib import Path

import cv2
import numpy as np

from plan import V

cv2.setNumThreads(1)
root = V / 'optimization'
shots = {'lane': 288, 'contact': 736, 'mother': 861, 'shadow': 1765}

def image(path):
    metadata = json.loads(path.with_suffix('.json').read_text())
    assert hashlib.sha256(path.read_bytes()).hexdigest() == metadata['sha256']
    pixels = cv2.imread(str(path), cv2.IMREAD_COLOR)
    assert list(pixels.shape[1::-1]) == metadata['settings']['resolution']
    return pixels, metadata

def differences(ref, other):
    delta = np.abs(ref.astype(np.float32) - other)
    mse = (delta*delta).mean()
    return {'mae_rgb': float(delta.mean()), 'psnr_db': 10*math.log10(255**2/mse) if mse else None,
            'channel_delta_over_12_pct': float(100*np.mean(delta > 12))}

def motion(images):
    pairs = []
    for before, after in zip(images, images[1:]):
        a, b = [cv2.cvtColor(pixels, cv2.COLOR_BGR2GRAY) for pixels in (before, after)]
        flow = cv2.calcOpticalFlowFarneback(b, a, None, .5, 3, 19, 3, 5, 1.2, 0)
        y, x = np.indices(b.shape, dtype=np.float32)
        warped = cv2.remap(a, x+flow[:,:,0], y+flow[:,:,1], cv2.INTER_LINEAR,
                           borderMode=cv2.BORDER_REPLICATE)
        residual = cv2.absdiff(b, warped)
        pairs.append({'median_flow_px': float(np.median(np.linalg.norm(flow, axis=2))),
                      'mean_warped_luma_delta': float(residual.mean()),
                      'luma_delta_over_12_pct': float(100*np.mean(residual > 12))})
    return pairs

def encode(frames, name):
    height, width = frames[0].shape[:2]
    destination = root / (name + '.mp4')
    temp = destination.with_suffix('.pending.mp4')
    command = ['ffmpeg', '-y', '-nostdin', '-v', 'error', '-f', 'rawvideo', '-pixel_format', 'bgr24',
               '-video_size', f'{width}x{height}', '-framerate', '30', '-i', 'pipe:0', '-an',
               '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p',
               '-c:v', 'libx264', '-profile:v', 'high', '-level', '4.2', '-crf', '15',
               '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709',
               '-fps_mode', 'passthrough', '-movflags', '+faststart', str(temp)]
    subprocess.run(command, input=b''.join(frame.tobytes() for frame in frames), check=True)
    stream, = json.loads(subprocess.check_output(
        ['ffprobe','-v','error','-show_streams','-of','json',str(temp)]))['streams']
    assert (stream['avg_frame_rate'], int(stream['nb_frames']), stream['width'], stream['height']) == ('30/1',len(frames),width,height)
    assert abs(float(stream['duration']) - len(frames)/30) < 0.000001
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(temp),'-f','null','-'],check=True)
    temp.replace(destination)

def main():
    summary = dict(image_checks={}, motion={})
    clips = []
    for shot, start in shots.items():
        reference, ref_meta = image(root / 'baseline' / shot / f'{start:04}.png')
        adaptive, trial = image(root / 'adaptive' / shot / f'{start:04}.png')
        assert ref_meta['scene'] == trial['scene']
        summary['image_checks'][shot] = differences(reference, adaptive)
        if shot not in ('lane', 'contact'):
            continue
        original_frames, adaptive_frames = [], []
        index = start
        while (path := root / 'adaptive' / shot / f'{index:04}.png').is_file():
            pixels, trial = image(path)
            assert ref_meta['scene'] == trial['scene'] and trial['index'] == index
            ref = root / 'baseline' / shot / path.name
            if ref.is_file():
                original, old = image(ref)
                assert old['scene'] == trial['scene']
            else:
                old_path = V / 'frames' / shot / path.name
                if not old_path.is_file():
                    break
                original = cv2.imread(str(old_path), cv2.IMREAD_COLOR)
                old = json.loads(old_path.with_suffix('.json').read_text())
                assert old['scene'] == trial['scene'] and old['sha256'] == hashlib.sha256(old_path.read_bytes()).hexdigest()
            original_frames.append(original)
            adaptive_frames.append(pixels)
            index += 1
        assert len(original_frames) >= 2
        clips.extend(np.concatenate((a,b), axis=1) for a,b in zip(original_frames,adaptive_frames))
        summary['motion'][shot] = dict(first=start, count=len(original_frames),
            baseline=motion(original_frames), adaptive=motion(adaptive_frames))
    encode(clips, 'motion-baseline-vs-adaptive')
    fallback = []
    for shot in ('lane', 'contact'):
        start = shots[shot]
        frames = []
        index = start
        while (path := root / 'review540' / shot / f'{index:04}.png').is_file():
            pixels, data = image(path)
            assert data['index'] == index and pixels.shape[:2] == (960, 540)
            frames.append(pixels)
            index += 1
        assert len(frames) >= 2
        summary['motion'][shot]['review540'] = motion(frames)
        fallback.extend(frames)
    encode(fallback, 'motion-review540')
    (root/'measurements.json').write_text(json.dumps(summary, indent=2))
    print('Verified image comparisons and a 30 fps MP4 with', len(clips), 'real matched frame pairs.')
if __name__ == '__main__':
    main()
