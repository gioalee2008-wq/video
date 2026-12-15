"""Check and index native PNGs. Export only if the entire timeline is available."""
import csv,hashlib,json,sys,subprocess as sp,io
from PIL import Image
from plan import CAPACITY_PRESETS,V,shots,offset
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def media(name):
    if name=='black':return 'Editorial cut'
    if name=='lane':return 'Entrance / village / rigged Visitor'
    if name=='mother':return 'Bedroom Approach / rigged Visitor / Sarah'
    if name=='memory':return 'Portrait / Sculta boy / locations.relative / candle'
    if offset(name)>=1260:return 'Sculta boy / locations.relative / landing'
    if name in ('footfall','contact'):return 'Bedroom Approach / Visitor / corrected grip'
    return 'Bedroom Approach / boy V2 / corrected grip / room'
def valid(path,idx,name,local,key,preset=None):
    try:
        d=json.loads(path.with_suffix('.json').read_text())
        if (d['index'],d['shot'],d['scene'],d['sha256'])!=(idx,name,key,sha(path)):return None
        if preset:
            width,height,maximum,minimum,threshold=CAPACITY_PRESETS[preset]
            spec=d['settings']
            if d['preset']!=preset or (spec['resolution'],spec['spp'],spec['minimum'],spec['threshold'])!=([width,height],maximum,minimum,threshold):return None
        else:
            width,height=720,1280
            if d['local']!=local:return None
        with Image.open(path) as im:
            if im.size!=(width,height) or im.mode!='RGB' or im.format!='PNG':return None
            im.verify()
        return d
    except (OSError,ValueError,KeyError,SyntaxError):return None

def index(preset=None):
    folder=V/'optimization'/preset if preset else V/'frames'
    manifest_folder=folder if preset else V
    manifest_folder.mkdir(parents=True,exist_ok=True)
    frames=[];rows=[];missing=0
    for j,(a,z,name,purpose) in enumerate(shots,1):
        path=V/'scenes'/(name+'.blend')
        key=sha(path) if name!='black' else ''
        qa=V/'qa'/('check-'+name+'.json')
        d=json.loads(qa.read_text()) if qa.exists() else {}
        checked=d.get('scene')==key and not d['missing'] and not d['eyes_open_after_midnight']
        total=0
        for i in range(a,z):
            local=i-offset(name)+1
            img=folder/name/f'{i:04}.png'
            item=valid(img,i,name,local,key,preset) if name!='black' else None
            if item:total+=1
            elif name!='black':missing+=1
            state='PNG' if item else ('CUT BLACK' if name=='black' else 'PENDING')
            frames.append([i,f'{i/30:.6f}',name,local,state,str(img.relative_to(V)) if key else '',item['sha256'] if item else ''])
        status='CUT' if not key else ('EVALUATED' if checked else 'STAGED')
        rows.append([f'S{j:02}',a,z-1,name,purpose,media(name),status,total,key])
    assert [r[0] for r in frames]==list(range(1800))
    for file,header,data in [('shots','id first last scene purpose assets status PNGs scene_sha256',rows),
                             ('frames','index seconds scene local state path sha256',frames)]:
        with (manifest_folder/(file+'.csv')).open('w') as out:
            w=csv.writer(out);w.writerow(header.split());w.writerows(data)
    print('Native PNGs',1794-missing,'pending',missing,'editorial black',6,'scenes evaluated',sum(r[6]=='EVALUATED' for r in rows))
    return frames,missing

def encode(frames,captioned,preset=None):
    folder=V/'optimization'/preset if preset else V
    width,height=CAPACITY_PRESETS[preset][:2] if preset else (720,1280)
    out=folder/('MIDNIGHT-review.mp4' if captioned else 'MIDNIGHT-clean.mp4')
    work=out.with_suffix('.pending.mp4')
    vf="scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"
    if captioned:
        vf+=","+"subtitles=audio/Dialogue.srt:force_style='FontName=DejaVu Sans,FontSize=14,Outline=1,Shadow=0.3,Alignment=2,MarginV=54,MarginL=12,MarginR=12'"
    cmd=['ffmpeg','-nostdin','-v','error','-xerror','-y','-f','image2pipe','-vcodec','png','-framerate','30','-i','pipe:0',
         '-i','audio/Mix.wav','-vf',vf,'-fps_mode','passthrough','-c:v','libx264','-preset','medium','-crf','16',
         '-color_primaries','bt709','-color_trc','bt709','-colorspace','bt709','-profile:v','high','-level','4.1',
         '-c:a','aac','-b:a','256k','-ar','48000','-movflags','+faststart',str(work)]
    black=io.BytesIO()
    Image.new('RGB',(width,height)).save(black,format='PNG')
    with sp.Popen(cmd,cwd=V,stdin=sp.PIPE) as proc:
        for i,_,name,_,state,path,digest in frames:
            data=black.getvalue() if state=='CUT BLACK' else (V/path).read_bytes()
            assert (name=='black' and i>=1794) or hashlib.sha256(data).hexdigest()==digest
            proc.stdin.write(data)
        proc.stdin.close()
        if proc.wait():raise RuntimeError(work)
    info=json.loads(sp.check_output(['ffprobe','-v','error','-show_streams','-of','json',str(work)]))
    v,a=info['streams']
    assert (v['width'],v['height'],v['nb_frames'],v['avg_frame_rate'],v['codec_name'],v['pix_fmt'])==(width,height,'1800','30/1','h264','yuv420p')
    assert float(v['duration'])==60 and a['codec_name']=='aac' and abs(float(a['duration'])-60)<.001
    sp.run(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(work),'-f','null','-'],check=True)
    work.replace(out)
if __name__=='__main__':
    options=set(sys.argv[1:])
    presets=options & {'adaptive','review540'}
    if len(presets)>1 or options-presets-{'export'}:
        sys.exit('Usage: finish.py [adaptive|review540] [export]')
    preset=next(iter(presets),None)
    frames,missing=index(preset)
    if 'export' in options:
        if missing:sys.exit('Incomplete picture. No export made.')
        for captioned in [False,True]:encode(frames,captioned,preset)
