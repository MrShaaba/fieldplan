"""Bounded discrete-time installation scheduler. All fixtures are synthetic."""
from copy import deepcopy
import math

class InputError(ValueError):
    pass

def integer(value, label, low=0, high=100000):
    if type(value) is not int or not low <= value <= high:
        raise InputError(f'{label} must be an integer from {low} to {high}')
    return value

def ident(value, label):
    if not isinstance(value, str) or not value.strip() or len(value) > 60:
        raise InputError(f'{label} must be a nonempty string of at most 60 characters')
    return value

def validate(raw):
    if not isinstance(raw, dict): raise InputError('Plan must be an object')
    p=deepcopy(raw)
    p['horizon']=integer(p.get('horizon'), 'horizon', 1, 96)
    p['nodeLimit']=integer(p.get('nodeLimit', 20000), 'nodeLimit', 1, 100000)
    for field, maximum in [('crews',6),('jobs',12)]:
        if not isinstance(p.get(field),list) or not 1 <= len(p[field]) <= maximum:
            raise InputError(f'{field} must contain 1 to {maximum} items')
        ids=set()
        for x in p[field]:
            if not isinstance(x,dict): raise InputError(f'{field} entries must be objects')
            k=ident(x.get('id'),f'{field}.id')
            if k in ids: raise InputError(f'Duplicate {field} id: {k}')
            ids.add(k)
    h=p['horizon']
    for c in p['crews']:
        skills=c.get('skills')
        if not isinstance(skills,list) or not skills or len(skills)>20 or any(not isinstance(s,str) or not s for s in skills):
            raise InputError('Crew skills must be a nonempty string list')
        windows=c.get('windows',[[0,h]])
        if not isinstance(windows,list) or not windows: raise InputError('Crew windows must be a nonempty list')
        for w in windows:
            if not isinstance(w,list) or len(w)!=2: raise InputError('Crew window must be [start,end]')
            integer(w[0],'window start',0,h); integer(w[1],'window end',1,h)
            if w[0]>=w[1]: raise InputError('Crew windows must have positive length')
        c['windows']=windows
    jobs={j['id']:j for j in p['jobs']}
    for j in p['jobs']:
        integer(j.get('duration'),'duration',1,h)
        integer(j.get('earliest',0),'earliest',0,h-1)
        integer(j.get('latest',h),'latest',1,h)
        j.setdefault('earliest',0); j.setdefault('latest',h)
        if j['earliest']+j['duration']>j['latest']: raise InputError(f"Impossible time window for {j['id']}")
        integer(j.get('priority',1),'priority',1,100)
        j.setdefault('priority',1)
        ident(j.get('location'),'job location')
        if not isinstance(j.get('skills'),list) or any(not isinstance(s,str) or not s for s in j['skills']): raise InputError('Job skills must be a string list')
        j.setdefault('after',[]); j.setdefault('materials',{})
        if not isinstance(j['after'],list) or any(not isinstance(x,str) or x not in jobs for x in j['after']): raise InputError('Unknown prerequisite')
        if len(set(j['after']))!=len(j['after']): raise InputError('Duplicate prerequisite')
        if not isinstance(j['materials'],dict): raise InputError('Materials must be an object')
        for key,n in j['materials'].items(): ident(key,'material'); integer(n,'material quantity',0,10000)
    order=[]; visiting=set(); done=set()
    def visit(k):
        if k in visiting: raise InputError('Prerequisite cycle detected')
        if k in done: return
        visiting.add(k)
        for d in sorted(jobs[k]['after']): visit(d)
        visiting.remove(k); done.add(k); order.append(k)
    for k in sorted(jobs): visit(k)
    p['order']=order
    p.setdefault('stock',{}); p.setdefault('deliveries',[]); p.setdefault('travel',{})
    if not isinstance(p['stock'],dict): raise InputError('Stock must be an object')
    for k,n in p['stock'].items(): ident(k,'stock material'); integer(n,'stock quantity',0,100000)
    if not isinstance(p['deliveries'],list) or len(p['deliveries'])>100: raise InputError('Deliveries must be a list of at most 100 items')
    for d in p['deliveries']:
        if not isinstance(d,dict): raise InputError('Delivery must be an object')
        integer(d.get('at'),'delivery at',0,h); ident(d.get('material'),'delivery material'); integer(d.get('quantity'),'delivery quantity',1,100000)
    if not isinstance(p['travel'],dict): raise InputError('Travel must be an object')
    for origin, destinations in p['travel'].items():
        ident(origin,'travel origin')
        if not isinstance(destinations,dict): raise InputError('Travel destinations must be an object')
        for destination,n in destinations.items(): ident(destination,'travel destination'); integer(n,'travel time',0,h)
    return p

def travel(p,a,b):
    if a==b: return 0
    # An absent route is unknown, never a free trip.
    return p['travel'].get(a,{}).get(b)

def check_schedule(p, assignments, partial=False):
    """Independent feasibility check, also called on every candidate insertion."""
    jobs={j['id']:j for j in p['jobs']}; crews={c['id']:c for c in p['crews']}
    by_id={a['job']:a for a in assignments}
    if len(by_id)!=len(assignments): return False,'duplicate job'
    for a in assignments:
        j=jobs[a['job']]; c=crews[a['crew']]; s=a['start']; e=a['end']
        if e-s!=j['duration'] or s<j['earliest'] or e>j['latest']: return False,'job window'
        if not set(j['skills'])<=set(c['skills']): return False,'skills'
        if not any(lo<=s and e<=hi for lo,hi in c['windows']): return False,'crew window'
        for dep in j['after']:
            if dep not in by_id or by_id[dep]['end']>s: return False,'prerequisite'
    for cid in crews:
        seq=sorted((a for a in assignments if a['crew']==cid),key=lambda a:(a['start'],a['job']))
        for a,b in zip(seq,seq[1:]):
            if a['end']>b['start']: return False,'overlap'
            if partial: continue
            t=travel(p,jobs[a['job']]['location'],jobs[b['job']]['location'])
            if t is None: return False,'unknown travel route'
            if a['end']+t>b['start']: return False,'overlap or travel'
    inventory=dict(p['stock'])
    events=[(d['at'],0,d['material'],d['quantity']) for d in p['deliveries']]
    for a in assignments:
        events.extend((a['start'],1,k,-n) for k,n in jobs[a['job']]['materials'].items())
    for _,_,k,n in sorted(events):
        inventory[k]=inventory.get(k,0)+n
        if inventory[k]<0: return False,'material stock'
    return True,'feasible'

def solve(raw):
    p=validate(raw); jobs={j['id']:j for j in p['jobs']}; order=p['order']; nodes=0; limited=False
    best=[]; best_score=(0,0,0); best_key=()
    # Candidate assignment ordering gives a useful feasible incumbent before the bound.
    def score(xs): return (sum(jobs[a['job']]['priority'] for a in xs),len(xs),-sum(a['end'] for a in xs))
    def canonical(xs): return tuple((a['job'],a['crew'],a['start']) for a in sorted(xs,key=lambda a:a['job']))
    remaining=[sum(jobs[k]['priority'] for k in order[i:]) for i in range(len(order)+1)]
    def search(i,xs):
        nonlocal nodes,limited,best,best_score,best_key
        if nodes>=p['nodeLimit']:
            limited=True; return
        nodes+=1
        sc=score(xs); key=canonical(xs)
        if (sc>best_score or (sc==best_score and key<best_key)) and check_schedule(p,xs)[0]:
            best=list(xs); best_score=sc; best_key=key
        if i==len(order) or sc[0]+remaining[i]<best_score[0]: return
        j=jobs[order[i]]; assigned={a['job']:a for a in xs}
        if all(d in assigned for d in j['after']):
            lo=max([j['earliest']]+[assigned[d]['end'] for d in j['after']])
            for start in range(lo,j['latest']-j['duration']+1):
                for c in sorted(p['crews'],key=lambda c:c['id']):
                    a={'job':j['id'],'crew':c['id'],'start':start,'end':start+j['duration']}
                    valid,_=check_schedule(p,xs+[a],partial=True)
                    if valid: search(i+1,xs+[a])
                    if limited: return
        search(i+1,xs)
    search(0,[])
    assert check_schedule(p,best)[0]
    assigned={a['job'] for a in best}; unscheduled=[]
    for j in p['jobs']:
        if j['id'] in assigned: continue
        reasons=[]
        if not any(set(j['skills'])<=set(c['skills']) for c in p['crews']): reasons.append('No crew has all required skills')
        if any(d not in assigned for d in j['after']): reasons.append('A prerequisite is unscheduled')
        for k,n in j['materials'].items():
            available=p['stock'].get(k,0)+sum(d['quantity'] for d in p['deliveries'] if d['material']==k and d['at']<=j['latest']-j['duration'])
            if available<n: reasons.append(f'Insufficient total {k} before the latest start')
        if not reasons: reasons.append('Not selected in the best schedule found; crew time, travel, inventory or competing priorities constrain placement')
        unscheduled.append({'job':j['id'],'reasons':reasons})
    ledger=[]; inventory=dict(p['stock'])
    events=[(d['at'],0,d['material'],d['quantity'],'delivery') for d in p['deliveries']]
    for a in best:
        events.extend((a['start'],1,k,-n,a['job']) for k,n in jobs[a['job']]['materials'].items())
    for at,_,k,n,source in sorted(events):
        inventory[k]=inventory.get(k,0)+n
        ledger.append({'at':at,'material':k,'delta':n,'balance':inventory[k],'source':source})
    best.sort(key=lambda a:(a['crew'],a['start'],a['job']))
    travel_used=0
    for c in p['crews']:
        seq=[a for a in best if a['crew']==c['id']]
        travel_used+=sum(travel(p,jobs[a['job']]['location'],jobs[b['job']]['location']) for a,b in zip(seq,seq[1:]))
    return {'status':'feasible_limit' if limited else 'optimal','assignments':best,'unscheduled':unscheduled,'inventoryLedger':ledger,
            'remainingStock':inventory,'objective':{'priority':best_score[0],'jobs':best_score[1],'sumFinish':-best_score[2]},
            'search':{'nodes':nodes,'limit':p['nodeLimit'],'exhausted':not limited},'travelSlots':travel_used,
            'model':{'slotMinutes':30,'horizon':p['horizon'],'objective':'Maximize priority, then job count, then minimize sum of finish slots. Stable lexical tie break.',
                     'limits':'Single crew per non-preemptive job. Travel is directed and only between consecutive jobs. No depot commute. Missing travel routes block transitions. Jobs may remain unscheduled.'}}
