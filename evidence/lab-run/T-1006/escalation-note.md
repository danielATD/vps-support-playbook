## Escalation T-1006

**Customer says:** My VPS is down, nothing connects.

**Suspected layer:** network. Nothing answers on 172.30.0.12: no ping replies and every port times out.

**Outside-in, from support (2026-12-03 20:03 UTC), target 172.30.0.12:**

- ping 0/5
- TCP 22 (SSH) timeout
- TCP 80 (HTTP) timeout

**Inside the server (vps-debian, Debian GNU/Linux 12 (bookworm)):**

- DNS resolver: CRIT, deb.debian.org does not resolve, nameserver 127.0.0.11 in /etc/resolv.conf

**Next step:** Check the power state and the console in the panel. If the VPS is running and its console works, escalate to the network team with this note.
