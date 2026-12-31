# Paper integration lab

Ran 14 HTTPS requests through ephemeral nginx 1.26.3, connector 1.0.3, ModSecurity 3.0.14,
OWASP CRS 3.3.7 and local rules (920 total loaded), plus the Python adapter and SQLite.
No persistent daemon. TLS client and server identities are temporary self-signed lab fixtures.

| Test | HTTP | Observation |
|---|---|---|
| Missing or untrusted certificate | 400 each | No adapter call |
| Missing signature or malformed JSON | 403 each | No adapter call |
| Restricted header | 403 | CRS 920450 confirmed in error log |
| Oversize | 413 | Rejected at edge |
| Approval refused, halt, incorrect MAC | 403 each | No commit |
| RA or ?? history plus sensitive operation | 403 each | BLOCK and HOLD |
| N history plus sensitive operation | 201 | One paper proposal |
| Repeat ID | 409 | No second row |
| Excess request | 503 | No adapter call |

Seven requests reached the adapter. Exactly one row survived. The adapter uses the
[swk99/vgate policy](https://github.com/swk99/vgate/blob/6d79419dc645e15e210d3a0d032ec0ccd1c370a1/gate.py)
with git blob f570e00d87351419458262309cca2033f8f3254a.
History and approval are server-side fixtures. No real identity event stream or human UI.
This does not demonstrate attack detection accuracy.

## Reproduction

On an isolated Debian 13 runner with Python 3.12, OpenSSL, nginx, libnginx-mod-http-ndk,
libnginx-mod-http-modsecurity and modsecurity-crs installed, run from top50

    python -m unittest
    python run_lab.py

Run python -m unittest separately from the repository root (12 root plus 18 top50).
For packages extracted to a private directory, set LAB_ROOT to that directory and
LD_LIBRARY_PATH to its usr/lib/x86_64-linux-gnu folder on amd64.
The harness uses 127.0.0.1 port 8443 and tries a Unix socket upstream.
This runner denied Unix socket creation, so we explicitly set LAB_TCP=1 for an
ephemeral loopback upstream in isolation. Never use that fallback on a shared host.
The Unix transport remains untested. Only the test harness injects paths and fixtures.
Logs and keys are deleted at teardown. Keep public access disabled.

## Broker check

The separate demo.py process reads T212_DEMO_KEY and T212_DEMO_SECRET from a secret
manager via environment variables. Use only a practice key with read-only account access.
Run python demo.py to verify a single GET to the Trading 212 practice account summary.
No redirects, retries, balance output or order endpoint. Mock responses covered success,
redirect, unauthorized, throttling and service failure. No credentials were present
for a remote check. No broker orders were transmitted.
