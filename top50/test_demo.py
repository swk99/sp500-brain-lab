import unittest
from unittest.mock import patch
import demo


class Demo(unittest.TestCase):
    @patch.dict('os.environ', T212_DEMO_KEY='test',T212_DEMO_SECRET='fixture')
    @patch('demo.http.client.HTTPSConnection')
    def test_practice(self, connection):
        conn=connection.return_value
        response=conn.getresponse.return_value
        response.status=200
        response.read.return_value=b'{"id":1,"currency":"GBP","cash":{}}'
        self.assertTrue(demo.check())
        self.assertEqual(connection.call_args.args,('demo.trading212.com',))
        self.assertEqual(conn.request.call_args.args,('GET','/api/v0/equity/account/summary'))
        for status in (302,401,429,503):
            response.status=status
            with self.assertRaises(RuntimeError):
                demo.check()
        self.assertEqual(conn.request.call_count,5)
        self.assertEqual(conn.close.call_count,5)
