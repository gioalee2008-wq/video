import cv2 as c,numpy as np,sys,json
from pathlib import Path
cap=c.VideoCapture(sys.argv[1]);fps=cap.get(5);prev=None;rows=[];ts=[]
while True:
 ok,im=cap.read()
 if not ok: break
 gray=c.cvtColor(im,c.COLOR_BGR2GRAY);ts.append(cap.get(0))
 if prev is not None:
  flow=c.calcOpticalFlowFarneback(gray,prev,None,.5,3,19,3,5,1.2,0)
  y,x=np.indices(gray.shape,dtype='float32')
  err=c.absdiff(gray,c.remap(prev,x+flow[:,:,0],y+flow[:,:,1],c.INTER_LINEAR,borderMode=c.BORDER_REPLICATE))
  rows.append([float(np.median(np.linalg.norm(flow,axis=2))),float(err.mean()),float(np.mean(err>12)),float(gray.mean())])
 prev=gray
print(len(ts),fps,np.round(np.percentile(np.diff(ts),[0,100]),2),np.round(np.percentile(rows,[0,50,100],axis=0),4))
Path('../V3/qa/lane-diagnostic.json').write_text(json.dumps(dict(fps=fps,timestamps_ms=ts,columns=['median flow px','warped mean luma error','fraction residual >12','mean luma'],values=rows)))
