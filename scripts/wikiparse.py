import re, os, glob, json
def find_templates(text, names):
    """return list of (name, body) for top-level template calls whose name in names; handles nesting"""
    out=[]; i=0
    while True:
        m=re.search(r'\{\{\s*(%s)\s*\n?'%'|'.join(re.escape(n) for n in names), text[i:])
        if not m: break
        start=i+m.start(); j=i+m.end(); depth=1
        while depth and j<len(text):
            if text.startswith('{{',j): depth+=1; j+=2
            elif text.startswith('}}',j): depth-=1; j+=2
            else: j+=1
        out.append((m.group(1), text[i+m.end():j-2])); i=j
    return out
def params(body):
    # split on top-level |
    parts=[];depth=0;cur='';k=0
    while k<len(body):
        if body.startswith('{{',k) or body.startswith('[[',k): depth+=1; cur+=body[k:k+2]; k+=2; continue
        if body.startswith('}}',k) or body.startswith(']]',k): depth-=1; cur+=body[k:k+2]; k+=2; continue
        c=body[k]
        if c=='|' and depth==0: parts.append(cur); cur=''
        else: cur+=c
        k+=1
    parts.append(cur)
    d={}
    for p in parts:
        if '=' in p:
            a,b=p.split('=',1); d[a.strip()]=b.strip()
    return d
ENEMY_T=['EnemyInfoboxBig','EnemyInfobox','DD EnemyInfobox','DD_EnemyInfobox']
def num(v):
    if v is None: return None
    m=re.search(r'-?[\d.]+', v.replace(',','.'))
    return float(m.group()) if m else None
def enemy_infoboxes(path):
    t=open(path).read()
    res=[]
    for name,body in find_templates(t, ENEMY_T):
        res.append(params(body))
    return res
if __name__=='__main__':
    import sys, collections
    pat=collections.Counter()
    for f in sorted(glob.glob(sys.argv[1]+'/*.wiki')):
        for p in enemy_infoboxes(f):
            keys=tuple(sorted(k for k in p if re.match(r'(stun|blight|bleed|debuff|mov)[A-Z]?$',k)))
            suf=''.join(sorted({k[len(re.match(r'[a-z]+',k).group()):] or '_' for k in keys}))
            pat[suf]+=1
            print(os.path.basename(f)[:-5][:35].ljust(36), p.get('name','')[:25].ljust(26), suf.ljust(5), {k:p[k] for k in keys if k.startswith('stun')})
    print(pat)
