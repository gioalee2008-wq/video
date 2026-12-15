"""Owner-only Cloud preview. Serve explicit review artifacts with Safari byte ranges."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit
import mimetypes,re
from pathlib import Path
from plan import V
files=['MIDNIGHT-audio.m4a','MIDNIGHT-V3.zip','MIDNIGHT-stems.zip','shots.csv','frames.csv','audio/Dialogue.srt','audio/Dialogue_Timing.csv','report.md','frames/grip/0040.png','frames/mother/0861.png','frames/lane/0288.png','frames/contact/0736.png','frames/shadow/1765.png']
assets={Path(f).name:V/f for f in files}
assets['']=Path(__file__).with_name('review.html')
optimization = V / 'optimization'
assets['optimization/'] = Path(__file__).with_name('capacity.html')
for filename in ('report.md', 'motion-baseline-vs-adaptive.mp4', 'motion-review540.mp4', 'MIDNIGHT-render-checkpoint.zip'):
    assets['optimization/' + filename] = optimization / filename
for preset in ('baseline', 'adaptive', 'review540'):
    for shot, index in [('lane',288), ('contact',736), ('mother',861), ('shadow',1765)]:
        path = f'{preset}/{shot}/{index:04}.png'
        assets['optimization/' + path] = optimization / path
class Preview(BaseHTTPRequestHandler):
    def do_HEAD(self):self.do_GET(False)
    def do_GET(self,send=True):
        path=assets.get(urlsplit(self.path).path[1:])
        if not path or not path.is_file():return self.send_error(404)
        length=path.stat().st_size
        lo,hi=0,length-1
        match=re.fullmatch(r'bytes=(\d+)-(\d*)',self.headers.get('Range',''))
        if match:
            lo=int(match[1])
            hi=min(hi,int(match[2] or hi))
            if lo>hi:return self.send_error(416)
        self.send_response(206 if match else 200)
        if match:self.send_header('Content-Range',f'bytes {lo}-{hi}/{length}')
        self.send_header('Content-Type','audio/mp4' if path.suffix=='.m4a' else 'text/plain; charset=utf-8' if path.suffix=='.md' else mimetypes.guess_type(str(path))[0] or 'application/octet-stream')
        self.send_header('Accept-Ranges','bytes')
        self.send_header('Content-Length',str(hi-lo+1))
        self.send_header('Cache-Control','private, no-store')
        if path.suffix in ('.zip','.srt','.csv'):self.send_header('Content-Disposition','attachment; filename="'+path.name+'"')
        self.end_headers()
        if not send:return
        with path.open('rb') as f:
            f.seek(lo)
            while lo<=hi:
                chunk=f.read(min(256*1024,hi-lo+1))
                if not chunk:break
                self.wfile.write(chunk)
                lo+=len(chunk)
ThreadingHTTPServer(('0.0.0.0',3000),Preview).serve_forever()
