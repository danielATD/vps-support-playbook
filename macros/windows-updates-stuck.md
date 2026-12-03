# Windows updates stuck or a reboot is pending

Macro id: `windows-updates-stuck`

## Customer says

"The VPS has been restarting for an hour, or it keeps asking to restart."

## Ask for

- When the update started
- Whether trading terminals need to be stopped first

## Check

- Console: is it on the 'Working on updates' screen and moving
- Invoke-RdpCheck.ps1: pending reboot and last boot time

## Tier 1 may fix

- Agree a time for the reboot outside market hours
- Wait for the update if the console shows progress

## Escalate when

- No progress after a long wait, or a boot loop

## Escalate to

Tier 2 Windows

## Reply (template)

> Hi {name}, {server} is {finding}. {action} We will not force a restart without telling you first.
