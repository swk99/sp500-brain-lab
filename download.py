"""Fetch research inputs into a new directory."""
from pathlib import Path
from urllib.request import urlopen
from research import POOL

root = Path('data')
root.mkdir()
def fetch(path, name):
    with urlopen('https://raw.githubusercontent.com/'+path,timeout=60) as r:
        (root/name).write_bytes(r.read())

fetch('fja05680/sp500/master/S%26P%20500%20Ticker%20Intervals.csv','intervals.csv')
for s in POOL:
    fetch('burakbayramli/alldata/af626936edccd6a867194da91d5ca50c99c79ed4/sp500/2010-2024/'+s+'.csv',s+'.csv')
