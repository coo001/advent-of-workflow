"""Management adapter contract only: HTTP handlers called in memory, no server."""
import io,json,unittest
from unittest.mock import Mock,patch
import sys,pathlib
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parents[1]/'challenge-08'))
import management
class Management(unittest.TestCase):
    def invoke(self,path,body):
        handler=object.__new__(management.Handler); handler.path=path
        raw=json.dumps(body).encode(); handler.headers={'Content-Length':str(len(raw))}
        handler.rfile=io.BytesIO(raw); replies=[]; handler.send=lambda code,value:replies.append((code,value))
        client=Mock(spec=management.DaprWorkflowClient)
        with patch.object(management,'DaprWorkflowClient',return_value=client): handler.do_POST()
        return replies[0],client
    def test_start_is_asynchronous(self):
        response,client=self.invoke('/instances',{'stages':['fuel'],'holdSeconds':30})
        self.assertEqual(response[0],202); client.schedule_new_workflow.assert_called_once()
        client.wait_for_workflow_completion.assert_not_called(); client.close.assert_called_once()
    def test_management_routes(self):
        for route,method in [('pause','pause_workflow'),('resume','resume_workflow'),('terminate','terminate_workflow'),('purge','purge_workflow'),('event','raise_workflow_event')]:
            result,client=self.invoke('/instances/id/'+route,{'decision':'go'})
            self.assertEqual(result[0],202); getattr(client,method).assert_called_once()
    def test_rerun_uses_sdk_or_is_explicitly_blocked(self):
        # Adapts to the SDK on PYTHONPATH: 1.18.3 lacks the method (501); 1.19.1 has it (202). Mock client, not Dapr.
        if hasattr(management.DaprWorkflowClient,'rerun_workflow_from_event'):
            handler=object.__new__(management.Handler); handler.path='/instances/id/rerun'
            raw=json.dumps({'eventId':3,'newInstanceId':'r1'}).encode(); handler.headers={'Content-Length':str(len(raw))}
            handler.rfile=io.BytesIO(raw); replies=[]; handler.send=lambda code,value:replies.append((code,value))
            client=Mock(spec=management.DaprWorkflowClient); client.rerun_workflow_from_event.return_value='r1'
            with patch.object(management,'DaprWorkflowClient',return_value=client): handler.do_POST()
            self.assertEqual(replies[0][0],202); client.rerun_workflow_from_event.assert_called_once_with('id',3,new_instance_id='r1')
            client.schedule_new_workflow.assert_not_called()
        else:
            result,client=self.invoke('/instances/id/rerun',{'eventId':1})
            self.assertEqual(result[0],501); client.schedule_new_workflow.assert_not_called()
    def test_invalid_route(self): self.assertEqual(self.invoke('/bad',{})[0][0],404)
