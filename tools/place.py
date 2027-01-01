import hashlib,glob,shutil,os
want=dict(l.split() for l in open('/home/user/sf/tools/sha.txt'))
for f in glob.glob('/tmp/claude-tool-results/*/*blob*'):
    h=hashlib.sha256(open(f,'rb').read()).hexdigest()[:12]
    if h in want: shutil.copy(f,'/home/user/sf/site/'+want[h]); print('ok',want[h],os.path.getsize(f))
print('missing',[p for p in want.values() if not os.path.exists('/home/user/sf/site/'+p)])
