import cv2,numpy as np,onnxruntime as ort
im=cv2.imread('/tmp/h.png');H,W=im.shape[:2]
crop=im[0:580,330:1200]
S=ort.InferenceSession('dl/isnet-anime.onnx');G=ort.InferenceSession('dl/isnet-general-use.onnx')
def run(s,a,mean):
    h,w=a.shape[:2];k=1024/max(h,w);r=cv2.resize(a,(int(w*k),int(h*k)));c=np.zeros((1024,1024,3),np.float32);y=(1024-r.shape[0])//2;x=(1024-r.shape[1])//2;c[y:y+r.shape[0],x:x+r.shape[1]]=r[...,::-1]/255.-mean
    o=s.run(None,{s.get_inputs()[0].name:c.transpose(2,0,1)[None].astype(np.float32)})[0][0,0];o=(o-o.min())/(o.max()-o.min());return cv2.resize(o[y:y+r.shape[0],x:x+r.shape[1]],(w,h))
a=run(S,crop,np.array([.485,.456,.406]));b=run(G,crop,.5)
for n,m in(('a',a),('b',b)):
    M=np.zeros((H,W),np.float32);M[0:580,330:1200]=m;np.save(f'seg_{n}.npy',M)
    v=im*M[...,None]+np.array([60,200,60])*(1-M[...,None]);cv2.imwrite(f'/tmp/seg_{n}.png',v[:,300:1250])
