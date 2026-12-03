## Escalation T-1005

**Customer says:** Everything on the server feels slow from my office, every click takes a moment.

**Suspected layer:** network. The server answers, but slowly: 201.6 ms (limit 150 ms).

**Outside-in, from support (2026-12-03 20:03 UTC), target 172.30.0.11:**

- ping avg 200.087 ms, max 200.176 ms
- TCP 22 (SSH) connect 201.6 ms
- TCP 80 (HTTP) connect 200.1 ms

**Inside the server (vps-ubuntu, Ubuntu 24.04.5 LTS):**

- every check passed

**Next step:** Compare with the usual latency for that location, run the trace again and check for loss. If the path is slow, escalate to the network team with the trace.
