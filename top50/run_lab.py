"""Disposable loopback-only test. No broker or persistent credentials."""
from pathlib import Path
import contextlib, hmac, http.client, json, os, secrets, socketserver
import sqlite3, ssl, subprocess, tempfile, threading, time
from adapter import Adapter, PATH

ROOT=Path(os.environ.get('LAB_ROOT','/')).resolve()
HERE=Path(__file__).parent.resolve()


def lab(d):
    for name in ('localhost','client','other'):
        subprocess.run(['openssl','req','-x509','-newkey','ec','-pkeyopt','ec_paramgen_curve:P-256',
            '-nodes','-days','1','-subj','/CN='+name,'-addext','subjectAltName=DNS:'+name+',IP:127.0.0.1',
            '-keyout',d/(name+'.key'),'-out',d/(name+'.crt')],check=True,stderr=subprocess.PIPE)
    rules=(HERE/'blocking.conf').read_text().replace('Include /',f'Include {ROOT}/')
    (d/'rules').write_text(rules)
    template=(HERE/'waf.conf').read_text()
    for old,new in [('server.pem','localhost.crt'),('server.key','localhost.key'),
                    ('proposer-ca.pem','client.crt')]:
        template=template.replace('/run/pki/'+old,str(d/new))
    template=template.replace('/run/paper/adapter.sock',str(d/'socket')).replace(
        '/etc/modsecurity/blocking-crs.conf',str(d/'rules'))
    try:
        app=socketserver.UnixStreamServer(str(d/'socket'),Adapter)
    except PermissionError:
        if os.environ.get("LAB_TCP") != "1": raise
        print("Lab transport: loopback TCP instead of Unix socket")
        app=socketserver.TCPServer(('127.0.0.1',0),Adapter)
        template=template.replace(f"unix:{d}/socket:",f"127.0.0.1:{app.server_address[1]}")
    modules=ROOT/'usr/lib/nginx/modules'
    (d/'nginx.conf').write_text(f"""
load_module {modules}/ndk_http_module.so;
load_module {modules}/ngx_http_modsecurity_module.so;
daemon off;
master_process off;
pid {d}/pid;
error_log {d}/error.log info;
events {{}}
http {{
access_log off;
client_body_temp_path {d}/body;
proxy_temp_path {d}/proxy;
fastcgi_temp_path {d}/fast;
uwsgi_temp_path {d}/uwsgi;
scgi_temp_path {d}/scgi;
{template}
}}
""")
    cmd=[ROOT/'usr/sbin/nginx','-p',str(d),'-c',str(d/'nginx.conf'),'-e','stderr']
    subprocess.run(cmd+['-t'],check=True)
    app.calls=0
    app.decisions=[]
    app.key=secrets.token_bytes(32)
    app.db=d/'paper.db'
    app.policy=(time.gmtime().tm_year,250000,400,250)
    app.approve=lambda *args: True  # fixture only
    app.halted=lambda: False
    app.history=lambda: ''
    threading.Thread(target=app.serve_forever,daemon=True).start()

    @contextlib.contextmanager
    def edge():
        p=subprocess.Popen(cmd)
        try:
            for _ in range(100):
                if p.poll() is not None:
                    raise RuntimeError('nginx exited')
                if (d/'pid').exists() and (d/'pid').read_text().strip()==str(p.pid):
                    break
                time.sleep(.03)
            else:
                raise TimeoutError()
            yield
        finally:
            if p.poll() is None:
                p.terminate()
            p.wait(timeout=5)

    def probe(label,expected,client='client',signature=True,body=None,extra=None):
        ctx=ssl.create_default_context(cafile=str(d/'localhost.crt'))
        if client:
            ctx.load_cert_chain(d/(client+'.crt'),d/(client+'.key'))
        conn=http.client.HTTPSConnection('127.0.0.1',8443,context=ctx,timeout=5)
        if body is None:
            body=json.dumps(dict(id='a'*32,ts=int(time.time()),instrument='XLG',fraction=10000),
                            sort_keys=True,separators=(',',':')).encode()
        headers={'Content-Type':'application/json','Accept':'application/json','User-Agent':'PaperLab'}
        if signature:
            headers['X-Signature']=hmac.digest(app.key,b'POST /paper/v1/propose\n'+body,'sha256').hex()
        headers.update(extra or {})
        try:
            conn.request('POST',PATH,body,headers)
            r=conn.getresponse()
            code=r.status
            r.read()
        finally:
            conn.close()
        print(label,code,'adapter calls',app.calls,flush=True)
        if code!=expected:
            raise AssertionError(label)
    try:
        with edge():
            probe('missing certificate',400,None)
            probe('untrusted certificate',400,'other')
            probe('missing signature',403,signature=False)
            probe('invalid JSON',403,body=b'{')
            if app.calls: raise AssertionError('unexpected forwarding')
        with edge():
            probe('CRS header policy',403,extra={'Accept-Charset':'utf-8'})
            if app.calls or '920450' not in (d/'error.log').read_text():
                raise AssertionError('CRS evidence missing')
            app.approve=lambda *args: False
            probe('approval refused',403)
            app.approve=lambda *args: True
            app.halted=lambda: True
            probe('halted',403)
            app.halted=lambda: False
        with edge():
            probe('oversize',413,body=b' '*513)
            probe('invalid MAC',403,extra={'X-Signature':'00'*32})
            app.history=lambda:'RA'
            probe('VGate block',403)
        with edge():
            app.history=lambda:'??'
            probe('VGate hold',403)
            app.history=lambda:'N'
            probe('paper commit',201)
            probe('duplicate',409)
            probe('rate limit',503)
        if app.decisions!=['ALLOW','BLOCK','HOLD','ALLOW'] or app.calls!=7:
            raise AssertionError((app.decisions,app.calls))
        with contextlib.closing(sqlite3.connect(app.db)) as db:
            if db.execute('select count(*) from proposals').fetchone()!=(1,):
                raise AssertionError('ledger')
        print('Verified one paper row and',app.decisions)
    except Exception:
        print((d/'error.log').read_text()[-1600:])
        raise
    finally:
        app.shutdown()
        app.server_close()


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        lab(Path(tmp))
