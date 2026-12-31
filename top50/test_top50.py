import unittest, sqlite3, time, hmac, json
from model import plan, settle, agent
from boundary import receive


class Test(unittest.TestCase):
    def test_floor(self):
        for c in (100,99999,1000000):
            for r in (0,1,200,400,700):
                for f in (0,5000,10000):
                    self.assertGreaterEqual(settle(plan(c,r,0,f),r,-10000),c)
    def test_shortfall(self):
        self.assertLess(settle(plan(1000000,400,1000,10000),0,-10000),1000000)
    def test_infeasible(self):
        with self.assertRaises(ValueError): plan(100,0,1,0)
    def test_model(self):
        self.assertEqual(agent([]),0)
        self.assertEqual(agent([-1]*6),5000)
    def setUp(self):
        self.db=sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
    def send(self, stop=False, ok=True, tamper=False, **changes):
        o=dict(id='a'*32,ts=int(time.time()),instrument='XLG',fraction=10000)|changes
        body=json.dumps(o,sort_keys=True,separators=(',',':')).encode()
        key=b'x'*32
        mac=hmac.digest(key,b'POST /paper/v1/propose\n'+body,'sha256')
        return receive(self.db,key,body+b' ' if tamper else body,mac,
                       (time.gmtime().tm_year,250000,400,250),lambda *a:ok,lambda:stop)
    def test_reject(self):
        for kw in [dict(instrument='SPY'),dict(fraction=10001),dict(fraction=True),
                   dict(ts=0),dict(stop=True),dict(ok=False),dict(tamper=True),dict(order=1)]:
            with self.assertRaises(ValueError): self.send(**kw)
    def test_repeat(self):
        self.send()
        with self.assertRaises(sqlite3.IntegrityError): self.send()
        with self.assertRaises(sqlite3.IntegrityError): self.send(id='b'*32)
