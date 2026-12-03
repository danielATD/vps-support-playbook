## Escalation T-1003

**Customer says:** My server cannot download updates and my app says it cannot find the data feed by name. I can log in fine.

**Suspected layer:** system. DNS resolver: deb.debian.org does not resolve, nameserver 192.0.2.53 in /etc/resolv.conf.

**Outside-in, from support (2026-12-03 20:02 UTC), target 172.30.0.11:**

- TCP 22 (SSH) open in 1.5 ms
- TCP 80 (HTTP) open in 0.1 ms

**Inside the server (vps-ubuntu, Ubuntu 24.04.5 LTS):**

- DNS resolver: CRIT, deb.debian.org does not resolve, nameserver 192.0.2.53 in /etc/resolv.conf

**Next step:** point /etc/resolv.conf (or netplan, or systemd-resolved) to a working resolver
