import sys
from ultralytics import YOLO
name=sys.argv[1]; ep=int(sys.argv[2]); init=sys.argv[3]; sz=int(sys.argv[4])
m=YOLO('yolo11s.yaml').load(init) if 'yoloe' in init else YOLO(init)
m.train(freeze=int(sys.argv[6]) if len(sys.argv)>6 else None,data='/home/user/sf/raw/ds/d.yaml',epochs=ep,imgsz=sz,batch=4,device='cpu',workers=1,project='/home/user/sf/raw/ml/run',name=name,exist_ok=True,optimizer='AdamW',lr0=float(sys.argv[5]) if len(sys.argv)>5 else .0015,lrf=.05,warmup_epochs=2,mosaic=.6,close_mosaic=8,scale=.4,translate=.1,fliplr=.5,hsv_h=.02,hsv_s=.5,hsv_v=.5,degrees=1.5,shear=1,cos_lr=True,plots=False,val=True,cache='ram')
