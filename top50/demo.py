"""Explicit read-only practice account check. No redirects, retries or order methods."""
import base64
import http.client
import json
import os
import ssl


def check():
    key = os.environ['T212_DEMO_KEY']
    secret = os.environ['T212_DEMO_SECRET']
    if not key or not secret or ':' in key:
        raise ValueError('Missing practice credentials')
    auth = base64.b64encode(f'{key}:{secret}'.encode()).decode()
    conn = http.client.HTTPSConnection('demo.trading212.com', timeout=8,
                                       context=ssl.create_default_context())
    try:
        conn.request('GET', '/api/v0/equity/account/summary',
                     headers={'Authorization':'Basic '+auth})
        response = conn.getresponse()
        if response.status != 200:
            raise RuntimeError(f'Demo HTTP {response.status}')
        data = json.loads(response.read(65537))
        if not isinstance(data,dict) or not {'id','currency','cash'} <= data.keys():
            raise ValueError('Unexpected demo response')
        return True
    finally:
        conn.close()


if __name__ == '__main__':
    check()
    print('Practice account read verified')
