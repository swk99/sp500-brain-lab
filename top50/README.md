# Annual Top 50 paper experiment

This isolated experiment supersedes the earlier 20-name basket for this target.
Only one equity proxy, [XLG](https://www.invesco.com/us/en/financial-products/etfs/invesco-sp-500-top-50-etf.html).
No BRAIN TOPSP500 substitution. No broker integration or live trading.
Run from top50 with Python 3.11+ using python model.py and python -m unittest.

## Two mandates

Strict equity-only means accepting losses. The separate floor scenario needs a non-equity reserve.
[USD total returns](https://totalrealreturns.com/n/XLG) include reinvested dividends.
The annual model uses 2014–2019 to start, then adds each realized return after making its decision.
Three nearest prior annual returns vote using their next-year signs. A negative majority halves
the equity budget. This tiny training set is exploratory. The model did not reduce exposure in this sample.

Year | XLG USD | Hypothetical mixed | Reserve only
---|---:|---:|---:
2020 | 24.15% | 4.65% | 3.90%
2021 | 30.77% | 4.90% | 3.90%
2022 | -24.29% | 2.84% | 3.90%
2023 | 38.16% | 5.18% | 3.90%
2024 | 33.49% | 5.00% | 3.90%
2025 | 19.51% | 4.48% | 3.90%

Each independent scenario starts at 10,000, deducts 10 for costs, and assumes a certain
4% same-currency reserve return at exactly one year. Reserve 9,615.39 and risk at most 374.61.
The reserve alone then covers starting nominal wealth assuming payment in full, no extra
costs or taxes, no early exit and fully paid equity with no leverage. No historical yield
series, FX, tracking of lots or intra-year protection. At zero actual reserve return and
total equity loss, wealth falls to 9,615.39. For GBP use verified net GBP maturity proceeds
and GBP equity returns. The research example exceeds the separate £100 paper cap.

## Proposed network boundary

Offline agent -> isolated signer -> loopback mTLS nginx + blocking ModSecurity/OWASP CRS
-> private Unix socket adapter -> independent policy and human approval -> SQLite proposal log.
No execution route. Only the offline model and local boundary function have been run.
The nginx template is untested and inactive. No socket adapter is installed. Never expose the origin.
Before deployment verify CRS blocking and JSON parsing, reject duplicate headers, validate
certificate identity, decode one signature, enforce an independent trusted annual policy,
isolate approval from the agent, bind the displayed plan to approval, protect the database
against rollback, export immutable audit logs and test missing dependencies and concurrent replay.
Deny egress and broker credentials. VGate may run in shadow after validation.
The local ledger allows one approved proposal per UTC year and caps each at £100
when denominated in pence. No sales, cash transfers or automatic retries. It does not
enforce 365-day holding across year boundaries. Do not convert proposals into orders.
