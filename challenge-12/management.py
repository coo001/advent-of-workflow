"""Challenge 12 HTTP management API (stdlib server on 127.0.0.1:18088) in front of the workflow client."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
from uuid import uuid4
import grpc
from dapr.ext.workflow import DaprWorkflowClient
class Handler(BaseHTTPRequestHandler):
    def send(self, code, data):
        raw=json.dumps(data,default=str).encode(); self.send_response(code)
        self.send_header('Content-Type','application/json'); self.end_headers(); self.wfile.write(raw)
    def do_GET(self):
        parts=self.path.strip('/').split('/'); c=DaprWorkflowClient()
        try:
            if len(parts)==3 and parts[0]=='instances' and parts[2]=='history':
                hist=getattr(c,'get_workflow_history',None)
                if hist is None: return self.send(501,{'blocked':'Installed SDK lacks get_workflow_history.'})
                return self.send(200,[dict(eventId=e.event_id,type=str(e.event_type),rerunnable=e.is_rerunnable,name=getattr(e,'name',None)) for e in hist(parts[1])])
            instance=parts[-1]
            state=c.get_workflow_state(instance)
            self.send(200,state.to_json() if state else {'error':'not found'})
        finally: c.close()
    def do_POST(self):
        try: self._post()
        except grpc.RpcError as e: self.send(404 if e.code()==grpc.StatusCode.NOT_FOUND else 502,{'error':e.code().name,'details':e.details()})
    def _post(self):
        parts=self.path.strip('/').split('/'); body=json.loads(self.rfile.read(int(self.headers.get('Content-Length',0))) or '{}'); c=DaprWorkflowClient()
        try:
            if parts==['instances']:
                instance=str(uuid4()); c.schedule_new_workflow('challenge12',instance_id=instance,input=body)
                return self.send(202,dict(instanceId=instance,statusUrl='/instances/'+instance))
            if len(parts)!=3 or parts[0]!='instances': return self.send(404,{'error':'unknown route'})
            _,instance,action=parts
            if action=='rerun':
                rerun=getattr(c,'rerun_workflow_from_event',None)
                if rerun is None: return self.send(501,{'blocked':'Installed SDK lacks rerun_workflow_from_event. A fresh start is not a rerun.'})
                if 'eventId' not in body or not isinstance(body['eventId'],int): return self.send(400,{'error':'integer eventId required'})
                options={}
                if 'input' in body: options['input']=body['input']
                if 'newInstanceId' in body: options['new_instance_id']=body['newInstanceId']
                try: new_id=rerun(instance,body['eventId'],**options)
                except grpc.RpcError as e:
                    code=e.code(); return self.send(404 if code==grpc.StatusCode.NOT_FOUND else 409 if code in(grpc.StatusCode.FAILED_PRECONDITION,grpc.StatusCode.ALREADY_EXISTS) else 502,{'error':code.name,'details':e.details()})
                return self.send(202,{'instanceId':new_id,'sourceInstanceId':instance,'statusUrl':'/instances/'+new_id})
            if action=='event': c.raise_workflow_event(instance,'go-no-go',data=body)
            elif action=='terminate': c.terminate_workflow(instance)
            elif action=='pause': c.pause_workflow(instance)
            elif action=='resume': c.resume_workflow(instance)
            elif action=='purge': c.purge_workflow(instance)
            else: return self.send(404,{'error':'unknown action'})
            self.send(202,{'accepted':action,'instanceId':instance})
        finally: c.close()
if __name__=='__main__': HTTPServer(('127.0.0.1',18088),Handler).serve_forever()
