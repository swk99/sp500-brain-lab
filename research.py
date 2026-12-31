"""Annual long-only research, Python 3.11+, standard library."""
import csv
import datetime as dt
import math
import statistics as stats
import sys
from pathlib import Path

POOL = "MSFT AMZN GOOGL ORCL CRM ADBE IBM NOW INTU ADSK NVDA AMD INTC QCOM TXN AVGO MU AMAT LRCX KLAC".split()
ALPHA = "rank(ts_delay(close, 21) / ts_delay(close, 252) - 1) * rank(1 / ts_std_dev(returns, 252))"


def members(folder, day):
    with (folder / 'intervals.csv').open() as f:
        return {r['ticker'] for r in csv.DictReader(f)
                if r['start_date'] <= day < (r['end_date'] or '9999-12-31')}


def prices(folder, ticker):
    with (folder / (ticker + '.csv')).open() as f:
        data = {}
        for r in csv.DictReader(f):
            d, p = r['Date'], float(r['Adj Close'])
            if d in data or not math.isfinite(p) or p < 0:
                raise ValueError(ticker + ' invalid data')
            data[d] = p
        return data


def ranks(values):
    return {k: sum((x < v) + 0.5 * (x == v) for x in values.values()) - 0.5
            for k, v in values.items()}


def select(history):
    mom, inv = {}, {}
    for s, p in history.items():
        if len(p) != 253 or min(p) <= 0:
            raise ValueError(s)
        mom[s] = p[-22] / p[0] - 1
        inv[s] = 1 / stats.pstdev(b/a-1 for a, b in zip(p, p[1:]))
    m, v = ranks(mom), ranks(inv)
    return sorted(history, key=lambda s: (-m[s]*v[s], s))[:5]


def run(folder, entry, bps=15):
    if not 0 <= bps < 10000:
        raise ValueError('cost')
    if not set(POOL) <= members(folder, entry):
        raise ValueError('pool includes non-member')
    data = {s: prices(folder, s) for s in POOL}
    days = sorted(data['MSFT'])
    i = days.index(entry)
    if i < 253 or not set(POOL) <= members(folder, days[i-1]):
        raise ValueError('insufficient history or non-member')
    end = (dt.date.fromisoformat(entry) + dt.timedelta(days=365)).isoformat()
    exit_day = next(d for d in days if d >= end)
    window = days[i-253:days.index(exit_day)+1]
    for s, series in data.items():
        if sorted(d for d in series if window[0] <= d <= exit_day) != window:
            raise ValueError(s + ' missing observation or unresolved delisting')
    picks = select({s: [p[d] for d in window[:253]] for s,p in data.items()})

    def net(names):
        gross = stats.mean(data[s][exit_day]/data[s][entry] for s in names)
        return gross * (1-bps/10000)/(1+bps/10000)-1

    return entry, exit_day, picks, net(picks), net(POOL)


if __name__ == '__main__':
    for date in sys.argv[2:]:
        a,b,p,x,y = run(Path(sys.argv[1]), date)
        print(a,b,','.join(p),f'{x:.2%} {y:.2%} {(x-y)*100:+.2f}pp')
