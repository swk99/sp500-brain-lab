import unittest
from unittest.mock import Mock, patch
from gate import book, sign, sqlite3
from brain import simulate
from research import ranks

class Tests(unittest.TestCase):
    def setUp(self):
        self.db = sqlite3.connect(':memory:')
        self.addCleanup(self.db.close)
        self.o = dict(id='one',symbol='MSFT',shares=2,pence=5000,timestamp=100)
        self.key = b't'*32

    def send(self, now=100, approve=True, halt=False, sig=None, **kw):
        o = self.o | kw
        with patch('gate.time.time',return_value=now):
            book(self.db,self.key,o,sig or sign(self.key,o),lambda d:{'MSFT'},
                 {'MSFT':5000,'IBM':5000},lambda _:approve,lambda:halt)

    def reject(self, **kw):
        with self.assertRaises(ValueError):
            self.send(**kw)

    def test_tampering(self): self.reject(shares=1,sig=sign(self.key,self.o))
    def test_clock(self):
        self.reject(now=161)
        self.reject(now=99)
        self.send(now=160)
    def test_daily(self):
        for i in range(5): self.send(id=str(i))
        self.reject()
    def test_duplicate(self):
        self.send()
        self.reject()
    def test_amount(self): self.reject(shares=3)
    def test_membership(self): self.reject(symbol='IBM')
    def test_halt(self): self.reject(halt=True)
    def test_approval(self): self.reject(approve=False)
    def test_lots(self):
        self.send()
        t=100+365*86400
        self.reject(id='two',shares=-1,now=t-1,timestamp=t-1)
        self.send(id='two',shares=-2,now=t,timestamp=t)
        self.reject(id='three',shares=-1,now=t,timestamp=t)
    def test_top500(self):
        with self.assertRaises(ValueError): simulate(None,'TOP500')
    def test_rank(self): self.assertEqual(ranks(dict(a=1,b=1,c=3)),dict(a=.5,b=.5,c=2))
    def test_sim(self):
        session=Mock()
        meta={'actions':{'POST':{'settings':{'children':{'universe':{'choices':[
            dict(value='TOPSP500',display_name='S&P 500')]}}}}}}
        def response(obj,headers={}):
            return Mock(status_code=200,headers=headers,json=lambda:obj)
        session.request.side_effect=[response(meta),response({},dict(Location='/simulations/a')),
                                     response(dict(alpha='a')),response({'is':{'ok':True}})]
        self.assertTrue(simulate(session,'TOPSP500')['ok'])
