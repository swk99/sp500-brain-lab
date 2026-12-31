**Historical baseline. See [runtime verification](RUNTIME.md) for the subsequent integration run.**

# Offline security verification

Run python -m unittest from the repository root and separately from top50.
The latter includes python -m unittest -v test_defense. Requires Python 3.11+
with SQLite and TLS 1.3, Unix socket pairs and OpenSSL 3 CLI.

12 root tests and 17 Top 50 tests passed. Eleven new tests cover these controls.

* TLS via local socket pairs and ephemeral, directly trusted self-signed certificates.
  The trusted client negotiated TLS 1.3. Missing client certificate, unknown certificate
  and TLS 1.2 were rejected by the server. No production PKI or certificate rotation tested.
* The SQLite paper ledger accepted exactly one of 16 concurrent identical proposals.
  The approval callback ran once. A repeat after reopening the database was rejected.
  Five additional runs repeated the concurrency check with fresh ledgers.
* Expiry and halt during approval and approval timeout left the same proposal eligible
  for a subsequent valid attempt. Oversize and over-budget proposals were rejected.
* One static test checks seven expected nginx directives. It cannot validate syntax,
  include files, request handling, actual CRS blocking or rate limits.

## Deployment decision

Keep external access and broker routing disabled. No end-to-end HTTP test was run.
The runner lacks nginx and ModSecurity. The private adapter, blocking CRS configuration
and VGate integration are absent. The Python TLS fixture is independent of nginx.
No live service or external financial account was exercised.

Before enabling a paper endpoint, verify nginx configuration and effective blocking mode,
test trusted client identity and denial cases through the actual adapter, verify both HTTP
responses and ledger state, and exercise service outages and certificate rollover.
The current approval callback runs inside a SQLite write transaction. Bound approval
latency and test availability under contention before using a human approval workflow.
