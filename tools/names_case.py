"""Corrects the capitals of initials in the building files (Bmo Bank -> BMO Bank). usage: python3 tools/names_case.py [write]"""
import re, glob, sys, collections
W = {w.capitalize() if k is None else k: w for w, k in [(w, None) for w in 'BMO UCSF IBM YMCA UBS MUFG KPMG NYC HSBC DLA PNC RBC KPFF GHD WSP PCGR DSW CNN BBQ SVB CPMC SFCC CCSF HPC HR'.split()] + [('JPMorgan', 'Jpmorgan'), ('WeWork', 'Wework')]}
R = [(re.compile(r'(?<![\w@&])(' + '|'.join(W) + r')(?![\w@])'), lambda m: W[m[1]]), (re.compile(r"(?<=[a-z.-]) ?\bAi\b(?!\s+Beaut)|(?<=-)Ai\b"), lambda m: m[0].replace('Ai', 'ai' if m.string[m.start() - 1] == '.' or m[0][0] == '.' else 'AI')), (re.compile(r'(?<=\w) Dba (?=\S)'), lambda m: ' dba '), (re.compile(r'\bAtt(?= modification)'), lambda m: 'AT&T'),
     (re.compile(r'\b(Solon|Comms|Manpowergroup|Machine|Wessing|Investors) Us\b'), lambda m: m[1] + ' US'), (re.compile(r'\(Us\)'), lambda m: '(US)'), (re.compile(r'\bPg&e\b'), lambda m: 'PG&E'), (re.compile(r'(?<=, )Uk\b'), lambda m: 'UK')]
C = collections.Counter(); n = 0
for f in glob.glob('buildings/**/*.json', recursive=True):
    s = t = open(f).read()
    for r, g in R: t = r.sub(lambda m: (lambda o: (C.update([m.string[max(0, m.start() - 12):m.end() + 10].replace('\n', ' ') if o != m[0] else None]), o)[1])(g(m)), t)
    if t != s: n += 1; open(f, 'w').write(t) if 'write' in sys.argv else 0
C.pop(None, 0); print(n, 'files'); [print(v, k) for k, v in C.most_common(400 if '-v' in sys.argv else 130)]
