import json,sys,glob
for f in sorted(sys.argv[1:]):
    try: d=json.load(open(f))
    except Exception as e: print(f,'ERR',e); continue
    print('==',f,'errors',d.get('errors'))
    for i,s in enumerate(d['shots']):
        t=s.get('tj') or {}; tm=t.get('tm') or {}; p=tm.get('parts') or {}
        print(' ',i+1,'yd',t.get('yd'),t.get('trust'),'seen',t.get('seen'),'| all',tm.get('all'),'decode',tm.get('decode'),'tee',tm.get('tee'),'run',tm.get('run'),'more',tm.get('more'),'run2',tm.get('run2'),'| parts',{k:v for k,v in p.items() if k not in('fp','fd')},'fd',p.get('fd'),'fp',p.get('fp'),'p2',tm.get('p2'),'fc',(tm.get('fc') or {}).get('ms'),'dec',tm.get('dec'))
