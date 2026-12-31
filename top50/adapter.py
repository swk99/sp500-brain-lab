"""Private paper lab adapter. Session evidence and approval are injected by the host."""
from http.server import BaseHTTPRequestHandler
import sqlite3
from boundary import receive
from vgate_policy import decide

PATH = '/paper/v1/propose'


class Adapter(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_POST(self):
        app = self.server
        app.calls += 1
        self.connection.settimeout(3)
        def one(name):
            values = self.headers.get_all(name, [])
            if len(values)!=1:
                raise ValueError(name)
            return values[0]
        try:
            n = int(one('Content-Length'))
            if (self.path != PATH or one('Content-Type') != 'application/json'
                    or 'Transfer-Encoding' in self.headers or not 0 < n <= 512):
                raise ValueError('request')
            mac = bytes.fromhex(one('X-Signature'))
            body = self.rfile.read(n)
            if len(body)!=n:
                raise ValueError('short read')
            def authorize(*details):
                # Single pinned client in this lab. Never accept history from a request.
                history = app.history()
                if type(history) is not str or len(history)>64:
                    return False
                verdict = decide(history+'S')
                app.decisions.append(verdict)
                return verdict == 'ALLOW' and app.approve(*details) is True
            db = sqlite3.connect(app.db,timeout=2)
            try:
                receive(db,app.key,body,mac,app.policy,authorize,app.halted)
            finally:
                db.close()
            code=201
        except sqlite3.IntegrityError:
            code=409
        except (ValueError,TypeError):
            code=403
        except Exception:
            code=503
        self.send_response(code)
        self.send_header('Content-Length','0')
        self.end_headers()
