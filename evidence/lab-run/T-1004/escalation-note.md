## Escalation T-1004

**Customer says:** My programs crash and the log says no space left on device.

**Suspected layer:** system. Disk /data: 100.0% used, 0 MB free.

**Outside-in, from support (2026-12-03 20:02 UTC), target 172.30.0.12:**

- TCP 22 (SSH) open in 1.5 ms
- TCP 80 (HTTP) open in 0.0 ms

**Inside the server (vps-debian, Debian GNU/Linux 12 (bookworm)):**

- Disk /data: CRIT, 100.0% used, 0 MB free

**Next step:** du -xh /data --max-depth=2 | sort -h | tail; clear logs or old files with the customer
