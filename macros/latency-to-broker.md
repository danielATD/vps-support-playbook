# High latency to the broker's trading server

Macro id: `latency-to-broker`

## Customer says

"My ping to the broker went up, my trades are executing late."

## Ask for

- The broker server name or IP and port
- The latency they see and the latency they expect
- Times when it happens

## Check

- From the VPS: python -m vpscheck reach <broker host> --ports <port> --count 20
- Compare with another VPS in the same location
- Trace from the VPS to the broker

## Tier 1 may fix

- Confirm it with numbers, not impressions
- Check the VPS is not overloaded (a busy CPU adds delay too)

## Escalate when

- Latency or loss is higher than usual for that location on the same path from another VPS

## Escalate to

Network team, with both traces and the times

## Reply (template)

> Hi {name}, I measured from {server} to your broker: {finding}. {action} I will keep you posted.
