"""Exact static trait optimization with SciPy/HiGHS; no game client access."""
import argparse
import json
import sys
from collections import Counter
from pathlib import Path
from time import monotonic
import numpy as np
from scipy.optimize import milp, Bounds, LinearConstraint
from scipy.sparse import coo_matrix

ROOT = Path(__file__).resolve().parent

def rows(path):
    return [line.split('|') for line in path.read_text(encoding='utf8').splitlines() if line and not line.startswith('#')]

UNITS = {n: dict(cost=int(c), role=r, locked=bool(int(l)), traits=t.split(';')) for n,c,r,l,t in rows(ROOT/'data/champions.tsv')}
TRAITS = {n: dict(tiers=list(map(int,b.split(','))), emblem=bool(int(e)), mode=m) for n,b,e,m in rows(ROOT/'data/traits.tsv')}

def csv(s): return [i.strip() for i in s.split(',') if i.strip()]
def lookup(s, data):
    match = next((n for n in data if n.casefold() == s.strip().casefold()), None)
    if match is None: raise ValueError(f'Unknown name: {s}')
    return match

class Model:
    def __init__(self): self.lo=[]; self.hi=[]; self.obj=[]; self.rows=[]
    def var(self, lo=0, hi=1, score=0):
        self.lo.append(lo); self.hi.append(hi); self.obj.append(-score); return len(self.obj)-1
    def add(self, terms, lo=-np.inf, hi=np.inf): self.rows.append((terms,lo,hi))
    def solve(self, seconds):
        r=[]; c=[]; v=[]
        for i,(terms,_,_) in enumerate(self.rows):
            for j,k in terms.items(): r.append(i); c.append(j); v.append(k)
        mat=coo_matrix((np.array(v,float),(np.array(r,int),np.array(c,int))),shape=(len(self.rows),len(self.obj))).tocsc()
        return milp(np.array(self.obj),integrality=np.ones(len(self.obj)),bounds=Bounds(self.lo,self.hi),constraints=LinearConstraint(mat,[r[1] for r in self.rows],[r[2] for r in self.rows]),options={'time_limit':seconds,'mip_rel_gap':0.0})

def optimize(a):
    if not 1 <= a.level <= 11 or not 1 <= a.slots <= 15: raise ValueError('Invalid level/slots')
    if not 1 <= a.default_stars <= 4 or a.top < 1 or a.seconds <= 0: raise ValueError('Invalid stars/top/seconds')
    carry=lookup(a.carry,UNITS) if a.carry else None
    tank=lookup(a.tank,UNITS) if a.tank else None
    if tank and 'Tank' not in UNITS[tank]['role']: raise ValueError(f'{tank} is not classified as a tank')
    if carry and tank == carry: raise ValueError('Carry and tank must differ')
    unlocked=set(UNITS) if a.unlocked.strip().lower()=='all' else {lookup(s,UNITS) for s in csv(a.unlocked)}
    banned={lookup(s,UNITS) for s in csv(a.ban)}
    required={lookup(s,UNITS) for s in csv(a.require)}|{n for n in (carry,tank) if n}
    stars={n:a.default_stars for n in UNITS}
    items=Counter()
    for s in csv(a.stars):
        n,k=s.rsplit('=',1); n=lookup(n,UNITS); stars[n]=int(k)
        if not 1<=stars[n]<=4: raise ValueError('Star level must be 1..4')
    for s in csv(a.items):
        n,k=s.rsplit('=',1); n=lookup(n,UNITS); items[n]=int(k)
        if not 0<=items[n]<=3: raise ValueError('Item count must be 0..3')
    emblems=Counter(); fixed=set()
    for s in csv(a.emblems):
        t,sep,n=s.partition('@'); t=lookup(t,TRAITS)
        if not TRAITS[t]['emblem']: raise ValueError(f'{t} has no emblem in Set 19.1')
        emblems[t]+=1
        if sep:
            n=lookup(n,UNITS)
            if (n,t) in fixed: raise ValueError('Duplicate emblem on the same champion')
            fixed.add((n,t)); required.add(n)
    if len(required)>a.slots: raise ValueError('Too many required champions')
    # Sona's selected band and random Collab are not modeled. Exclude Sona explicitly.
    level_gate={'Smeech':9,'Rakan':8,'Sona':10,'Vladimir':8,'Galio':7,'Alistar':7,'Alune':7,'Jinx':7,'Kayle':7,'Vayne':7,'Yasuo':7,'Zac':7,'Pyke':7}
    pool={n:u for n,u in UNITS.items() if n not in banned and n!='Sona' and (not u['locked'] or n in unlocked) and a.level>=level_gate.get(n,1)}
    if required-pool.keys(): raise ValueError('Required but unavailable (unlock/ban/level/unsupported): '+', '.join(sorted(required-pool.keys())))
    # Validate pinned emblems before building the model, so invalid equipment
    # configurations report the precise cause instead of a generic solver error.
    pinned_counts=Counter(n for n,t in fixed)
    for n,count in sorted(pinned_counts.items()):
        if items[n]+count>3:
            raise ValueError(f'{n}: {items[n]} đồ thường + {count} ấn vượt quá 3 ô trang bị. Giảm số đồ thường xuống tối đa {3-count} hoặc chuyển ấn sang tướng khác.')
    for n,t in sorted(fixed):
        if t in pool[n]['traits']:
            raise ValueError(f'{n} đã có sẵn hệ {t}, không thể gắn ấn cùng hệ.')
        if t=='Hitmaker' and not pool[n]['role'].startswith('AD') and not a.allow_ap_hitmaker:
            raise ValueError(f'{n} không phải tướng sát thương vật lý (AD). Hãy chọn tướng AD cầm Ấn Hitmaker.')
    m=Model()
    # Lexicographic weights: one active trait > all Jazz bonuses and secondary scores.
    # One Jazz tier > all ordinary secondary scores (bounded by the supported board size).
    x={n:m.var(lo=int(n in required),score=u['cost']*2 + (4 if 'Tank' in u['role'] else 0) - (2 if u['locked'] else 0)) for n,u in pool.items()}
    m.add({x[n]:2 if n=='Baron Nashor' else 1 for n in pool},a.slots,a.slots)
    m.add({x[n]:1 for n,u in pool.items() if 'Tank' in u['role'] and n!=carry},a.min_tanks)
    if not tank:
        m.add({x[n]:1 for n,u in pool.items() if 'Tank' in u['role'] and u['cost']>=4 and n!=carry},1)
    # Only one Akali variant can be unlocked/fielded.
    m.add({x[n]:1 for n in pool if n.startswith('Akali (')},hi=1)
    e={}
    for t,count in emblems.items():
        for n,u in pool.items():
            if t in u['traits'] or items[n]>=3 or (t=='Hitmaker' and not u['role'].startswith('AD') and not a.allow_ap_hitmaker): continue
            e[n,t]=m.var(lo=int((n,t) in fixed),score=8 if n==carry and t=='Hitmaker' else 0)
            m.add({e[n,t]:1,x[n]:-1},hi=0)
        m.add({j:1 for (n,tt),j in e.items() if tt==t},count,count)
    if fixed-e.keys(): raise ValueError('Invalid pinned emblem: '+str(fixed-e.keys()))
    for n in pool:
        m.add({j:1 for (nn,t),j in e.items() if nn==n},hi=3-items[n])
    y={}; counts={}
    for t,info in TRAITS.items():
        coeff=lambda n: stars[n] if info['mode']=='stars' else 1
        terms={x[n]:coeff(n) for n,u in pool.items() if t in u['traits']}
        terms.update({j:coeff(n) for (n,tt),j in e.items() if tt==t})
        counts[t]=terms
        cap=sum(terms.values())
        for b in info['tiers']:
            # if y=1 then count>=b; if y=0 then count<=b-1.
            # Higher tiers and carry/tank synergies are secondary preferences.
            w=100000 if b==info['tiers'][0] else 3
            for n in (carry,tank):
                if n and t in pool[n]['traits']: w+=15
            if t=='Jazz' and a.jazz_mode!='off': w+=10000
            if t=='R&B' and tank=='Rell': w+=15
            j=m.var(hi=int(cap>=b),score=w); y[t,b]=j
            m.add({**terms,j:-b},lo=0)
            m.add({**terms,j:-max(0,cap-b+1)},hi=b-1)
    active={y[t,info['tiers'][0]]:1 for t,info in TRAITS.items()}
    if a.min_traits: m.add(active,lo=a.min_traits)
    if a.jazz_mode=='require': m.add({y['Jazz',TRAITS['Jazz']['tiers'][0]]:1},1,1)
    if a.require_core_traits:
        for n in (carry,tank):
            if not n: continue
            for t in pool[n]['traits']:
                if t in TRAITS: m.add({y[t,TRAITS[t]['tiers'][0]]:1},1,1)
        for n,t in fixed: m.add({y[t,TRAITS[t]['tiers'][0]]:1},1,1)
    results=[]
    for _ in range(a.top):
        start=monotonic(); r=m.solve(a.seconds)
        if r.x is None:
            if not results: raise ValueError(f'No feasible board found; status={r.status}: {r.message}')
            break
        if r.status not in (0,1): raise ValueError(f'Solver failed: {r.message}')
        vals=np.rint(r.x).astype(int)
        # Never print an unverified fractional/invalid solution on timeout.
        if any(not (lo-1e-6<=sum(vals[j]*v for j,v in row.items())<=hi+1e-6) for row,lo,hi in m.rows): raise ValueError('No verified integer incumbent')
        selected=[n for n,j in x.items() if vals[j]]
        assigned={n:[t for (nn,t),j in e.items() if nn==n and vals[j]] for n in selected}
        # Independent trait recount from selected champions and emblems.
        members={t:[] for t in TRAITS}; totals=Counter()
        for n in selected:
            for t in pool[n]['traits']+assigned[n]:
                if t in TRAITS:
                    k=stars[n] if TRAITS[t]['mode']=='stars' else 1
                    totals[t]+=k; members[t].append(n+(' (emblem)' if t in assigned[n] else ''))
        traits=[dict(name=t,count=totals[t],tier=max(b for b in info['tiers'] if b<=totals[t]),members=members[t]) for t,info in TRAITS.items() if totals[t]>=info['tiers'][0]]
        assert len(traits)==sum(vals[j] for j in active)
        assert sum(len(v) for v in assigned.values())==sum(emblems.values())
        tank_name=tank or max((n for n in selected if 'Tank' in pool[n]['role'] and n!=carry),key=lambda n:(pool[n]['cost'],stars[n]))
        result=dict(jazz_tier=next((t['tier'] for t in traits if t['name']=='Jazz'),0),trait_count=len(traits),optimal=r.status==0,solver_status=int(r.status),seconds=round(monotonic()-start,2),carry=carry,tank=tank_name,units=[dict(name=n,**pool[n],stars=stars[n],emblems=assigned[n]) for n in selected],traits=traits,unique_traits=sorted({t for n in selected for t in pool[n]['traits'] if t not in TRAITS and t!='Collab'}),smeech_unlock_eligible=a.level>=9 and len(traits)>=9 and 'Smeech' not in selected,objective_gap=float(getattr(r,'mip_gap',0) or 0))
        results.append(result)
        # Exclude same roster; next result must use a different set of champions.
        m.add({x[n]:1 for n in selected},hi=len(selected)-1)
    return results

def parser():
    p=argparse.ArgumentParser(description='TFT Set 19.1 MILP optimizer. English names, comma-separated lists.')
    p.add_argument('--level',type=int,default=9); p.add_argument('--slots',type=int,default=None,help='Actual board capacity; defaults to level')
    for opt,helptext in [('carry','Fixed carry'),('tank','Fixed tank; empty = auto'),('emblems','Hitmaker@Zeri,Jazz (optional pinned carrier)'),('unlocked','Unlocked names, or all; default excludes locked'),('ban','Excluded names'),('require','Additional required names'),('stars','Neeko=2,Leona=1'),('items','Zeri=2 (occupied non-emblem item slots)')]: p.add_argument('--'+opt,default='',help=helptext)
    p.add_argument('--jazz-mode',choices=['off','prefer','require'],default='prefer',help='Prefer Jazz tiers among equally diverse boards, require active Jazz, or disable the bonus')
    p.add_argument('--default-stars',type=int,default=2); p.add_argument('--min-tanks',type=int,default=2); p.add_argument('--min-traits',type=int,default=0); p.add_argument('--top',type=int,default=1); p.add_argument('--seconds',type=float,default=20,help='Time limit per board'); p.add_argument('--require-core-traits',action='store_true'); p.add_argument('--allow-ap-hitmaker',action='store_true'); p.add_argument('--json',action='store_true'); p.add_argument('--list',choices=['champions','emblems','traits']); return p

def main():
    a=parser().parse_args(); a.slots=a.level if a.slots is None else a.slots
    if a.list:
        if a.list=='champions': print('\n'.join(f"{n:24} {u['cost']}g {u['role']:16} {'[locked]' if u['locked'] else ''}" for n,u in UNITS.items()))
        else: print('\n'.join(f"{t}: {v['tiers']}" for t,v in TRAITS.items() if a.list=='traits' or v['emblem']))
        return 0
    try: results=optimize(a)
    except ValueError as exc: print(f'Error: {exc}',file=sys.stderr); return 2
    if a.json: print(json.dumps(results,ensure_ascii=False,indent=2)); return 0
    for i,r in enumerate(results,1):
        print(f"\nBOARD #{i} | {r['trait_count']} non-unique traits | {'PROVEN OPTIMAL' if r['optimal'] else 'FEASIBLE (time limit; not proven optimal)'} | {r['seconds']}s")
        for u in r['units']:
            tag=' [CARRY]' if u['name']==r['carry'] else ' [TANK]' if u['name']==r['tank'] else ''
            print(f"  {u['name']:22} {u['cost']}g {u['stars']}* {u['role']}{tag}"+(' | '+', '.join(u['emblems']) if u['emblems'] else ''))
        for t in r['traits']: print(f"  {t['name']:16} {t['count']:2} (tier {t['tier']}) | {', '.join(t['members'])}")
        print('Excluded uniques:',', '.join(r['unique_traits']) or 'none')
        print('Smeech unlock eligible:',r['smeech_unlock_eligible'])
    return 0

if __name__=='__main__': sys.exit(main())
