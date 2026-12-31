"""Offline control verification. No IP sockets, broker, or production credentials."""
import concurrent.futures as futures
import hmac
import json
from pathlib import Path
import secrets
import socket
import sqlite3
import ssl
import subprocess
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from boundary import receive


class TLS(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        def run(*args):
            subprocess.run(['openssl', *args], cwd=self.root, check=True,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=10)
        for name in ('localhost','proposer','other'):
            run('req','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:P-256',
                '-nodes','-days','1','-subj','/CN='+name,'-addext','subjectAltName=DNS:'+name,
                '-keyout',name+'.key','-out',name+'.crt')

    def handshake(self, identity=None, version=ssl.TLSVersion.TLSv1_3):
        server = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        server.minimum_version = ssl.TLSVersion.TLSv1_3
        server.load_cert_chain(self.root/'localhost.crt', self.root/'localhost.key')
        server.load_verify_locations(self.root/'proposer.crt')
        server.verify_mode = ssl.CERT_REQUIRED
        client = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        client.maximum_version = version
        client.load_verify_locations(self.root/'localhost.crt')
        if identity:
            client.load_cert_chain(self.root/(identity+'.crt'), self.root/(identity+'.key'))
        a,b = socket.socketpair()
        a.settimeout(3)
        b.settimeout(3)
        def accept():
            with server.wrap_socket(a,server_side=True) as peer:
                return peer.version(),peer.getpeercert(binary_form=True)
        with a,b,futures.ThreadPoolExecutor(1) as pool:
            result = pool.submit(accept)
            try:
                with client.wrap_socket(b,server_hostname='localhost'):
                    pass
            except ssl.SSLError:
                pass
            return result.result()

    def test_trusted(self):
        version,cert = self.handshake('proposer')
        self.assertEqual(version,'TLSv1.3')
        self.assertEqual(cert,ssl.PEM_cert_to_DER_cert((self.root/'proposer.crt').read_text()))

    def test_missing(self):
        with self.assertRaisesRegex(ssl.SSLError,'PEER_DID_NOT_RETURN_A_CERTIFICATE'):
            self.handshake()

    def test_untrusted(self):
        with self.assertRaisesRegex(ssl.SSLError,'CERTIFICATE_VERIFY_FAILED'):
            self.handshake('other')

    def test_older_protocol(self):
        with self.assertRaisesRegex(ssl.SSLError,'UNSUPPORTED_PROTOCOL'):
            self.handshake('proposer',ssl.TLSVersion.TLSv1_2)


class Ledger(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name)/'paper.db'
        self.key = secrets.token_bytes(32)
        self.now = int(time.time())
        self.policy = (time.gmtime(self.now).tm_year,250000,400,250)
        self.body = json.dumps(dict(id='1'*32,ts=self.now,instrument='XLG',fraction=10000),
                               sort_keys=True,separators=(',',':')).encode()

    def send(self, approve=lambda *args: True, halted=lambda: False, body=None, policy=None):
        body = self.body if body is None else body
        mac = hmac.digest(self.key,b'POST /paper/v1/propose\n'+body,'sha256')
        db = sqlite3.connect(self.path,timeout=5)
        try:
            return receive(db,self.key,body,mac,policy or self.policy,approve,halted)
        finally:
            db.close()

    def test_concurrent_duplicate(self):
        barrier = threading.Barrier(16,timeout=5)
        approvals=[]
        def attempt(_):
            barrier.wait()
            try:
                self.send(approve=lambda *a: approvals.append(1) is None)
                return True
            except sqlite3.IntegrityError:
                return False
        with futures.ThreadPoolExecutor(16) as pool:
            self.assertEqual(sum(pool.map(attempt,range(16))),1)
        self.assertEqual(len(approvals),1)
        with self.assertRaises(sqlite3.IntegrityError):
            self.send()
        db=sqlite3.connect(self.path)
        self.addCleanup(db.close)
        self.assertEqual(db.execute('SELECT count(*) FROM proposals').fetchone()[0],1)

    def test_halt_during_approval(self):
        state=iter([False,True])
        with self.assertRaisesRegex(ValueError,'time or halt'):
            self.send(halted=lambda: next(state))
        self.send()

    def test_expiry_during_approval(self):
        with patch('boundary.time.time',side_effect=[self.now,self.now+61]):
            with self.assertRaisesRegex(ValueError,'time or halt'):
                self.send()
        self.send()

    def test_approval_unavailable(self):
        def offline(*args):
            raise TimeoutError
        with self.assertRaises(TimeoutError):
            self.send(approve=offline)
        self.send()

    def test_size_limit(self):
        with self.assertRaisesRegex(ValueError,'size or key'):
            self.send(body=b' '*513)

    def test_cap(self):
        with self.assertRaisesRegex(ValueError,'paper cap'):
            self.send(policy=(self.policy[0],1000000,400,1000))


class Template(unittest.TestCase):
    def test_expected_directives_static_only(self):
        lines={line.strip() for line in Path(__file__).with_name('waf.conf').read_text().splitlines()}
        for setting in ('listen 127.0.0.1:8443 ssl;', 'ssl_verify_client on;',
                        'ssl_protocols TLSv1.3;', 'modsecurity on;', 'client_max_body_size 512;',
                        'proxy_next_upstream off;', 'location / { return 404; }'):
            self.assertIn(setting,lines)
