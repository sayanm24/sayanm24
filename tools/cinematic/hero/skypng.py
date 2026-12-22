import numpy as np,cv2
a=np.fromfile('sky_cam.raw','<f4').reshape(642,1920,3);x=a*(2.51*a+.03)/(a*(2.43*a+.59)+.14);cv2.imwrite('/tmp/sky.png',(np.clip(x,0,1)**(1/2.2)*255)[...,::-1].astype(np.uint8))
e=np.fromfile('sky_env.raw','<f4').reshape(1024,2048,3);cv2.imwrite('sky_env.hdr',e[...,::-1])
