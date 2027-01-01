"""fill.js 和 fill.py 逐題比，並量 JavaScript 一題幾毫秒。題目檔放在暫存資料夾，不進版控。"""
import json, os, subprocess
import data as D, sim, cases as C, fill as F, math
Q = []
for h, sc, rm, cl, tm, _ in sim.jobs("test", []):
    q = C.question(h, rm, tm); q.pop("geo"); z = F.fill(q, cl); Q.append([q, cl, z["alloc"], z["p"], [x["p"] for x in z["pts"]], [x["r80"] for x in z["pts"]]])
f = os.path.join(D.TMP, "js_q.json"); json.dump(Q, open(f, "w"))
src = """const fs=require('fs'),Q=JSON.parse(fs.readFileSync(process.argv[1])),f=require(process.argv[2])(JSON.parse(fs.readFileSync(process.argv[3])));let bad=0,mx=0;const T=[];
for(const [q,cl] of Q.slice(0,200))f(q,cl);
for(const [q,cl,al,p,pts,r] of Q){const t=process.hrtime.bigint(),z=f(q,cl);T.push([Number(process.hrtime.bigint()-t)/1e6,q.on-q.shots.length]);const d=Math.max(...z.pts.map((x,i)=>Math.max(Math.hypot(x.p[0]-pts[i][0],x.p[1]-pts[i][1]),Math.abs(x.r80-r[i]))),Math.abs(z.p-p));mx=Math.max(mx,d);if(JSON.stringify(z.alloc)!==JSON.stringify(al)||d>1e-6)bad++;}
const q=(a,f)=>a.sort((x,y)=>x-y)[Math.floor((a.length-1)*f)];console.log('題',Q.length,'不一樣',bad,'最大差',mx);for(const n of [1,2,3,4,5,6]){const a=T.filter(t=>t[1]===n).map(t=>t[0]);if(a.length)console.log('少',n,'桿：',a.length,'題，中位',q(a,.5).toFixed(2),'ms，95%',q(a,.95).toFixed(2),'ms，最久',q(a,1).toFixed(2),'ms');}"""
print(subprocess.run(["node", "-e", src, f, os.path.join(D.HERE, "fill.js"), os.path.join(D.HERE, "params.json")], capture_output=True, text=True).stdout)
