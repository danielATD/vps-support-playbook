# Trading platform or server is slow

Macro id: `platform-slow`

## Customer says

"My terminal is very slow and orders take long."

## Ask for

- Since when, and is it all the time or at certain hours
- How many terminals or apps run on the VPS
- A screenshot of Task Manager or top

## Check

- Inside: CPU load, memory, disk (vpscheck inside or Invoke-RdpCheck.ps1)
- Outside: python -m vpscheck reach <ip> for latency and loss

## Tier 1 may fix

- Show the customer which process uses the CPU or memory
- Free disk space with the customer's OK
- Suggest a plan with more resources if the VPS is simply too small

## Escalate when

- CPU steal or slowness with low use inside the VPS (possible host problem)
- Latency or loss on the path

## Escalate to

Tier 2 with the host name, or the network team with the trace

## Reply (template)

> Hi {name}, I looked at {server}: {finding}. {action} I will check it again in {minutes} minutes and let you know.
