import glob,os,re,subprocess,concurrent.futures as cf,tempfile
def one(f):
    t=f+'.txt'
    if len(re.sub(r'\s','',open(t).read()))>600: return
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(['pdftoppm','-r','170','-gray','-l','12',f,d+'/p'],capture_output=True); out=''
        for p in sorted(glob.glob(d+'/p*')): out+=subprocess.run(['tesseract',p,'-','--psm','4'],capture_output=True,text=True,env={**os.environ,'OMP_THREAD_LIMIT':'1'}).stdout+'\n\f'
    open(t,'w').write(out)
list(cf.ThreadPoolExecutor(4).map(one,glob.glob('/home/user/sf/raw/lm/*.pdf'))); print('done')
