# Cannot connect with SSH (Linux VPS)

Macro id: `ssh-cannot-connect`

## Customer says

"SSH says connection refused, or it just hangs."

## Ask for

- IP and port
- The exact message (refused, timed out, permission denied)
- Whether they changed the SSH port, the firewall or fail2ban settings

## Check

- python -m vpscheck reach <ip> --ports 22,80
- From the console: python3 -m vpscheck inside --service ssh --port 22

## Tier 1 may fix

- Start sshd from the console
- Remove a firewall rule that blocks 22 after the customer confirms it was not intended
- Unban their IP from fail2ban

## Escalate when

- sshd will not start (config error you cannot read safely)
- Refused or timeout persists with the service running and no rule blocking it

## Escalate to

Tier 2 Linux

## Reply (template)

> Hi {name}, I tested {server}: {finding}. {action} I will confirm with you as soon as it is back.
