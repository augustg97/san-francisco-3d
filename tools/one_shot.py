import json,os,subprocess,sys
W,H=os.environ.get('W','1200'),os.environ.get('H','720')
st=[{"until":"App.B.length>1800&&!document.querySelector('#load')"},{"js":"App.noAdapt=1;document.body.classList.add('shut');App.resize();0"},{"until":"App.real&&App.real.on||App.plain"},{"until":"App.plain||App.real.fr.ok"}]
for i in range(1,len(sys.argv),2): st+=[{"js":sys.argv[i+1],"wait":6000},{"out":f"/tmp/s/{sys.argv[i]}.png"}]
r=subprocess.run(['node','shot.js',json.dumps(st)],cwd='/home/user/sf/tools',capture_output=True,text=True,timeout=int(os.environ.get('T','400')),env={**os.environ,'NODE_PATH':subprocess.getoutput('npm root -g'),'W':W,'H':H}); print("\n".join(l for l in r.stdout.split("\n") if "useProgram" not in l)[:2500],r.stderr[-600:])
