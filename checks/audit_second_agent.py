import csv, json, datetime as dt
from collections import defaultdict as dd
import os; B=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', '')
def L(n): return list(csv.DictReader(open(B+n)))
d=dt.date.fromisoformat; M=1e6
P={r['parameter']:r['value'] for r in L('Policy.csv')}
buf=float(P['MinCashBuffer']); rcc=float(P['RCCommitted']); op=float(P['OpeningCash']); asof=d(P['AsOfWeek']); ow=d(P['OpeningWeek'])
dirn={r['category_key']:r['direction'] for r in L('DimCategory.csv')}
name={r['category_key']:r['category'] for r in L('DimCategory.csv')}
s=lambda k: 1 if dirn[k]=='Receipt' else -1
cf=L('FactCashFlow.csv'); ctrl=json.load(open(B+'control_totals.json'))
print('rows cf',len(cf),'cats in cf',sorted({r['category_key'] for r in cf}-set(dirn)))
# 1 closes
A=dd(float); rec=dd(float); pay=dd(float)
for r in cf:
    w=d(r['week_end']); a=float(r['amount_rm']); k=r['category_key']
    assert a>=0; A[(w,k)]+=a
    (rec if s(k)>0 else pay)[w]+=a
weeks=sorted(set(rec)|set(pay))
# contiguity
allw=[ow+dt.timedelta(weeks=i) for i in range(1,(asof-ow).days//7+1)]
print('weeks',len(weeks),'contig',weeks==allw, weeks[0], weeks[-1], 'any after asof', any(w>asof for w in weeks))
bal=op; close={}; mism=0
cw={c['week_end']:c for c in ctrl['weeks']}
for w in allw:
    o=bal; bal=o+rec[w]-pay[w]; close[w]=bal
    c=cw[w.isoformat()]
    if abs(c['opening']-o)>0.5 or abs(c['receipts']-rec[w])>0.5 or abs(c['payments']-pay[w])>0.5 or abs(c['closing']-bal)>0.5: mism+=1
print('ctrl mismatches',mism,'of',len(allw),'closing',bal, ctrl['closing_asof'], 'rec tot',sum(rec.values())-ctrl['receipts_total'],'pay tot',sum(pay.values())-ctrl['payments_total'])
print('hist min close', min(close.values())/M, min(close,key=close.get))
bb=dd(float); neg=[]; nacc=dd(int)
for r in L('FactBankBalance.csv'):
    w=d(r['week_end']); bb[w]+=float(r['balance_rm']); nacc[w]+=1
    if float(r['balance_rm'])<0: neg.append(r)
bm=[w for w in allw if abs(bb[w]-close[w])>0.5]
print('bank weeks',len(bb),'mismatch',len(bm),'neg accounts',len(neg),'acc/week',set(nacc.values()), 'max abs diff', max(abs(bb[w]-close[w]) for w in allw))
# 2
cash=close[asof]
rc={d(r['week_end']):float(r['drawn_rm']) for r in L('FactRC.csv')}
und=rcc-rc[asof]; hr=cash+und-buf
print('cash',cash,'undrawn',und,'headroom',hr, 'rc weeks',len(rc),'max drawn',max(rc.values()))
# 3
fc=L('FactForecast.csv'); bad=0; keyset=dd(int)
F=dd(float)  # (snap,target,k)
for r in fc:
    sn=d(r['snapshot_week']); t=d(r['target_week']); h=int(r['horizon'])
    if (t-sn).days!=7*h or not 1<=h<=13: bad+=1
    if sn.weekday()!=4 or t.weekday()!=4: bad+=1
    keyset[(sn,t,r['category_key'])]+=1
    F[(sn,t,r['category_key'])]+=float(r['amount_rm'])
snaps=sorted({k[0] for k in F})
print('fc rows',len(fc),'bad horizon rows',bad,'dup keys',sum(1 for v in keyset.values() if v>1),'snaps',len(snaps),snaps[0],snaps[-1],
      'zero rows',sum(1 for r in fc if float(r['amount_rm'])==0), 'neg', sum(1 for r in fc if float(r['amount_rm'])<0))
exp=len(snaps)*13*11; print('expected full grid',exp)
def path(sn,start):
    net=dd(float)
    for (a,t,k),v in F.items():
        if a==sn: net[t]+=s(k)*v
    out={}; b=start
    for t in sorted(net): b+=net[t]; out[t]=b
    return out,net
p,net=path(asof,cash)
lw=min(p,key=p.get); below=[t for t in p if p[t]<buf]
print('path weeks',len(p),min(p),max(p)); print('lowest',lw,p[lw],'below',below,'draw',max(0,buf-p[lw]))
prev=asof-dt.timedelta(weeks=1)
pp_wrong,_=path(prev,cash); pp,netp=path(prev,close[prev])
print('prev start correct',close[prev],'recount used',cash)
print('prev path correct', {t.isoformat():round(v/M,1) for t,v in pp.items()})
print('prev lowest', min(pp,key=pp.get), min(pp.values())/M, 'below', [t for t in pp if pp[t]<buf])
print('prev wrong lowest', min(pp_wrong.values())/M)
# 4
sh=sorted(set(net)&set(netp)); ch=sum(net[t]-netp[t] for t in sh)
print('shared',len(sh),sh[0],sh[-1],'change',ch)
bc=dd(float)
for (a,t,k),v in F.items():
    if t in sh and a==asof: bc[k]+=s(k)*v
    if t in sh and a==prev: bc[k]-=s(k)*v
print({name[k]:round(v) for k,v in sorted(bc.items(),key=lambda x:x[1])}, 'sum',sum(bc.values()))
# end-of-shared-window closing change
e=sh[-1]; print('closing at',e,'latest',p[e],'prev',pp[e],'diff',p[e]-pp[e])
print('20Nov actual net',rec[asof]-pay[asof],'prev forecast 20Nov net',netp[asof],'diff',rec[asof]-pay[asof]-netp[asof])
# 5
acc=dd(lambda:[0,0,0]); mis=0; n=0
for (a,t,k),f in F.items():
    if t>asof: continue
    n+=1; act=A.get((t,k),0.0); h=(t-a).days//7
    for key in [('h',h),('c',k),('all',),('ch',k,h)]:
        acc[key][0]+=abs(f-act); acc[key][1]+=act; acc[key][2]+=f-act
# any actuals with no forecast row?
for (w,k) in A:
    for h in range(1,14):
        sn=w-dt.timedelta(weeks=h)
        if sn in snaps and (sn,w,k) not in F: mis+=1
print('acc rows',n,'actuals without fc row',mis)
W=lambda key: acc[key][0]/acc[key][1]
print('wape h',{h:round(W(('h',h)),4) for h in range(1,14)},'all',W(('all',)))
print('wape cat',{k:round(W(('c',k)),4) for k in dirn}); print('bias cat',{k:round(acc[('c',k)][2]/acc[('c',k)][1],5) for k in dirn})
print('cx h1',W(('ch','CX',1)))
# zero-row share of numerator
z=dd(float)
for (a,t,k),f in F.items():
    if t>asof: continue
    act=A.get((t,k),0.0)
    if f==0 and act>0: z['F0']+=act
    if act==0 and f>0: z['A0']+=f
print('numerator from F=0,A>0',z['F0']/M,'from A=0,F>0',z['A0']/M,'total num',acc[('all',)][0]/M,'den',acc[('all',)][1]/M)
print('cx share of numerator', acc[('c','CX')][0]/acc[('all',)][0], 'cx share den', acc[('c','CX')][1]/acc[('all',)][1])
ex=[k for k in dirn if k!='CX']; num=sum(acc[('c',k)][0] for k in ex); den=sum(acc[('c',k)][1] for k in ex); print('wape ex capex',num/den)
# net-cash WAPE per horizon: |sum signed F - sum signed A| per (snap,target)
for h in (1,4,13):
    nn=dd(float); na=dd(float)
    for (a,t,k),f in F.items():
        if t>asof or (t-a).days!=7*h: continue
        nn[(a,t)]+=s(k)*f; na[(a,t)]+=s(k)*A.get((t,k),0.0)
    g=sum(rec[t]+pay[t] for (a,t) in nn)
    print('h',h,'net-flow abs error / gross flows',sum(abs(nn[x]-na[x]) for x in nn)/g, 'mean abs net err m',sum(abs(nn[x]-na[x]) for x in nn)/len(nn)/M)
# capex 2-week window wape
# 6
calls=L('FactCashCall.csv')
od=[(c['call_id'],c['partner_key'],float(c['amount_rm']),(asof-d(c['due_date'])).days) for c in calls if not c['paid_date'] and d(c['due_date'])<=asof]
nd=[c['call_id'] for c in calls if not c['paid_date'] and d(c['due_date'])>asof]
late=[(c['call_id'],(d(c['paid_date'])-d(c['due_date'])).days) for c in calls if c['paid_date'] and (d(c['paid_date'])-d(c['due_date'])).days>7]
print('calls',len(calls),'overdue',od,'notdue unpaid',nd,'late',late)
# CC actual receipts = paid calls in paid week?
cc=dd(float)
for c in calls:
    if c['paid_date']:
        pd=d(c['paid_date']); w=pd+dt.timedelta(days=(4-pd.weekday())%7); cc[w]+=float(c['amount_rm'])
print('CC flow vs calls mismatch weeks', sum(1 for w in allw if abs(cc[w]-A.get((w,'CC'),0))>0.5))
print('paid after asof', [c['call_id'] for c in calls if c['paid_date'] and d(c['paid_date'])>asof])
print('forward headroom at trough', p[lw]+und-buf)
print('---variants')
# include future targets (A=0) -> inflation risk if DAX measure lacks target<=AsOf filter
for h in (1,13):
    num=den=0
    for (a,t,k),f in F.items():
        if (t-a).days!=7*h: continue
        act=A.get((t,k),0.0) if t<=asof else 0.0
        num+=abs(f-act); den+=act
    print('h',h,'wape incl future targets',num/den)
# aggregated-grain (netting) WAPE for h1: |sum F - sum A| per category over all weeks
h=1; agg=dd(lambda:[0,0])
for (a,t,k),f in F.items():
    if t>asof or (t-a).days!=7*h: continue
    agg[(t,)][0]+=f; agg[(t,)][1]+=A.get((t,k),0.0)
print('h1 WAPE at week grain (categories netted, unsigned)',sum(abs(x-y) for x,y in agg.values())/sum(y for x,y in agg.values()))
# capex two-week-window WAPE h1
cx=dd(lambda:[0,0])
for (a,t,k),f in F.items():
    if k!='CX' or t>asof: continue
    cx[(a,t)]=[f,A.get((t,k),0.0)]
# timing check: F(t) vs A(t+1)
num=den=0
for (a,t),(f,act) in cx.items():
    nx=t+dt.timedelta(weeks=1)
    if nx<=asof: num+=abs(f-A.get((nx,'CX'),0.0)); den+=A.get((nx,'CX'),0.0)
print('capex WAPE if forecast compared with the NEXT week actual',num/den)
# snapshot crude
for sn in (prev,asof):
    print(sn,'CR >0 targets',[(t.isoformat(),v/M) for (a,t,k),v in sorted(F.items()) if a==sn and k=='CR' and v>0])
# all-horizon denominator if actual counted once per target week
num=sum(acc[('h',h)][0] for h in range(1,14)); 
tw={t for (a,t,k) in F if t<=asof}; den1=sum(rec[t]+pay[t] for t in tw)
print('all-horizon WAPE if denominator counts each actual week once',num/den1)
