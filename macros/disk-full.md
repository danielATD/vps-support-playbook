# Disk full

Macro id: `disk-full`

## Customer says

"It says the disk is full and programs crash."

## Ask for

- Which drive
- Permission to look at which folders are biggest

## Check

- Inside: vpscheck inside --path / (Linux) or the disk line of Invoke-RdpCheck.ps1 (Windows)
- Largest folders: du -xh / --max-depth=2 | sort -h | tail

## Tier 1 may fix

- Show the customer what fills the disk (logs, downloads, old installers)
- Clear temporary files with their OK
- Offer a bigger disk

## Escalate when

- The disk is full of system files or the server cannot boot

## Escalate to

Tier 2

## Reply (template)

> Hi {name}, the disk on {server} is {finding}. {action} Nothing was deleted without your OK.
