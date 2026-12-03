# Server not responding at all

Macro id: `server-down`

## Customer says

"My VPS is down, nothing works."

## Ask for

- Since when
- Anything done just before (updates, reboot, firewall)

## Check

- python -m vpscheck reach <ip> --ports 22,3389,80
- Power state, console and the graphs in the panel

## Tier 1 may fix

- Start it if it is powered off
- Reboot from the panel with the customer's OK if the console is frozen

## Escalate when

- It is running and the console works but nothing answers from outside
- It does not boot
- More than one customer in the same location reports it (possible outage)

## Escalate to

Tier 2, or on-call for a possible outage

## Reply (template)

> Hi {name}, I see {server} is {finding}. {action} I will update you within {minutes} minutes even if there is no change.
