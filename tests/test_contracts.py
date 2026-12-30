import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'challenge-01'))
"""Deterministic generator contract tests, NOT Dapr sidecar or durability tests."""
import inspect,json,os,unittest
from pathlib import Path
from unittest.mock import patch
import workflows as w
ROOT=Path(__file__).resolve().parents[1]
class Again(Exception):
    def __init__(self,value): self.value=value
class Task:
    def __init__(self,kind,fn=None,value=None,opts=None): self.kind,self.fn,self.value,self.opts=kind,fn,value,opts or {}; self.result=None
    def get_result(self): return self.result
    def cancel(self): self.cancelled=True
class Engine:
    def __init__(self,events=None): self.events=events or {}; self.counts={}; self.trace=[]; self.serial=0
    def attempt(self,instance,item):
        key=(instance,item); self.counts[key]=self.counts.get(key,0)+1; return self.counts[key]
    def run(self,fn,value,instance='contract-instance'):
        engine=self
        class Context:
            instance_id=instance
            def call_activity(self,fn,*,input=None,**opts):
                engine.trace.append(('schedule',fn if isinstance(fn,str) else fn.__name__,opts.get('app_id')))
                return Task('activity',fn,input,opts)
            def call_child_workflow(self,fn,*,input=None,**opts): return Task('child',fn,input,opts)
            def create_timer(self,interval): return Task('timer',value=interval)
            def wait_for_external_event(self,name): return Task('event',value=name)
            def continue_as_new(self,value): raise Again(value)
        generator=fn(Context(),value)
        if not inspect.isgenerator(generator): return generator
        result=None; failure=None
        while True:
            try: pending=generator.throw(failure) if failure else generator.send(result)
            except StopIteration as done: return done.value
            except Again as again: return self.run(fn,again.value,instance)
            try: result=self.resolve(pending); failure=None
            except Exception as exc: failure=exc
    def resolve(self,task):
        if task.kind=='all': task.result=[self.resolve(t) for t in task.value]
        elif task.kind=='any':
            winner=next((t for t in task.value if t.kind=='event' and t.value in self.events),next((t for t in task.value if t.kind=='timer'),None))
            if winner is None: raise RuntimeError('No supplied event')
            self.resolve(winner); task.result=winner
        elif task.kind=='timer': task.result=None
        elif task.kind=='event': task.result=self.events[task.value]
        elif task.kind=='child':
            self.serial+=1; task.result=self.run(task.fn,task.value,'child-'+str(self.serial))
        elif task.kind=='activity':
            name=task.fn if isinstance(task.fn,str) else task.fn.__name__
            fn=task.fn if callable(task.fn) else (w.reservation if name in w.RESERVATIONS else w.compensation if name in w.RELEASES else getattr(w,name))
            tries=task.opts.get('retry_policy'); attempts=tries.max_number_of_attempts if tries else 1
            for n in range(attempts):
                self.trace.append(('execute',name,task.opts.get('app_id')))
                try:
                    with patch.dict(os.environ,{'APP_ID':task.opts.get('app_id') or 'station'}): task.result=fn(None,task.value)
                    break
                except Exception:
                    if n+1==attempts: raise
        return task.result

class Contracts(unittest.TestCase):
    serial=0
    def execute(self,n,fn=None,events=None,value=None):
        value=value or json.loads((ROOT/f'challenge-{n:02d}/input.json').read_text())
        engine=Engine(events)
        fn=fn or getattr(w,f'challenge{n:02d}')
        with patch.object(w.wf,'when_all',lambda tasks:Task('all',value=tasks)),patch.object(w.wf,'when_any',lambda tasks:Task('any',value=tasks)),patch.object(w,'next_attempt',engine.attempt):
            result=engine.run(fn,value)
        return result,engine
    def test_01_chain(self):
        r,e=self.execute(1); self.assertEqual((r['niceScore'],r['giftCode'],r['wishes']),(92,'GIFT-BIK-0042',['BIK','CHM','PUP']))
        self.assertEqual([t[1] for t in e.trace if t[0]=='execute'],['extract_wishes','check_nice_list','assign_gift'])
    def test_02_fanout(self):
        r,e=self.execute(2); self.assertEqual((r['totalWeightGrams'],r['built'],r['defective']),(5000,5,['YOYO']))
        self.assertTrue(all(t[0]=='schedule' for t in e.trace[:6]))
    def test_03_operator_and_timeout(self):
        a,_=self.execute(3,events={'verdict':{'verdict':'naughty'}}); b,_=self.execute(3)
        self.assertEqual((a['giftBudget'],b['giftBudget']),(0,100))
    def test_04_generations(self):
        r,e=self.execute(4); self.assertEqual((r['cyclesRun'],r['alertCount'],r['status']),(4,2,'flight-ready'))
        self.assertEqual(len([t for t in e.trace if t[:2]==('execute','read_telemetry')]),4)
    def test_05_children(self): self.assertEqual(self.execute(5)[0]['totalSleighLoads'],10)
    def test_06_retry(self):
        r,e=self.execute(6); self.assertEqual((r['totalAttempts'],r['wornCount']),(11,3)); self.assertIn('supplier closed',r['replacement']['reason'])
        self.assertEqual(sum(t[:2]==('execute','order_replacement') for t in e.trace),1)
    def test_07_saga(self):
        r,e=self.execute(7); self.assertEqual(r['compensationsRun'],3)
        self.assertEqual(r['compensations'],['release-sleigh-bay','release-wrapping-line','release-stock'])
        self.assertEqual(sum(t[:2]==('execute','assign_pilot') for t in e.trace),3)
    def test_08_go(self): self.assertEqual(self.execute(8,events={'go-no-go':{'decision':'go'}})[0]['stagesCompleted'],4)
    def test_09_both_versions(self):
        for fn in [w.route_v1,w.route_v2]: self.assertEqual(self.execute(9,fn=fn,events={'dispatch':{}})[0]['totalLegs'],7)
    def test_10_crates(self):
        r,e=self.execute(10); self.assertEqual(r['totalWeightGrams'],10600)
        self.assertEqual(sorted(v for (instance,toy),v in e.counts.items() if toy=='ROBOT'),[2,2])
    def test_11_remote_targets(self):
        r,e=self.execute(11,events={'shipment-confirmed':{'carrier':'polar-express'}})
        self.assertEqual((r['paintAttempts'],r['carrier'],r['quality']['checkedBy']),(4,'polar-express','southern-workshop'))
        self.assertTrue(all(t[2]=='southern-workshop' for t in e.trace if t[0]=='schedule'))
    def test_12_launch(self):
        r,e=self.execute(12,events={'go-no-go':{'decision':'go'}})
        self.assertEqual((r['totalSleighLoads'],r['fuelKg'],r['fueledBy'],r['status']),(10,900,'hangar','launched'))
    def test_boundaries_and_no_go(self):
        for score,budget in [(39,0),(40,100),(60,100),(61,100)]:
            v={'deeds':[{'points':score}]}; self.assertEqual(self.execute(3,value=v)[0]['giftBudget'],budget)
        self.assertEqual(self.execute(8,events={'go-no-go':{'decision':'no-go'}})[0]['stagesCompleted'],3)
    def test_sdk_surface(self):
        from dapr.ext.workflow import DaprWorkflowContext,DaprWorkflowClient
        self.assertIn('app_id',inspect.signature(DaprWorkflowContext.call_activity).parameters)
        self.assertIn('retry_policy',inspect.signature(DaprWorkflowContext.call_activity).parameters)
        self.assertFalse(hasattr(DaprWorkflowClient,'rerun_workflow'))
if __name__=='__main__': unittest.main()
