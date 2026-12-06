import ast
import json,csv,pathlib,hashlib,collections,importlib.util,sys
import numpy as np
import math,types
def binomtest(k,n,p=.5):
 m=min(k,n-k)
 log_terms=[math.lgamma(n+1)-math.lgamma(j+1)-math.lgamma(n-j+1)-n*math.log(2) for j in range(m+1)]
 return types.SimpleNamespace(pvalue=min(1.,2*sum(math.exp(v) for v in log_terms)))
def roc_auc_score(y,s):
 y=np.asarray(y,dtype=bool);s=np.asarray(s)
 order=np.argsort(s,kind="stable");ss=s[order];ranks=np.empty(len(s),float)
 a=0
 while a<len(s):
  b=a+1
  while b<len(s) and ss[b]==ss[a]:b+=1
  ranks[order[a:b]]=(a+1+b)/2
  a=b
 n1=int(y.sum());n0=len(y)-n1
 return float((ranks[y].sum()-n1*(n1+1)/2)/(n1*n0))

B=pathlib.Path(__file__).resolve().parent/"source"; O=B.parent/"audit"; O.mkdir(exist_ok=True)
def jl(p): return [json.loads(x) for x in p.read_text(encoding="utf8").splitlines() if x.strip()]
cases={x["id"]:x for x in jl(B/"raw/cases.jsonl")}; ids=sorted(cases); n=len(ids)
d=json.loads((B/"raw/disease_list_255.json").read_text())["diseases"]; di={x:i for i,x in enumerate(d)}
gold=np.array([di[cases[i]["gold_category"]] for i in ids])
catch=np.array([cases[i]["gold_category"].startswith("Other specified") or cases[i]["gold_category"] in ("Benign tumor, other specified","Benign skin tumor or nevus, other specified") for i in ids])
def ci(x,n):
 p=x/n; z=1.95996398454; den=1+z*z/n; m=(p+z*z/(2*n))/den; h=z*np.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
 return [float(m-h),float(m+h)]
def ece(conf,y):
 bins=[]; s=0
 for j in range(10):
  m=(conf>=0 if j==0 else conf>j/10)&(conf<=(j+1)/10)
  if m.any():
   a=float(y[m].mean()); c=float(conf[m].mean()); s+=m.mean()*abs(a-c);bins.append({"n":int(m.sum()),"mean_conf":c,"accuracy":a})
 return float(s),bins
def load(p):
 rows=jl(p); rr={}
 for r in rows:
  key=r.get("case_id",r.get("id"))
  if r.get("status","ok")=="ok":rr[key]=r
  else:rr.setdefault(key,r)
 return rows,rr
metrics={}; per={}; details={}; arrays={}
files=[("A","pilot_A.jsonl","choice"),("B","pilot_B.jsonl","noul")]
files += [(p.stem,p.name,"choice" if "choice" in p.stem else "noul") for p in sorted((B/"raw").glob("E_*.jsonl")) if "_download" not in p.stem]
for arm,fn,fmt in files:
 rows,rr=load(B/"raw"/fn); P=np.zeros((n,len(d))); present=np.zeros(n,bool); missing_keys=0
 for ri,cid in enumerate(ids):
  r=rr.get(cid,{})
  if r.get("status")!="ok":continue
  present[ri]=True
  if fmt=="choice":
   probs=r["answers"]["dx_choice255"]["probabilities"]; missing_keys+=len(set(d)-set(probs));P[ri]=[probs.get(x,np.nan) for x in d]
  else:P[ri]=[r["answers"][f"dx_{j:03d}"]["noul"] for j in range(len(d))]
 pg=P[np.arange(n),gold]; greater=(P>pg[:,None]).sum(1); equal=(P==pg[:,None]).sum(1)
 mid=1+greater+(equal-1)/2
 rank=1.0+greater+((P==pg[:,None]) & (np.arange(len(d))[None,:]<gold[:,None])).sum(1)
 mid[~present]=np.inf;rank[~present]=np.inf
 y=rank==1; chosen=np.argmax(P,axis=1)
 M={"arm":arm,"format":fmt,"n":n,"n_ok":int(present.sum()),"duplicate_records":len(rows)-len(rr),"missing_keys":missing_keys,
 "sum_min":float(P.sum(1).min()),"sum_max":float(P.sum(1).max()),"sum_mean":float(P.sum(1).mean()),"gold_zero":int((pg==0).sum()),
 "top_ties":int(((P==P.max(1)[:,None]).sum(1)>1).sum()),"median_list_rank":float(np.median(rank)),"median_midrank":float(np.median(mid))}
 for rule,rv in [("list",rank),("mid",mid),("optimistic",greater+1),("worst",greater+equal)]:
  for k in (1,3,5,10):
   x=int(((rv<=k)&present).sum());M[f"{rule}_top{k}_count"]=x;M[f"{rule}_top{k}"]=x/n;M[f"{rule}_top{k}_ci"]=ci(x,n)
 Y=np.eye(len(d))[gold]
 if fmt=="choice":
  conf=P.max(1);ec,bins=ece(conf,y)
  M.update(ece=ec,mean_conf=float(conf.mean()),brier=float(((P-Y)**2).sum(1).mean()),logloss_capped_005=float(-np.log(np.clip(pg,.005,1)).mean()),logloss_capped_1e15=float(-np.log(np.clip(pg,1e-15,1)).mean()))
  details[arm]={"bins":bins}
  for sub,mask in [("named",~catch),("catch",catch)]:
   M[sub+"_n"]=int(mask.sum());M[sub+"_list_top1"]=float(y[mask].mean());M[sub+"_mid_top1"]=float((mid[mask]<=1).mean());M[sub+"_ece"]=ece(conf[mask],y[mask])[0]
 else:
  aucs=[roc_auc_score(gold==j,P[:,j]) for j in range(len(d)) if 0<(gold==j).sum()<n]
  M["auroc"]=float(np.mean(aucs));M["auroc_categories"]=len(aucs);M["binary_brier"]=float(((P-Y)**2).mean())
 metrics[arm]=M;per[arm]={"list":y,"mid":mid<=1,"top10":rank<=10};arrays[arm]=P
# Generative arms: independently parse original responses, preserving original ranks and invalid entries.
for p in sorted((B/"raw").glob("D_*.jsonl")):
 if any(t in p.stem for t in ("_parsed","_failed","_partial","_vm32","_envcheck","_combined")):continue
 rows,rr=load(p); fmt="D2" if p.stem.endswith("D2") else "D1"
 gr=[];valid=[];failed=[];confs=[];usage=[];dupes=0
 for cid in ids:
  r=rr.get(cid,{});s=r.get("response_text","")
  try:
   a=s.index("[");b=s.rindex("]");arr=json.loads(s[a:b+1]);assert isinstance(arr,list);ok=True
  except Exception:arr=[];ok=False
  names=[v if isinstance(v,str) else v.get("disease") if isinstance(v,dict) else None for v in arr[:10]]
  ranks=[v if v in di else None for v in names]
  g=cases[cid]["gold_category"];gr.append(ranks.index(g)+1 if g in ranks else np.inf); valid.append(sum(v is not None for v in ranks));failed.append(not ok)
  dupes+=int(len([v for v in ranks if v is not None])>len(set(v for v in ranks if v is not None)))
  if fmt=="D2":
   pp=arr[0].get("probability") if arr and isinstance(arr[0],dict) else None
   confs.append(pp if isinstance(pp,(int,float)) and not isinstance(pp,bool) and 0<=pp<=1 else np.nan)
  usage.append(r.get("usage",{}))
 gr=np.array(gr);y=gr==1
 M={"arm":p.stem,"format":fmt,"n":n,"parse_failures":sum(failed),"full10_valid":sum(v==10 for v in valid),"inlist_item_rate":sum(valid)/(10*n),"cases_duplicate_names":dupes}
 for k in (1,3,5,10):
  x=int((gr<=k).sum());M[f"list_top{k}_count"]=x;M[f"list_top{k}"]=x/n;M[f"list_top{k}_ci"]=ci(x,n)
 if fmt=="D2":
  conf=np.array(confs);mask=np.isfinite(conf);ec,bins=ece(conf[mask],y[mask]);M.update(ece=ec,mean_conf=float(conf[mask].mean()),probability_valid_n=int(mask.sum()));details[p.stem]={"bins":bins}
 for sub,mask in [("named",~catch),("catch",catch)]:M[sub+"_n"]=int(mask.sum());M[sub+"_list_top1"]=float(y[mask].mean())
 M["prompt_tokens_max"]=max((u.get("tokens_evaluated") or u.get("prompt_n") or 0 for u in usage),default=0)
 M["output_tokens_max"]=max((u.get("tokens_predicted") or u.get("predicted_n") or 0 for u in usage),default=0)
 metrics[p.stem]=M;per[p.stem]={"list":y,"mid":y,"top10":gr<=10}
 pp=B/"raw"/(p.stem+"_parsed.jsonl")
 if pp.exists():
  saved={r["case_id"]:r for r in jl(pp)}
  M["saved_parser_top1_mismatches"]=sum(bool(saved[i]["top1"])!=bool(y[j]) for j,i in enumerate(ids))
# Original four-choice selected option.
_,cr=load(B/"raw/pilot_C.jsonl");cy=np.array([cr[i]["answers"]["dx_mcq4"]["choice"]==cases[i]["right_option_text"] for i in ids])
metrics["C"]={"n":n,"list_top1_count":int(cy.sum()),"list_top1":float(cy.mean()),"list_top1_ci":ci(int(cy.sum()),n)}
# Paired inference under both definitions. Newcombe paired Wilson interval, same estimator as supplied files.
def paired(x,y):
 n11=int((x&y).sum());n10=int((x&~y).sum());n01=int((~x&y).sum());n00=int((~x&~y).sum());N=len(x);px=x.mean();py=y.mean()
 l1,u1=ci(int(x.sum()),N);l2,u2=ci(int(y.sum()),N)
 den=np.sqrt(float((n11+n10)*(n01+n00)*(n11+n01)*(n10+n00)));r=(n11*n00-n10*n01)/den if den else 0
 lo=px-py-np.sqrt(max(0,(px-l1)**2+(u2-py)**2-2*r*(px-l1)*(u2-py)))
 hi=px-py+np.sqrt(max(0,(u1-px)**2+(py-l2)**2-2*r*(u1-px)*(py-l2)))
 return {"x_correct":int(x.sum()),"y_correct":int(y.sum()),"x_only":n10,"y_only":n01,"diff":float(px-py),"ci95":[float(lo),float(hi)],"p":float(binomtest(n10,n10+n01,.5).pvalue) if n10+n01 else 1.0}
pairs={}
for rule in ("list","mid"):
 rows=[]
 for a,b in [("A","B"),("D_gpt_D1","A"),("D_claude_D1","A"),("D_gemini_D1","A"),("D_local_qwen25_7b_D1","A")]:
  rows.append({"comparison":a+" vs "+b,**paired(per[a][rule],per[b][rule])})
 order=np.argsort([r["p"] for r in rows]);last=0
 for j,i in enumerate(order):last=max(last,min(1,rows[i]["p"]*(len(rows)-j)));rows[i]["holm_p"]=last
 pairs[rule]=rows
(O/"metrics.json").write_text(json.dumps(metrics,indent=2),encoding="utf8")
(O/"paired.json").write_text(json.dumps(pairs,indent=2),encoding="utf8")
(O/"calibration_bins.json").write_text(json.dumps(details,indent=2),encoding="utf8")
keys=sorted(set().union(*(r.keys() for r in metrics.values())))
with (O/"metrics.csv").open("w",encoding="utf-8-sig",newline="") as f:
 w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(metrics.values())

from scipy.stats import binomtest as sb

for rule in pairs:
 for r in pairs[rule]:
  p=sb(r["x_only"],r["x_only"]+r["y_only"]).pvalue
  assert abs(p-r["p"])<max(1e-90,p*1e-9)
# Save portable numeric cache for figures, subgroup checks, and calibration uncertainty.
cache={}
for arm,data in per.items():
 cache[arm]={k:v.astype(int).tolist() for k,v in data.items()}
 if arm in arrays:
  P=arrays[arm];pg=P[np.arange(n),gold];mid=1+(P>pg[:,None]).sum(1)+((P==pg[:,None]).sum(1)-1)/2
  cache[arm]["mid10"]=(mid<=10).astype(int).tolist()
  if metrics[arm]["format"]=="choice":cache[arm]["conf"]=P.max(1).tolist()
 elif arm.endswith("D2"):
  _,rr=load(B/"raw"/(arm+".jsonl"));conf=[]
  for cid in ids:
   s=rr[cid]["response_text"];a=json.loads(s[s.index("["):s.rindex("]")+1]);conf.append(a[0]["probability"])
  cache[arm]["conf"]=conf
# Seeded, post hoc case-bootstrap confidence intervals for top-label ECE.
rng=np.random.default_rng(20261203);idx=rng.integers(0,n,size=(2000,n))
for arm,row in cache.items():
 if "conf" not in row:continue
 conf=np.asarray(row["conf"]);y=np.asarray(row["list"]);cb=conf[idx];yb=y[idx];s=np.zeros(len(idx))
 for j in range(10):
  mask=(cb>=0 if j==0 else cb>j/10)&(cb<=(j+1)/10)
  s+=np.abs(np.where(mask,yb-cb,0).sum(1))/n
 metrics[arm]["ece_bootstrap_ci95"]=np.quantile(s,[.025,.975]).tolist()
# Complete strata under declared rank rules, including exact catch-all definition.
sub=[]
for arm,row in cache.items():
 rule="mid" if arm in ("A","B") else "list";r10="mid10" if arm in ("A","B") else "top10"
 for sn,mask in [("Named",~catch),("Catch-all",catch)]:
  y=np.asarray(row[rule],bool)[mask];y10=np.asarray(row[r10],bool)[mask]
  sub.append({"arm":arm,"stratum":sn,"n":int(mask.sum()),"correct1":int(y.sum()),"correct10":int(y10.sum()),"top1":float(y.mean()),"ci95":ci(int(y.sum()),len(y)),"top10":float(y10.mean())})
# Source analyst-defined organ group dictionary, not a new scheme.
tree=ast.parse((B/"scripts/stratified.py").read_text(encoding="utf8"))
systems=next(ast.literal_eval(node.value) for node in tree.body if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=="SYSTEMS" for t in node.targets))
cat_sys={cat:system for system,cats in systems.items() for cat in cats}
organ=[]
for system in systems:
 mask=np.array([cat_sys.get(cases[i]["gold_category"])==system for i in ids])
 if not mask.any():continue
 row={"system":system,"n":int(mask.sum()),"catch_n":int(catch[mask].sum())}
 for arm in ("A","B","D_gpt_D1","D_claude_D1","D_gemini_D1"):
  rule="mid" if arm in ("A","B") else "list";y=np.asarray(cache[arm][rule])[mask];row[arm]=int(y.sum())
 organ.append(row)
assert sum(x["n"] for x in organ)==n
# Four-option reconstruction: never relabel the lost-map aggregate as reproduced.
gm={r["original_diagnosis"]:r["final_category"] for r in csv.DictReader((B/"raw/mapping_table.csv").open(encoding="utf-8-sig"))}
dr={r["chosen_string"]:r["mapped_category"] for r in csv.DictReader((B/"raw/distractor_mapping_chosen_wrong_reconstructed.csv").open(encoding="utf-8-sig"))}
recon=0
for cid in ids:
 chosen=cr[cid]["answers"]["dx_mcq4"]["choice"];mapped=gm[chosen] if chosen==cases[cid]["right_option_text"] else dr[chosen]
 recon+=mapped==cases[cid]["gold_category"]
phone=jl(B/"raw/D_iphone_qwen25_3b_D1_parsed.jsonl")
phone_summary={"n":len(phone),"top1":sum(x["top1"] for x in phone),"top10":sum(x["top10"] for x in phone),"parse_status":dict(collections.Counter(x["parse_status"] for x in phone)),"invalid_items":sum(x["n_invalid_items"] for x in phone),"valid_ranks":sum(x["n_valid_ranks"] for x in phone)}
out={"subgroups":sub,"organ":organ,"coarse_reconstructed":recon,"coarse_original_unreproduced":738,"phone":phone_summary}
(O/"extra.json").write_text(json.dumps(out,indent=2),encoding="utf8")
(O/"per_case_cache.json").write_text(json.dumps(cache),encoding="utf8")
(O/"metrics.json").write_text(json.dumps(metrics,indent=2),encoding="utf8")

print("Recalculation complete. Results are in audit/. No model/API calls were made.")
