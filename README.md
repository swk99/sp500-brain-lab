# S&P 500 research lab

Local USD long-only pilot. Python 3.11+. No live or demo broker access.
Run in a fresh directory from the repository root.

    python -m unittest
    python download.py
    python research.py data 2022-01-03 2023-01-04

[Historical membership](https://github.com/fja05680/sp500) and
[adjusted prices](https://github.com/burakbayramli/alldata/tree/af626936edccd6a867194da91d5ca50c99c79ed4/sp500/2010-2024)
are external inputs. Pilot used CSV slices via GitHub. Downloader is provided for replication.
Membership history may be revised. MSFT dates serve as trading calendar.
Missing observations stop the run. A delisting needs verified proceeds and a cash series through exit.

| Entry | Exit | Top five at 20% each | Net | Equal 20 | Difference |
|---|---|---|---:|---:|---:|
|2022-01-03|2023-01-03|MSFT GOOGL INTU ORCL TXN|-24.03%|-33.88%|+9.84 pp|
|2023-01-04|2024-01-04|IBM ORCL TXN AVGO MSFT|38.68%|63.02%|-24.34 pp|

Retrospective fixed semiconductor and cloud/software shortlist. Check S&P membership at signal and entry.
Rank 252-to-21 session momentum and inverse 252-session volatility separately at prior close.
Multiply zero-based midranks, break ties alphabetically. Buy next close and sell first close after at least
365 calendar days. Initial weights can drift. Assume 15 bps each way, fractional units, no FX or tax.
These are isolated windows with selection and survival bias. No stage 1 pass or capital guarantee.

## BRAIN research
See ALPHA in research.py. Only with API permission and verified exact historical S&P 500 support,
install requests and run python brain.py VERIFIED_CODE --authorized replacing VERIFIED_CODE.
Experimental schema and code allowlist are unverified. Unknown metadata stops the run.
Never substitute TOP500. This market-neutral simulation ranks the whole index and is separate from local selection.
No alpha submission. No credentials in files. Tests use mocked responses only.

## Paper ledger
gate.book takes an authenticated intent, trusted local quotes in GBP pence, date-aware eligibility,
an independent approval callback and a halt callback. Use a persistent SQLite connection per worker.
Whole shares only, immediate simulated fills, UTC daily limits, FIFO maturity. Keep keys outside Git.
Portfolio sizing is separate. No HTTP, VGate, external order routing, broker reconciliation or floor model.
Before any demo connection, enforce current portfolio limits, reserve exposure, reconcile ambiguous fills
without retransmission and verify broker instrument mapping. Three months of supervised operation remain outstanding.
