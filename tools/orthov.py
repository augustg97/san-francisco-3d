import sys; from PIL import Image; Image.MAX_IMAGE_PIXELS=None
o=Image.open('/home/user/sf/raw/ortho.png'); k=8192/3100
def c(x,y,r): return o.crop((int((x-r+1400)*k),int((1180-y-r)*k),int((x+r+1400)*k),int((1180-y+r)*k))).resize((800,800))
s=Image.new('RGB',(1600,800)); s.paste(c(*map(float,sys.argv[1].split(','))),(0,0)); s.paste(c(*map(float,sys.argv[2].split(','))),(800,0)); s.save('/tmp/ri.png')
