"""Original challenge implementations. No runtime evidence is claimed by unit tests."""
from datetime import timedelta
from math import ceil
import os
from dapr.clients import DaprClient
import dapr.ext.workflow as wf

RETRY = wf.RetryPolicy(first_retry_interval=timedelta(seconds=1), max_number_of_attempts=3, backoff_coefficient=2, max_retry_interval=timedelta(seconds=5))
WEIGHTS = dict(TRAIN=1200, DOLL=450, KITE=300, ROBOT=2100, DRUM=950, BLOCKS=600, PUZZLE=350, YOYO=80)
CATALOGUE = [('bicycle','BIK'),('chemistry set','CHM'),('kite','KIT'),('puppy','PUP')]


def extract_wishes(_, letter):
    return {**letter, 'wishes':[code for keyword,code in CATALOGUE if keyword in letter['text'].lower()]}
def check_nice_list(_, letter):
    return {**letter, 'niceScore':{'Ada':92,'Bo':50,'Cy':31}[letter['child']]}
def assign_gift(_, letter):
    digits=''.join(c for c in letter['letterId'] if c.isdigit())
    if letter['niceScore']>=70 and not letter['wishes']:
        raise ValueError('A nice letter must contain a catalogue wish')
    code=f"GIFT-{letter['wishes'][0]}-{digits}" if letter['niceScore']>=70 else f'COAL-{digits}'
    return {**letter, 'giftCode':code}
def manufacture(_, toy):
    return {'toy':toy,'weightGrams':WEIGHTS[toy],'defective':toy=='YOYO'}
def score_conduct(_, value): return sum(d['points'] for d in value['deeds'])
def read_telemetry(_, value):
    heart,tension,ready={1:(62,310,False),2:(91,320,False),3:(70,455,False),4:(66,300,True)}[value['cycle']]
    return dict(heartRate=heart,harnessTension=tension,flightReady=ready)
def load_roster(_, district): return dict(district)
def allocate_capacity(_, district): return {**district,'sleighLoads':ceil(district['households']/50)}
def seal_manifest(_, district): return {**district,'manifestId':'MAN-'+district['district']}


def next_attempt(instance, item):
    """Only called inside activities. The real path uses the Dapr state API."""
    key=f'advent:{instance}:{item}'
    with DaprClient() as client:
        current=client.get_state('statestore',key)
        count=int(current.data or b'0')+1
        client.save_state('statestore',key,str(count))
    return count

def test_tube(_, value):
    n=next_attempt(value['instance'],value['tubeId'])
    if n<=value['failFirst']: raise RuntimeError('tube warming')
    return {'tubeId':value['tubeId'],'attempts':n}
class SupplierClosed(RuntimeError): pass
def order_replacement(_, value):
    if value['supplier']=='closed': raise SupplierClosed('supplier closed')
    return {'ordered':value['worn']}
def reservation(_, value):
    if value['step']=='assign-pilot' and not value['booking']['pilotAvailable']:
        raise RuntimeError('pilot unavailable')
    return value['step']
def compensation(_, step): return step

def stage(_, value):
    # Generator workflow, not an activity. No work is needed by the specification.
    if False: yield
    return {'stage':value,'status':'complete'}
def plan_region(_, region): return {'region':region,'legs':dict(north=4,east=3,south=5,west=2)[region]}
def check_airspace(_, value):
    n=next_attempt(value['instance'],'airspace')
    if n==1: raise RuntimeError('airspace unavailable')
    return 'clear'
def assemble(_, value):
    n=next_attempt(value['instance'],value['toy'])
    if value['toy']=='ROBOT' and n==1: raise RuntimeError('robot calibrating')
    return {'toy':value['toy'],'weightGrams':WEIGHTS[value['toy']]}
def paint(_, value):
    n=next_attempt(value['instance'],value['toy'])
    if value['toy']=='KITE' and n==1: raise RuntimeError('paint drying')
    return {'toy':value['toy'],'colour':value['colour'],'paintedBy':os.environ['APP_ID'],'attempts':n}
def quality_check(_, value):
    return {'passed':all(t['colour']==value['colour'] for t in value['toys']),'checkedBy':os.environ['APP_ID']}
def fuel_sleigh(_, loads): return {'fuelKg':loads*90,'fueledBy':os.environ['APP_ID']}


def challenge01(ctx, value):
    wishes=yield ctx.call_activity(extract_wishes,input=value)
    scored=yield ctx.call_activity(check_nice_list,input=wishes)
    return (yield ctx.call_activity(assign_gift,input=scored))

def challenge02(ctx, value):
    tasks=[ctx.call_activity(manufacture,input=t) for t in value['toys']]
    toys=yield wf.when_all(tasks)
    return {'crateId':value['crateId'],'totalToys':len(toys),'built':sum(not t['defective'] for t in toys),
            'defective':[t['toy'] for t in toys if t['defective']],
            'totalWeightGrams':sum(t['weightGrams'] for t in toys if not t['defective'])}

def challenge03(ctx, value):
    score=yield ctx.call_activity(score_conduct,input=value)
    band='naughty' if score<40 else 'nice' if score>60 else 'grey'
    verdict,decider=band,'automatic'
    if band=='grey':
        event=ctx.wait_for_external_event('verdict'); timer=ctx.create_timer(timedelta(seconds=20))
        winner=yield wf.when_any([event,timer])
        verdict,decider=(event.get_result()['verdict'],'operator') if winner==event else ('nice','timeout')
        if verdict not in ('nice','naughty'): raise ValueError('Invalid verdict')
    return dict(score=score,band=band,verdict=verdict,decidedBy=decider,giftBudget=100 if verdict=='nice' else 0)

def challenge04(ctx, value):
    reading=yield ctx.call_activity(read_telemetry,input=value)
    alerts=list(value['alerts']); cycle=value['cycle']
    for metric,threshold in [('heartRate',85),('harnessTension',400)]:
        if reading[metric]>threshold: alerts.append(dict(cycle=cycle,metric=metric,value=reading[metric]))
    if reading['flightReady'] or cycle>=value['cycleBudget']:
        return dict(status='flight-ready' if reading['flightReady'] else 'budget-exhausted',cyclesRun=cycle,alertCount=len(alerts),alerts=alerts)
    yield ctx.create_timer(timedelta(seconds=2))
    ctx.continue_as_new({**value,'cycle':cycle+1,'alerts':alerts})

def district(ctx, value):
    roster=yield ctx.call_activity(load_roster,input=value)
    capacity=yield ctx.call_activity(allocate_capacity,input=roster)
    return (yield ctx.call_activity(seal_manifest,input=capacity))

def challenge05(ctx, value):
    tasks=[ctx.call_child_workflow(district,input=d) for d in value['districts']]
    districts=yield wf.when_all(tasks)
    return {'planId':value['planId'],'districts':districts,'totalHouseholds':sum(d['households'] for d in districts),'totalSleighLoads':sum(d['sleighLoads'] for d in districts)}

def challenge06(ctx, value):
    tubes=yield wf.when_all([ctx.call_activity(test_tube,input={**t,'instance':ctx.instance_id},retry_policy=RETRY) for t in value['tubes']])
    worn=[t['tubeId'] for t in tubes if t['attempts']>1]
    try:
        replacement=yield ctx.call_activity(order_replacement,input={'worn':worn,'supplier':value['supplier']})
    except Exception as exc: replacement={'status':'failed','reason':str(exc)}
    return dict(totalAttempts=sum(t['attempts'] for t in tubes),wornCount=len(worn),worn=worn,replacement=replacement)

def challenge07(ctx, value):
    completed=[]; compensations=[]; failed=None
    try:
        for step in ['reserve-stock','reserve-wrapping-line','reserve-sleigh-bay','assign-pilot']:
            failed=step
            yield ctx.call_activity(step.replace('-','_'),input={'step':step,'booking':value},retry_policy=RETRY)
            completed.append(step)
    except Exception:
        for step in reversed(completed):
            release=step.replace('reserve-','release-')
            yield ctx.call_activity(release.replace('-','_'),input=release)
            compensations.append(release)
        return dict(status='compensated',failedStep=failed,completed=completed,compensations=compensations,compensationsRun=len(compensations))
    return dict(status='booked',completed=completed,compensationsRun=0)

def challenge08(ctx, value):
    completed=[]
    for index,name in enumerate(value['stages']):
        completed.append((yield ctx.call_child_workflow(stage,input=name)))
        if index<len(value['stages'])-1: yield ctx.create_timer(timedelta(seconds=value['holdSeconds']))
    decision=yield ctx.wait_for_external_event('go-no-go')
    if decision['decision']=='go': completed.append((yield ctx.call_child_workflow(stage,input='ignite')))
    return dict(status='launched' if decision['decision']=='go' else 'scrubbed',stagesCompleted=len(completed),stages=completed)

def route_v1(ctx, value):
    yield ctx.wait_for_external_event('dispatch')
    regions=[]
    for region in value['regions']: regions.append((yield ctx.call_activity(plan_region,input=region)))
    return dict(version='v1',regions=regions,totalLegs=sum(r['legs'] for r in regions))
def region_v2(ctx, region):
    result=yield ctx.call_activity(plan_region,input=region)
    yield ctx.call_activity(check_airspace,input={'instance':ctx.instance_id},retry_policy=RETRY)
    return result

def route_v2(ctx, value):
    yield ctx.wait_for_external_event('dispatch')
    regions=[]
    for region in value['regions']: regions.append((yield ctx.call_child_workflow(region_v2,input=region)))
    return dict(version='v2',regions=regions,totalLegs=sum(r['legs'] for r in regions))

def crate(ctx, value):
    toys=yield wf.when_all([ctx.call_activity(assemble,input={'toy':t,'instance':ctx.instance_id},retry_policy=RETRY) for t in value['toys']])
    return dict(crateId=value['crateId'],itemCount=len(toys),totalWeightGrams=sum(t['weightGrams'] for t in toys))
def challenge10(ctx, value):
    crates=yield wf.when_all([ctx.call_child_workflow(crate,input=c) for c in value['crates']])
    return dict(crates=crates,totalWeightGrams=sum(c['totalWeightGrams'] for c in crates))

def challenge11(ctx, value):
    tasks=[ctx.call_activity('paint',input={'toy':t,'colour':value['colour'],'instance':ctx.instance_id},app_id='southern-workshop',retry_policy=RETRY) for t in value['toys']]
    toys=yield wf.when_all(tasks)
    event=ctx.wait_for_external_event('shipment-confirmed'); timer=ctx.create_timer(timedelta(seconds=30))
    winner=yield wf.when_any([event,timer]); carrier=event.get_result()['carrier'] if winner==event else 'unconfirmed'
    checked=yield ctx.call_activity('quality_check',input={'toys':toys,'colour':value['colour']},app_id='southern-workshop')
    return dict(toys=toys,paintAttempts=sum(t['attempts'] for t in toys),carrier=carrier,quality=checked)

def challenge12(ctx, value):
    districts=yield wf.when_all([ctx.call_child_workflow(district,input=d) for d in value['districts']])
    loads=sum(d['sleighLoads'] for d in districts)
    fuel=yield ctx.call_activity('fuel_sleigh',input=loads,app_id='hangar',retry_policy=RETRY)
    decision=yield ctx.wait_for_external_event('go-no-go')
    return dict(launchId=value['launchId'],status='launched' if decision['decision']=='go' else 'scrubbed',districts=districts,totalSleighLoads=loads,**fuel)

WORKFLOWS=[challenge01,challenge02,challenge03,challenge04,challenge05,challenge06,challenge07,challenge08,route_v1,route_v2,challenge10,challenge11,challenge12,district,stage,region_v2,crate]
ACTIVITIES=[extract_wishes,check_nice_list,assign_gift,manufacture,score_conduct,read_telemetry,load_roster,allocate_capacity,seal_manifest,test_tube,order_replacement,plan_region,check_airspace,assemble]
RESERVATIONS=['reserve_stock','reserve_wrapping_line','reserve_sleigh_bay','assign_pilot']
RELEASES=['release_stock','release_wrapping_line','release_sleigh_bay']
