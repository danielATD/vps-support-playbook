# Forgot the password or the account is locked

Macro id: `password-reset`

## Customer says

"I forgot my VPS password."

## Ask for

- Confirm identity through the client area, never by chat alone
- Which user (Administrator, root, another)

## Check

- Account owner matches the client area
- Lockout or too many failed attempts in the logs

## Tier 1 may fix

- Send the reset through the panel; never write a password in a ticket
- Unlock the account after too many attempts

## Escalate when

- The reset fails or the server does not boot after it

## Escalate to

Tier 2

## Reply (template)

> Hi {name}, for your security we never send passwords by chat or email. You can reset it from the client area under {server}, or I can start the reset for you once you confirm from the client area.
