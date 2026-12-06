import pathlib,sys,json,csv,hashlib,collections
W=pathlib.Path(__file__).resolve().parent
import numpy as np
from scipy.stats import binomtest as scipy_binomtest
O=W/'subset_recalculated'; O.mkdir(exist_ok=True)
# Reparse the retained responses using the independently checked 3 December scorer.
# Execute only its data-reading and statistical function definitions; no API calls.
ns={'__file__':str(W/'recalculate.py')}
exec(compile((W/'recalculate.py').read_text(encoding='utf8').split('pairs={}')[0],str(W/'recalculate.py'),'exec'),ns)
cases,ids,per,arrays,metrics=[ns[k] for k in ['cases','ids','per','arrays','metrics']]
gold,catch=ns['gold'],ns['catch']
labels=json.loads((W/'arm_labels.json').read_text())
maskfile=W/'KS_subset_case_masks.csv'
with maskfile.open(encoding='utf-8-sig',newline='') as f:
 maskrows={int(r['case_id']):r for r in csv.DictReader(f)}
assert set(maskrows)==set(ids)
assert all(r[k] in ('0','1') for r in maskrows.values() for k in ('include_S1','include_S2'))
masks={'All':np.ones(915,dtype=bool),'S1':np.array([maskrows[i]['include_S1']=='1' for i in ids]),'S2':np.array([maskrows[i]['include_S2']=='1' for i in ids])}
assert np.all(~masks['S2']|masks['S1'])
assert [int(x.sum()) for x in masks.values()]==[915,882,864]
old=json.loads((W/'audited_results/metrics.json').read_text())
rows=[]; by={}; all_results={}
for label,a in labels['arms']:
 for k in ['list_top1_count','list_top10_count']:
  assert metrics[a][k]==old[a][k],(a,k)
 rule='mid' if a in ('A','B') else 'list'
 y=per[a][rule]
 if a in ('A','B'):
  P=arrays[a];pg=P[np.arange(915),gold];mid=1+(P>pg[:,None]).sum(1)+((P==pg[:,None]).sum(1)-1)/2
  y10=mid<=10
 else:y10=per[a]['top10']
 by[a]={}
 for sn,mask in masks.items():
  N=int(mask.sum());c=int(y[mask].sum());t=int(y10[mask].sum())
  v={'arm':a,'label':label,'set':sn,'n':N,'top1_count':c,'top1':float(c/N),'top1_ci':ns['ci'](c,N),'top10_count':t,'top10':float(t/N),'top10_ci':ns['ci'](t,N),'top1_rule':rule}
  v['change_pp']=100*(v['top1']-old[a][rule+'_top1'])
  v['list_top1_count']=int(per[a]['list'][mask].sum());v['list_top1']=float(per[a]['list'][mask].mean())
  rows.append(v);by[a][sn]=v
pairs={}
for sn,mask in masks.items():
 pp=[]
 for a,b in [('A','B'),('D_gpt_D1','A'),('D_claude_D1','A'),('D_gemini_D1','A'),('D_local_qwen25_7b_D1','A')]:
  r={'comparison':a+' vs '+b,'n':int(mask.sum()),**ns['paired'](per[a]['list'][mask],per[b]['list'][mask])}
  assert abs(r['p']-scipy_binomtest(r['x_only'],r['x_only']+r['y_only']).pvalue)<max(1e-90,r['p']*1e-9)
  pp.append(r)
 last=0
 for j,i in enumerate(np.argsort([r['p'] for r in pp])):
  last=max(last,min(1,pp[i]['p']*(len(pp)-j)));pp[i]['holm_p']=last
 pairs[sn]=pp
reversals={}; ties={}
for sn in ['S1','S2']:
 rev=[];ti=[]
 arms=[a for _,a in labels['arms']]
 for i,a in enumerate(arms):
  for b in arms[i+1:]:
   v=by[a]['All']['top1']-by[b]['All']['top1'];w=by[a][sn]['top1']-by[b][sn]['top1']
   if v*w<0:rev.append([a,b])
   if (v==0)!=(w==0):ti.append([a,b,'baseline_tie' if v==0 else 'subset_tie'])
 reversals[sn]=rev;ties[sn]=ti
choice_diffs={sn:[{'model':label,'diff_pp':100*(by[a][sn]['list_top1']-by[b][sn]['list_top1'])} for label,a,b in labels['decision']] for sn in masks}
summary={'n':{k:int(v.sum()) for k,v in masks.items()},'excluded_catch':{k:int((~v&catch).sum()) for k,v in masks.items()},'max_abs_change':max(abs(r['change_pp']) for r in rows),'range_change':{sn:[min(r['change_pp'] for r in rows if r['set']==sn),max(r['change_pp'] for r in rows if r['set']==sn)] for sn in ['S1','S2']},'reversals':reversals,'ties':ties,'choice_diffs':choice_diffs,'raw_arms_reproduced':len(by),'mask_sha256':hashlib.sha256(maskfile.read_bytes()).hexdigest()}
result={'summary':summary,'arms':rows,'pairs':pairs}
(O/'KS_subset_complete.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
for name,data in [('KS_subset_all_33_arms.csv',rows),('KS_subset_paired_comparisons.csv',[{'set':sn,**r} for sn,rr in pairs.items() for r in rr])]:
 with (O/name).open('w',encoding='utf-8-sig',newline='') as f:
  wr=csv.DictWriter(f,fieldnames=list(data[0]));wr.writeheader();wr.writerows(data)
# Compare every numeric result with the author-review release.
expected=json.loads((W/'subset_results/KS_subset_complete.json').read_text(encoding='utf8'))
assert result['arms']==expected['arms'], 'Arm results differ from the released table'
assert result['pairs']==expected['pairs'], 'Paired results differ from the released table'
for k in ['n','excluded_catch','range_change','reversals','ties','choice_diffs','raw_arms_reproduced']:
 assert result['summary'][k]==expected['summary'][k], k
print('PASS: 99 arm/set rows and 15 paired comparisons reproduced; no model or API calls.')
