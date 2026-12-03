# An application port does not answer from outside

Macro id: `port-not-reachable`

## Customer says

"I opened a port for my app but nobody can connect."

## Ask for

- Port and protocol
- What app listens on it
- Where they opened it (Windows Firewall, ufw, the app)

## Check

- python -m vpscheck reach <ip> --ports <port>
- Inside: is the app listening on that port and on all interfaces, not only 127.0.0.1

## Tier 1 may fix

- Explain refused (nothing listens) against timeout (a firewall drops it)
- Add the firewall rule with the customer if it is missing

## Escalate when

- The app listens and the server firewall allows it, but outside still times out

## Escalate to

Tier 2 or the network team

## Reply (template)

> Hi {name}, I tested port {port} on {server}: {finding}. {action}
