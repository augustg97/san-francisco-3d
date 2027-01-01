import sys,subprocess,re,html,urllib.parse,time
A='Mozilla/5.0 (compatible; photo-reference/1.0)'
for c in sys.argv[1:]:
    t=subprocess.run(['curl','-sS','-A',A,'https://commons.wikimedia.org/wiki/Category:'+urllib.parse.quote(c.replace(' ','_'))],capture_output=True,text=True).stdout
    f=list(dict.fromkeys(html.unescape(urllib.parse.unquote(x)).replace('_',' ') for x in re.findall(r'href="/wiki/File:([^"]+)"',t))); s=list(dict.fromkeys(html.unescape(urllib.parse.unquote(x)).replace('_',' ') for x in re.findall(r'href="/wiki/Category:([^"]+)"',t)))
    print('##',c,len(t),len(f)); print(' | '.join(f)[:2600]); print('  sub:',' | '.join(s)[:1500]); time.sleep(1.5)
