# Domain does not open or points to the wrong place

Macro id: `domain-not-resolving`

## Customer says

"My website or my server name stopped working."

## Ask for

- The exact name
- Whether they changed DNS, nameservers or renewed the domain

## Check

- python -m vpscheck reach <name> --ports 80,443 --tls 443
- Compare with the server IP in the panel

## Tier 1 may fix

- Show the record that is wrong and the value it should have
- Explain propagation time if they just changed it

## Escalate when

- The DNS zone is hosted by us and the record looks right but does not answer

## Escalate to

Tier 2 or the DNS owner

## Reply (template)

> Hi {name}, I checked {server}: {finding}. {action}
