"""Start only in a fresh, explicitly prepared Dapr environment."""
import os, signal
import dapr.ext.workflow as wf
import workflows as w
app=os.environ.get('APP_ID','station')
runtime=wf.WorkflowRuntime()
if app=='station':
    for fn in w.WORKFLOWS:
        if fn is w.route_v2 and os.environ.get('ENABLE_V2')!='1': continue
        runtime.register_workflow(fn)
    for fn in w.ACTIVITIES: runtime.register_activity(fn)
    def bind(fn, name):
        def activity(ctx, value): return fn(ctx, value)
        activity.__name__=name
        return activity
    for name in w.RESERVATIONS: runtime.register_activity(bind(w.reservation,name))
    for name in w.RELEASES: runtime.register_activity(bind(w.compensation,name))
elif app=='southern-workshop':
    runtime.register_activity(w.paint); runtime.register_activity(w.quality_check)
elif app=='hangar': runtime.register_activity(w.fuel_sleigh)
else: raise ValueError('Unsupported APP_ID')
if __name__=='__main__':
    runtime.start()
    try: signal.pause()
    finally: runtime.shutdown()
