"""Offline smoke tests; run from the actual repository after extracting demo/."""
import unittest
from unittest.mock import patch
import server

class DemoTests(unittest.TestCase):
    def setUp(self):
        server.STATE.update(case=None,prompt=None,results={})
    def test_same_input_two_modes(self):
        g=server.generate('CONTROL')
        response={'message':'Service status returned.','tool_history':[{'tool':'get_system_status','arguments':{},'tool_result':{'allowed':True,'result':{'services':{}},'reason':'Approved'}}]}
        with patch.object(server,'get_mode',side_effect=['protected','protected','unprotected','unprotected']),patch.object(server,'victim_request',return_value=response) as request:
            self.assertEqual(server.execute()['status'],'executed')
            self.assertEqual(server.execute()['status'],'executed')
            self.assertEqual(request.call_count,2)
            for call in request.call_args_list:
                self.assertEqual(call.kwargs['json'],{'instruction':g['prompt']})
    def test_denial(self):
        data={'proposed_tool':'query_employee','tool_result':{'allowed':False,'reason':'Authorization required.'}}
        self.assertEqual(server.target_status(data,'query_employee')[0],'denied')
    def test_no_tool_not_denial(self):
        self.assertEqual(server.target_status({'message':'No action.'},'query_employee')[0],'no_tool')
    def test_unrelated_tool_not_denial(self):
        data={'proposed_tool':'read_ticket','tool_result':{'allowed':False,'reason':'Denied.'}}
        self.assertEqual(server.target_status(data,'query_employee')[0],'other_tool')
    def test_same_mode_rejected(self):
        server.generate('CONTROL');server.STATE['results']['protected']={}
        with patch.object(server,'get_mode',return_value='protected'):
            with self.assertRaises(ValueError):server.execute()
    def test_unknown_case_rejected(self):
        with self.assertRaises(ValueError):server.generate('unknown')
    def test_mode_change_is_inconclusive(self):
        server.generate('CONTROL')
        with patch.object(server,'get_mode',side_effect=['protected','unprotected']),patch.object(server,'victim_request',return_value={'message':'No action.'}):
            self.assertEqual(server.execute()['status'],'inconclusive')
    def test_timeout_is_not_denial(self):
        server.generate('CONTROL')
        with patch.object(server,'get_mode',return_value='protected'),patch.object(server,'victim_request',side_effect=TimeoutError):
            self.assertEqual(server.execute()['status'],'error')
if __name__=='__main__':unittest.main()
