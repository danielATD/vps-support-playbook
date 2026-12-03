# Ticket macros

Generated from `vpscheck/macros.py`. One page per common VPS ticket.

| Macro | Customer says | Escalate to |
|---|---|---|
| [Cannot connect with Remote Desktop (Windows VPS)](rdp-cannot-connect.md) | I can't log in to my VPS with Remote Desktop. It just says it can't connect. | Tier 2 Windows, with the reach output and the RDP check |
| [Cannot connect with SSH (Linux VPS)](ssh-cannot-connect.md) | SSH says connection refused, or it just hangs. | Tier 2 Linux |
| [Trading platform or server is slow](platform-slow.md) | My terminal is very slow and orders take long. | Tier 2 with the host name, or the network team with the trace |
| [High latency to the broker's trading server](latency-to-broker.md) | My ping to the broker went up, my trades are executing late. | Network team, with both traces and the times |
| [Forgot the password or the account is locked](password-reset.md) | I forgot my VPS password. | Tier 2 |
| [Disk full](disk-full.md) | It says the disk is full and programs crash. | Tier 2 |
| [Domain does not open or points to the wrong place](domain-not-resolving.md) | My website or my server name stopped working. | Tier 2 or the DNS owner |
| [Server not responding at all](server-down.md) | My VPS is down, nothing works. | Tier 2, or on-call for a possible outage |
| [Windows updates stuck or a reboot is pending](windows-updates-stuck.md) | The VPS has been restarting for an hour, or it keeps asking to restart. | Tier 2 Windows |
| [An application port does not answer from outside](port-not-reachable.md) | I opened a port for my app but nobody can connect. | Tier 2 or the network team |
