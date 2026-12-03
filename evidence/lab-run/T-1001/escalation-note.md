## Escalation T-1001

**Customer says:** SSH says connection refused since this morning.

**Suspected layer:** service. The server answers, but nothing is listening on port 22 (SSH).

**Outside-in, from support (2026-12-03 20:01 UTC), target 172.30.0.11:**

- TCP 22 (SSH) refused in 1.5 ms (a reset came back, so the host is up)

**Inside the server (vps-ubuntu, Ubuntu 24.04.5 LTS):**

- Service sshd: CRIT, pgrep -x sshd: no process
- Listening on 22: CRIT, nothing listens on port 22

**Next step:** Open the console and check the service (sshd, TermService) and the port it listens on. Start it and read its log.
