"""Experimental research-only BRAIN client. No alpha submission or trading."""
import getpass
import sys
import time
from urllib.parse import urljoin, urlsplit
from research import ALPHA

BASE = 'https://api.worldquantbrain.com'


def simulate(session, universe):
    if universe not in ('SP500','SPX500','S&P500'):
        raise ValueError('Exact S&P 500 universe required')
    def call(method, path, **kw):
        url = urljoin(BASE, path)
        if urlsplit(url)[:2] != ('https','api.worldquantbrain.com'):
            raise ValueError('unexpected origin')
        r = session.request(method,url,timeout=30,allow_redirects=False,**kw)
        if not 200 <= r.status_code < 300:
            raise RuntimeError(f'BRAIN status {r.status_code}')
        return r
    meta = call('OPTIONS','/simulations').json()
    choices = meta['actions']['POST']['settings']['children']['universe']['choices']
    if isinstance(choices,dict):
        choices = choices['instrumentType']['EQUITY']['region']['USA']
    if not any(isinstance(x,dict) and x.get('value') == universe and
               'S&P 500' in x.get('display_name','').upper() for x in choices):
        raise ValueError('No verified S&P 500 choice. Stop.')
    settings = dict(instrumentType='EQUITY',region='USA',universe=universe,delay=1,
                    decay=0,neutralization='MARKET',truncation=0.08,pasteurization='ON',
                    unitHandling='VERIFY',nanHandling='OFF',language='FASTEXPR',visualization=False)
    r = call('POST','/simulations',json=dict(type='REGULAR',settings=settings,regular=ALPHA))
    progress = r.headers['Location']
    for _ in range(60):
        r = call('GET',progress)
        delay = float(r.headers.get('Retry-After',0))
        if delay:
            time.sleep(min(delay,60))
            continue
        result = r.json()
        if not result.get('alpha'):
            raise RuntimeError(result.get('status','unknown'))
        return call('GET','/alphas/'+result['alpha']).json()['is']
    raise TimeoutError('Check simulation history before retrying')


if __name__ == '__main__':
    import requests
    if len(sys.argv)!=3 or sys.argv[2]!='--authorized':
        sys.exit('Usage: python brain.py VERIFIED_CODE --authorized')
    with requests.Session() as session:
        response = session.post(BASE+'/authentication',auth=(input('Email: '),getpass.getpass()),
                                allow_redirects=False,timeout=30)
        if response.status_code not in (200,201):
            sys.exit('Authentication incomplete')
        print(simulate(session,sys.argv[1]))
