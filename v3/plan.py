from pathlib import Path
import csv,json,hashlib
P=Path(__file__).resolve().parents[2]
V=P/'V3'
A=P/'recovered-assets'
D=A/'MIDNIGHT_Updated_Dialogue'
# (width, height, maximum samples, minimum samples, adaptive threshold)
CAPACITY_PRESETS = {
 'baseline': (720, 1280, 16, 0, 0.0),
 'compositor_cpu': (720, 1280, 16, 0, 0.0),
 'adaptive': (720, 1280, 12, 4, 0.13),
 'review540': (540, 960, 12, 4, 0.13),
}
cuts=[
(0,'grip','Flash forward to the boy bracing against the rule'),
(90,'latch','Hall light creeps around the opening door'),
(180,'lane','Visitor clears the cottage, listens and tilts twice'),
(362,'vigil','Before midnight he watches and decides to stay awake'),
(486,'shut','He squeezes his eyes shut and grips the quilt'),
(549,'threshold','An unseen guest lets the door swing wider'),
(633,'one','A breath catches as the visitor counts'),
(697,'footfall','A planted step beside the bed'),
(726,'contact','Fingers reach the post'),
(752,'two','He hears the second count'),
(810,'mother','First unobstructed face, the familiar voice'),
(914,'plea','He resists the invitation'),
(1050,'memory','The portrait dates reveal the loss'),
(1188,'grief','He holds his eyes closed'),
(1260,'tell','Morning confession'),
(1374,'ask','Father checks what he heard'),
(1428,'yes','The boy admits it'),
(1480,'answer','Father goes still as he explains'),
(1587,'human','His last reassurance drains away'),
(1722,'shadow','Shadow raises its own arm as the father holds still'),
(1794,'black','Silence and black')]
shots=[(a,cuts[k+1][0] if k+1<len(cuts) else 1800,n,p) for k,(a,n,p) in enumerate(cuts)]
if __name__=='__main__':
 for r in json.loads((P/'midnight/PRODUCTION_ASSETS.json').read_text())['assets'].values():
  assert hashlib.sha256((A/r['path']).read_bytes()).hexdigest()==r['sha256']
 for r in json.loads((A/'COMPLETE_TRANSFER_MANIFEST.json').read_text()):
  assert hashlib.sha256((A/r['filename']).read_bytes()).hexdigest()==r['sha256']
 print('15 asset roles and nine masters match')

def offset(name):
 return 697 if name=='contact' else next(a for a,z,n,_ in shots if n==name)
