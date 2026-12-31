"""Local request filter for paper proposals. No network listener or execution path."""
import hmac
import json
import re
import time
from model import plan


def receive(db, key, body, mac, policy, approve, halted):
    # Trusted caller supplies policy, approval channel and clock. Never accept them from the model.
    if type(body) is not bytes or not 0 < len(body) <= 512 or len(key)<32:
        raise ValueError('size or key')
    if not hmac.compare_digest(hmac.digest(key,b'POST /paper/v1/propose\n'+body,'sha256'),mac):
        raise ValueError('authentication')
    o=json.loads(body.decode('ascii'))
    if (type(o) is not dict or set(o)!={'id','ts','instrument','fraction'} or
        json.dumps(o,sort_keys=True,separators=(',',':')).encode()!=body or
        type(o['id']) is not str or not re.fullmatch('[0-9a-f]{32}',o['id']) or
        o['instrument']!='XLG' or type(o['ts']) is not int):
        raise ValueError('schema')
    year,capital,rate,costs=policy
    reserve,amount=plan(capital,rate,costs,o['fraction'])
    if not 0 < amount <= 10000:
        raise ValueError('paper cap')
    def check():
        now=int(time.time())
        if time.gmtime(now).tm_year!=year or not 0<=now-o['ts']<=60 or halted() is not False:
            raise ValueError('time or halt')
    check()
    with db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE IF NOT EXISTS proposals(id TEXT PRIMARY KEY, year INTEGER UNIQUE, body BLOB, reserve INTEGER, amount INTEGER)')
        db.execute('INSERT INTO proposals VALUES(?,?,?,?,?)',(o['id'],year,body,reserve,amount))
        if approve(body,policy,reserve,amount) is not True:
            raise ValueError('approval')
        check()
    return reserve,amount
