# vps-support-playbook

[![CI](https://github.com/danielATD/vps-support-playbook/actions/workflows/ci.yml/badge.svg)](https://github.com/danielATD/vps-support-playbook/actions/workflows/ci.yml)
[![VPS lab](https://github.com/danielATD/vps-support-playbook/actions/workflows/lab.yml/badge.svg)](https://github.com/danielATD/vps-support-playbook/actions/workflows/lab.yml)

How I would work VPS support tickets, from the first customer message to the note for Tier 2. A small Python
tool that checks a server from outside and from inside and names the layer that failed, a Remote Desktop check
for Windows Server in PowerShell, ten ticket macros, and a lab with two Linux VPS that I break on purpose, one
ticket at a time.

## The problem

A support technician gets "my VPS does not work" and has to find out fast where the problem is: the customer
side, the network, the firewall, a service on the server or the system itself. The answer decides what to tell
the customer and who gets the ticket next. This repository is how I would do that, tried on servers that really
break.

## What it does

**Outside-in check.** `python -m vpscheck reach <host> --ports 22,80,3389 --tls 443` resolves the name, pings,
tests each TCP port (open, refused or timeout, with the time), checks the TLS certificate and runs a traceroute.
It ends with a verdict (CLIENT, DNS, NETWORK, FIREWALL, SERVICE), the next step and a reply ready for the customer.

**Inside check.** `python -m vpscheck inside --service sshd --port 22 --path /data` runs on Ubuntu or Debian:
services, listening ports, iptables rules that drop a port, the DNS resolver, disk, memory and load. Same verdict
shape, with the command that fixes it.

**Escalation note.** `python -m vpscheck note` builds the note for Tier 2 from the saved JSON results: what the
customer says, the suspected layer, the evidence from outside and from inside, and the next step.

**Ticket macros.** [`macros/`](macros/) has ten pages generated from `vpscheck/macros.py`: Remote Desktop, SSH,
slow platform, latency to the broker, password reset, disk full, domain not resolving, server down, Windows
updates stuck and a port not reachable. Each one says what to ask for, what to check, what Tier 1 may fix, when to
escalate, to whom, and a reply template. CI checks that the pages match the catalog.

**Remote Desktop check.** `windows/Invoke-RdpCheck.ps1` (module `windows/VpsSupport.psm1`) is read only. It
reads the RDP setting, Network Level Authentication, the port, the TermService state, the Remote Desktop firewall
rules, whether the port listens, free disk and memory and a pending reboot, and gives the same kind of verdict.

## What happened in the lab run

The lab runs on a GitHub hosted Ubuntu runner (workflow `VPS lab`): two lab VPS with Docker Compose, Ubuntu 24.04
and Debian 12, on their own network. The runner plays the support technician. Files in
[`evidence/lab-run/`](evidence/lab-run/), summary in [`evidence/lab-run/summary.md`](evidence/lab-run/summary.md).

| Ticket | Fault caused | Outside verdict | Inside verdict | After fix |
|---|---|---|---|---|
| T-1001 | sshd stopped | service | service | client |
| T-1002 | iptables rule drops port 22 | firewall | firewall | client |
| T-1003 | resolver points to an address that does not answer | client | system | client |
| T-1004 | /data filled to 100% | client | system | client |
| T-1005 | 200 ms of delay with tc netem | network | none | client |
| T-1006 | VPS cut off the network | network | system | client |
| T-1007 | the name has no DNS record | dns | not run | not run |

7 of 7 tickets got the expected verdict, and every fixed server came back as CLIENT (all fine from our side).

- T-1003 and T-1004 look fine from outside. Only the inside check finds them, which is why the macros ask for both.
- In T-1005 the inside check sees nothing wrong, because the delay is on the path. That is the case to send to the
  network team with the trace.
- The healthy baseline also caught a self-signed certificate on port 443, so the TLS check works on a real case.

The Windows part ran on a GitHub hosted Windows Server 2025 runner (workflow `CI`, job `windows`). The script
`lab/windows-rdp-faults.ps1` breaks Remote Desktop three ways and checks after each break and each fix. Files in
[`evidence/windows-runner/`](evidence/windows-runner/).

| Step | Verdict |
|---|---|
| As the runner comes | CLIENT |
| Remote Desktop firewall rules turned off | FIREWALL (3 rules, all off) |
| Remote Desktop turned off (fDenyTSConnections = 1) | SYSTEM |
| TermService stopped | SERVICE (port 3389 times out) |
| After each fix | CLIENT |

## Tests

- 44 Python unit tests on Python 3.10 to 3.13, with ruff and shellcheck.
- 12 Pester 5 tests for the PowerShell module, with PSScriptAnalyzer.
- The outside-in and inside checks also run against the CI runners themselves on every push.

## Run it

```
python -m vpscheck reach example.com --ports 22,443 --tls 443
python -m vpscheck macro rdp-cannot-connect
docker compose -f lab/docker-compose.yml up -d --build && python lab/scenarios.py run/lab
```

No dependencies outside the Python standard library. The lab needs Docker.

## License

MIT
