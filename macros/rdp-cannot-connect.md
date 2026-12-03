# Cannot connect with Remote Desktop (Windows VPS)

Macro id: `rdp-cannot-connect`

## Customer says

"I can't log in to my VPS with Remote Desktop. It just says it can't connect."

## Ask for

- Server name or IP and the port they use
- Screenshot of the exact error
- When it last worked, and what changed since (updates, firewall, new software)
- Their own public IP, if the server has an allow list

## Check

- python -m vpscheck reach <ip> --ports 3389,80
- Power state and console in the panel
- On the server: windows/Invoke-RdpCheck.ps1 (service, RDP setting, firewall rule, port listening)

## Tier 1 may fix

- Start the Remote Desktop service (TermService) from the console
- Enable the Remote Desktop firewall rule if it was turned off
- Unlock the account or reset the password through the panel

## Escalate when

- The console shows a boot error or a blue screen
- Port 3389 times out from outside while the server firewall allows it
- The disk is full and Windows cannot finish logging in

## Escalate to

Tier 2 Windows, with the reach output and the RDP check

## Reply (template)

> Hi {name}, thanks for the details. I checked {server} from our side: {finding}. {action} I will update you within {minutes} minutes.
