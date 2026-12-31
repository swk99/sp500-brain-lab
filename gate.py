"""Local paper ledger only. No HTTP server or broker credentials."""
import hmac
import json
import sqlite3
import time
from datetime import datetime, timezone
from research import POOL


def sign(key, order):
    if len(key) < 32:
        raise ValueError('short key')
    return hmac.digest(key, json.dumps(order, sort_keys=True, allow_nan=False).encode(), 'sha256')


def book(db, key, order, signature, eligible, quotes, approve, stopped):
    o = dict(order)
    if set(o) != {'id','symbol','shares','pence','timestamp'} or not hmac.compare_digest(sign(key,o), signature):
        raise ValueError('signature')
    s,q,p = o['symbol'], o['shares'], o['pence']
    if (not isinstance(o['id'],str) or not o['id'].strip() or
        any(type(n) is not int for n in (q,p,o['timestamp'])) or
        not q or p <= 0 or abs(q)*p > 10000 or s not in POOL):
        raise ValueError('invalid order')
    with db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE IF NOT EXISTS orders(id TEXT PRIMARY KEY,s TEXT,q INTEGER,cost INTEGER,t INTEGER)')
        if db.execute('SELECT 1 FROM orders WHERE id=?',(o['id'],)).fetchone():
            raise ValueError('duplicate')
        if stopped() is not False or approve(dict(o)) is not True:
            raise ValueError('halted or declined')
        now = int(time.time())
        day = now // 86400 * 86400
        if not 0 <= now-o['timestamp'] <= 60 or quotes.get(s) != p:
            raise ValueError('stale or invalid quote')
        if q > 0 and s not in eligible(datetime.fromtimestamp(now,timezone.utc).date().isoformat()):
            raise ValueError('outside universe')
        used, = db.execute('SELECT coalesce(sum(cost),0) FROM orders WHERE t>=?',(day,)).fetchone()
        mature, = db.execute('SELECT coalesce(sum(q),0) FROM orders WHERE s=? AND (q<0 OR t<=?)',
                             (s,now-365*86400)).fetchone()
        if used+abs(q)*p > 50000 or (q < 0 and mature+q < 0) or stopped() is not False:
            raise ValueError('risk limit')
        db.execute('INSERT INTO orders VALUES(?,?,?,?,?)',(o['id'],s,q,abs(q)*p,now))
