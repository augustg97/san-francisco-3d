# reference photos: python cm.py search 'words' ... | get key 'File name' width
import sys,json,urllib.parse,subprocess,time
A='Mozilla/5.0 (compatible; photo-reference/1.0)'
def cu(u,o=None):
    for k in range(4):
        r=subprocess.run(['curl','-sS','-A',A,'-w','\n%{http_code}']+(['-o',o] if o else [])+[u],capture_output=True,text=True).stdout.rsplit('\n',1)
        if r[-1]=='200': return r[0]
        time.sleep(6+6*k)
    return None
if sys.argv[1]=='search':
    for q in sys.argv[2:]:
        d=cu('https://commons.wikimedia.org/w/api.php?'+urllib.parse.urlencode(dict(action='query',format='json',list='search',srsearch=q,srnamespace=6,srlimit=14))); 
        print('##',q); print(' | '.join(m['title'][5:] for m in json.loads(d)['query']['search']) if d else 'FAILED'); time.sleep(1)
else:
    a=sys.argv[2:]
    for k,f in zip(a[::2],a[1::2]):
        for w in(1280,1024,960,800,640):
            r=cu('https://commons.wikimedia.org/w/thumb.php?f='+urllib.parse.quote(f.replace(' ','_'))+f'&w={w}',k+'.jpg')
            if r is not None: break
        print(k,'ok' if r is not None else 'FAIL',w); time.sleep(1)
