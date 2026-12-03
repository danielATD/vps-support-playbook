## Escalation T-1002

**Customer says:** My SSH client just hangs and then times out. The website still works.

**Suspected layer:** firewall. The server is up (port 80 (HTTP) open) but port 22 (SSH) gets no answer at all: something drops it.

**Outside-in, from support (2026-12-03 20:02 UTC), target 172.30.0.12:**

- TCP 22 (SSH) timeout after 3004.6 ms
- reachable: port 80 (HTTP) open

**Inside the server (vps-debian, Debian GNU/Linux 12 (bookworm)):**

- Firewall: CRIT, INPUT policy ACCEPT, dropped ports [22]. Blocks 22: -A INPUT -p tcp -m tcp --dport 22 -j DROP

**Next step:** Check the server firewall (iptables, ufw, Windows Firewall) and any rule in the panel. Ask the customer if they changed firewall settings or installed security software.
