# Lab run

Each ticket: fault caused on a lab VPS, the verdict from outside (reach) and from inside, and the verdict after the fix.

Healthy baseline before any fault: vps-ubuntu client, vps-debian client

| Ticket | Host | Fault caused | Expected | Outside verdict | Inside verdict | After fix | Match |
|---|---|---|---|---|---|---|---|
| T-1001 | vps-ubuntu | sshd stopped | service, inside service | service | service | client | yes |
| T-1002 | vps-debian | iptables rule drops port 22 | firewall, inside firewall | firewall | firewall | client | yes |
| T-1003 | vps-ubuntu | resolver in /etc/resolv.conf points to an address that does not answer | client, inside system | client | system | client | yes |
| T-1004 | vps-debian | /data filled to 100% | client, inside system | client | system | client | yes |
| T-1005 | vps-ubuntu | 200 ms of delay added on the network interface with tc netem | network, inside none | network | none | client | yes |
| T-1006 | vps-debian | VPS cut off the network (docker network disconnect) | network | network | system | client | yes |
| T-1007 | none | none on the server: the name has no DNS record | dns | dns | not run | not run | yes |

7 of 7 tickets got the expected verdict.
