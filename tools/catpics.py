# first pictures of each category, small: catpics.py N 'Category' ...
import sys,subprocess,re,html,urllib.parse,time,os
A='Mozilla/5.0 (compatible; photo-reference/1.0)'; N=int(sys.argv[1])
g=lambda u,o=None: subprocess.run(['curl','-sS','-m','25','-A',A,'-w','\n%{http_code}']+(['-o',o] if o else [])+[u],capture_output=True,text=True).stdout.rsplit('\n',1)
for c in sys.argv[2:]:
    t=g('https://commons.wikimedia.org/wiki/Category:'+urllib.parse.quote(c.replace(' ','_')))[0]
    f=[x for x in dict.fromkeys(html.unescape(urllib.parse.unquote(x)) for x in re.findall(r'href="/wiki/File:([^"]+)"',t)) if re.search(r'\.jpe?g$',x,re.I) and not re.search(r'lobby|inter|entr|sign|plaque|night|detail|sculp|plaza',x,re.I)][:N]
    for k,x in enumerate(f):
        o=f"tw/{re.sub('[^0-9A-Za-z]','',c)[:22]}_{k}.jpg"
        if os.path.exists(o): continue
        r=g('https://commons.wikimedia.org/w/thumb.php?f='+urllib.parse.quote(x)+'&w=500',o)[-1]
        if r!='200': os.remove(o); time.sleep(4)
        time.sleep(.7)
    print(c,len(t),len(f),flush=True); time.sleep(.5)
