import itertools,json,random,sys,threading,unittest
from copy import deepcopy
from pathlib import Path
from urllib.request import urlopen,Request
from urllib.error import HTTPError
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import solve,validate,check_schedule,InputError
from presets import BASE
from server import Handler,ThreadingHTTPServer

def tiny():
 return {'horizon':6,'nodeLimit':100000,'crews':[{'id':'c','skills':['fit'],'windows':[[0,6]]}], 'stock':{'kit':2},'deliveries':[], 'travel':{},'jobs':[{'id':'a','duration':2,'skills':['fit'],'location':'x','priority':3,'materials':{'kit':1}},{'id':'b','duration':2,'skills':['fit'],'location':'x','priority':2,'materials':{'kit':1}}]}

class EngineTests(unittest.TestCase):
 def test_tiny_optimum(self):
  r=solve(tiny()); self.assertEqual(r['status'],'optimal');self.assertEqual(r['objective'],{'priority':5,'jobs':2,'sumFinish':6})
 def test_late_stock(self):
  p=tiny();p['stock']={};p['deliveries']=[{'at':4,'material':'kit','quantity':2}]
  r=solve(p);self.assertEqual(len(r['assignments']),1);self.assertEqual(r['assignments'][0]['start'],4)
 def test_delivery_before_same_time_consumption(self):
  p=tiny();p['stock']={};p['deliveries']=[{'at':0,'material':'kit','quantity':2}]
  self.assertEqual(solve(p)['objective']['jobs'],2)
 def test_no_unknown_travel_success(self):
  p=tiny();p['jobs'][1]['location']='y';self.assertEqual(solve(p)['objective']['jobs'],1)
 def test_directed_travel(self):
  p=tiny();p['jobs'][1]['location']='y';p['travel']={'y':{'x':1}}
  r=solve(p);self.assertEqual(r['objective']['jobs'],2);self.assertEqual(r['assignments'][0]['job'],'b');self.assertEqual(r['travelSlots'],1)
 def test_intermediate_job_can_bridge_unknown_route(self):
  p=tiny();p['horizon']=3;p['crews'][0]['windows']=[[0,3]];p['stock']={}
  p['jobs']=[{'id':id,'location':loc,'duration':1,'earliest':at,'latest':at+1,'skills':[]} for id,loc,at in [('a','X',0),('b','Z',2),('c','Y',1)]]
  p['travel']={'X':{'Y':0},'Y':{'Z':0}}
  r=solve(p);self.assertEqual(r['objective']['jobs'],3);self.assertEqual(r['status'],'optimal')
 def test_prerequisites(self):
  p=tiny();p['jobs'][0]['after']=['b'];r=solve(p);self.assertEqual(r['assignments'][0]['job'],'b')
 def test_missing_skill_cascades(self):
  p=tiny();p['jobs'][0]['skills']=['stone'];p['jobs'][1]['after']=['a'];r=solve(p);self.assertEqual(r['objective']['jobs'],0);self.assertIn('prerequisite',r['unscheduled'][1]['reasons'][0])
 def test_cycle(self):
  p=tiny();p['jobs'][0]['after']=['b'];p['jobs'][1]['after']=['a']
  with self.assertRaisesRegex(InputError,'cycle'):solve(p)
 def test_limit_not_optimal(self):
  p=tiny();p['nodeLimit']=1;r=solve(p);self.assertEqual(r['status'],'feasible_limit');self.assertFalse(r['search']['exhausted'])
 def test_nonpreemptive(self):
  p=tiny();p['crews'][0]['windows']=[[0,1],[2,3],[4,5]];self.assertEqual(solve(p)['objective']['jobs'],0)
 def test_priority_before_count(self):
  p=tiny();p['jobs'][0]['duration']=6;p['jobs'][0]['priority']=10;r=solve(p);self.assertEqual(r['objective']['jobs'],1);self.assertEqual(r['assignments'][0]['job'],'a')
 def test_input_not_mutated(self):
  p=tiny();before=deepcopy(p);solve(p);self.assertEqual(p,before)
 def test_deterministic_and_stock_conserved(self):
  r=solve(BASE);self.assertEqual(r,solve(BASE));self.assertTrue(check_schedule(validate(BASE),r['assignments'])[0])
  for k,balance in r['remainingStock'].items():
   self.assertEqual(balance,BASE['stock'].get(k,0)+sum(x['delta'] for x in r['inventoryLedger'] if x['material']==k));self.assertGreaterEqual(balance,0)
 def test_invalid_inputs(self):
  for field,value in [('horizon',True),('nodeLimit',0),('crews',[]),('jobs',[]),('stock',[]),('travel',[])]:
   p=tiny();p[field]=value
   with self.subTest(field=field),self.assertRaises(InputError):solve(p)
 def test_random_small_independent_oracle(self):
  rng=random.Random(91)
  for _ in range(35):
   p=tiny();p['horizon']=5;p['crews'][0]['windows']=[[0,5]];p['stock']['kit']=rng.randrange(1,4)
   p['jobs'].append({'id':'c','duration':rng.randrange(1,4),'skills':['fit'],'location':'x','priority':rng.randrange(1,7),'materials':{'kit':1}})
   for j in p['jobs'][:2]:j['duration']=rng.randrange(1,4);j['priority']=rng.randrange(1,7)
   best=(0,0,0)
   choices=[[None]+list(range(6-j['duration'])) for j in p['jobs']]
   # Separate enumerator: occupancy sets and direct stock arithmetic, no engine checker.
   for starts in itertools.product(*choices):
    occupied=set();valid=True;priority=count=finish=0
    for j,s in zip(p['jobs'],starts):
     if s is None:continue
     slots=set(range(s,s+j['duration']))
     if slots&occupied:valid=False;break
     occupied|=slots;count+=1;priority+=j['priority'];finish+=s+j['duration']
    if valid and count<=p['stock']['kit']:best=max(best,(priority,count,-finish))
   r=solve(p);self.assertEqual((r['objective']['priority'],r['objective']['jobs'],-r['objective']['sumFinish']),best);self.assertEqual(r['status'],'optimal')

class ApiTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.server=ThreadingHTTPServer(('127.0.0.1',0),Handler);cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start();cls.url='http://127.0.0.1:'+str(cls.server.server_port)
 @classmethod
 def tearDownClass(cls):cls.server.shutdown();cls.server.server_close();cls.thread.join()
 def test_http_solver(self):
  req=Request(self.url+'/api/solve',data=json.dumps(tiny()).encode(),headers={'Content-Type':'application/json'})
  with urlopen(req) as res:self.assertEqual(json.load(res)['objective']['jobs'],2)
 def test_bad_json_and_not_found(self):
  for path,data,code in [('/api/solve',b'{',400),('/api/solve',b'[]',400),('/other',b'{}',404)]:
   with self.subTest(path=path,data=data),self.assertRaises(HTTPError) as ctx:urlopen(Request(self.url+path,data=data))
   self.assertEqual(ctx.exception.code,code);ctx.exception.close()
 def test_no_arbitrary_files(self):
  with self.assertRaises(HTTPError) as ctx:urlopen(self.url+'/../engine.py')
  self.assertEqual(ctx.exception.code,404);ctx.exception.close()
 def test_serves_ui_and_presets(self):
  with urlopen(self.url+'/') as res:self.assertIn(b'FieldPlan',res.read())
  with urlopen(self.url+'/api/presets') as res:self.assertIn('Late kits',json.load(res))
if __name__=='__main__':unittest.main()
