"""The ten most common VPS tickets: what to ask, what to check, what Tier 1 may fix, when to escalate, and the reply.

macros/*.md are generated from this file (python -m vpscheck macros --write macros), and CI checks they match.
Placeholders in replies: {name}, {server}, {ip}, {minutes}.
"""

MACROS = [
    dict(
        id="rdp-cannot-connect", title="Cannot connect with Remote Desktop (Windows VPS)",
        customer_says="I can't log in to my VPS with Remote Desktop. It just says it can't connect.",
        ask_for=["Server name or IP and the port they use", "Screenshot of the exact error", "When it last worked, and what changed since (updates, firewall, new software)", "Their own public IP, if the server has an allow list"],
        check=["python -m vpscheck reach <ip> --ports 3389,80", "Power state and console in the panel", "On the server: windows/Invoke-RdpCheck.ps1 (service, RDP setting, firewall rule, port listening)"],
        tier1=["Start the Remote Desktop service (TermService) from the console", "Enable the Remote Desktop firewall rule if it was turned off", "Unlock the account or reset the password through the panel"],
        escalate_when=["The console shows a boot error or a blue screen", "Port 3389 times out from outside while the server firewall allows it", "The disk is full and Windows cannot finish logging in"],
        escalate_to="Tier 2 Windows, with the reach output and the RDP check",
        reply="Hi {name}, thanks for the details. I checked {server} from our side: {finding}. {action} I will update you within {minutes} minutes.",
    ),
    dict(
        id="ssh-cannot-connect", title="Cannot connect with SSH (Linux VPS)",
        customer_says="SSH says connection refused, or it just hangs.",
        ask_for=["IP and port", "The exact message (refused, timed out, permission denied)", "Whether they changed the SSH port, the firewall or fail2ban settings"],
        check=["python -m vpscheck reach <ip> --ports 22,80", "From the console: python3 -m vpscheck inside --service ssh --port 22"],
        tier1=["Start sshd from the console", "Remove a firewall rule that blocks 22 after the customer confirms it was not intended", "Unban their IP from fail2ban"],
        escalate_when=["sshd will not start (config error you cannot read safely)", "Refused or timeout persists with the service running and no rule blocking it"],
        escalate_to="Tier 2 Linux",
        reply="Hi {name}, I tested {server}: {finding}. {action} I will confirm with you as soon as it is back.",
    ),
    dict(
        id="platform-slow", title="Trading platform or server is slow",
        customer_says="My terminal is very slow and orders take long.",
        ask_for=["Since when, and is it all the time or at certain hours", "How many terminals or apps run on the VPS", "A screenshot of Task Manager or top"],
        check=["Inside: CPU load, memory, disk (vpscheck inside or Invoke-RdpCheck.ps1)", "Outside: python -m vpscheck reach <ip> for latency and loss"],
        tier1=["Show the customer which process uses the CPU or memory", "Free disk space with the customer's OK", "Suggest a plan with more resources if the VPS is simply too small"],
        escalate_when=["CPU steal or slowness with low use inside the VPS (possible host problem)", "Latency or loss on the path"],
        escalate_to="Tier 2 with the host name, or the network team with the trace",
        reply="Hi {name}, I looked at {server}: {finding}. {action} I will check it again in {minutes} minutes and let you know.",
    ),
    dict(
        id="latency-to-broker", title="High latency to the broker's trading server",
        customer_says="My ping to the broker went up, my trades are executing late.",
        ask_for=["The broker server name or IP and port", "The latency they see and the latency they expect", "Times when it happens"],
        check=["From the VPS: python -m vpscheck reach <broker host> --ports <port> --count 20", "Compare with another VPS in the same location", "Trace from the VPS to the broker"],
        tier1=["Confirm it with numbers, not impressions", "Check the VPS is not overloaded (a busy CPU adds delay too)"],
        escalate_when=["Latency or loss is higher than usual for that location on the same path from another VPS"],
        escalate_to="Network team, with both traces and the times",
        reply="Hi {name}, I measured from {server} to your broker: {finding}. {action} I will keep you posted.",
    ),
    dict(
        id="password-reset", title="Forgot the password or the account is locked",
        customer_says="I forgot my VPS password.",
        ask_for=["Confirm identity through the client area, never by chat alone", "Which user (Administrator, root, another)"],
        check=["Account owner matches the client area", "Lockout or too many failed attempts in the logs"],
        tier1=["Send the reset through the panel; never write a password in a ticket", "Unlock the account after too many attempts"],
        escalate_when=["The reset fails or the server does not boot after it"],
        escalate_to="Tier 2",
        reply="Hi {name}, for your security we never send passwords by chat or email. You can reset it from the client area under {server}, or I can start the reset for you once you confirm from the client area.",
    ),
    dict(
        id="disk-full", title="Disk full",
        customer_says="It says the disk is full and programs crash.",
        ask_for=["Which drive", "Permission to look at which folders are biggest"],
        check=["Inside: vpscheck inside --path / (Linux) or the disk line of Invoke-RdpCheck.ps1 (Windows)", "Largest folders: du -xh / --max-depth=2 | sort -h | tail"],
        tier1=["Show the customer what fills the disk (logs, downloads, old installers)", "Clear temporary files with their OK", "Offer a bigger disk"],
        escalate_when=["The disk is full of system files or the server cannot boot"],
        escalate_to="Tier 2",
        reply="Hi {name}, the disk on {server} is {finding}. {action} Nothing was deleted without your OK.",
    ),
    dict(
        id="domain-not-resolving", title="Domain does not open or points to the wrong place",
        customer_says="My website or my server name stopped working.",
        ask_for=["The exact name", "Whether they changed DNS, nameservers or renewed the domain"],
        check=["python -m vpscheck reach <name> --ports 80,443 --tls 443", "Compare with the server IP in the panel"],
        tier1=["Show the record that is wrong and the value it should have", "Explain propagation time if they just changed it"],
        escalate_when=["The DNS zone is hosted by us and the record looks right but does not answer"],
        escalate_to="Tier 2 or the DNS owner",
        reply="Hi {name}, I checked {server}: {finding}. {action}",
    ),
    dict(
        id="server-down", title="Server not responding at all",
        customer_says="My VPS is down, nothing works.",
        ask_for=["Since when", "Anything done just before (updates, reboot, firewall)"],
        check=["python -m vpscheck reach <ip> --ports 22,3389,80", "Power state, console and the graphs in the panel"],
        tier1=["Start it if it is powered off", "Reboot from the panel with the customer's OK if the console is frozen"],
        escalate_when=["It is running and the console works but nothing answers from outside", "It does not boot", "More than one customer in the same location reports it (possible outage)"],
        escalate_to="Tier 2, or on-call for a possible outage",
        reply="Hi {name}, I see {server} is {finding}. {action} I will update you within {minutes} minutes even if there is no change.",
    ),
    dict(
        id="windows-updates-stuck", title="Windows updates stuck or a reboot is pending",
        customer_says="The VPS has been restarting for an hour, or it keeps asking to restart.",
        ask_for=["When the update started", "Whether trading terminals need to be stopped first"],
        check=["Console: is it on the 'Working on updates' screen and moving", "Invoke-RdpCheck.ps1: pending reboot and last boot time"],
        tier1=["Agree a time for the reboot outside market hours", "Wait for the update if the console shows progress"],
        escalate_when=["No progress after a long wait, or a boot loop"],
        escalate_to="Tier 2 Windows",
        reply="Hi {name}, {server} is {finding}. {action} We will not force a restart without telling you first.",
    ),
    dict(
        id="port-not-reachable", title="An application port does not answer from outside",
        customer_says="I opened a port for my app but nobody can connect.",
        ask_for=["Port and protocol", "What app listens on it", "Where they opened it (Windows Firewall, ufw, the app)"],
        check=["python -m vpscheck reach <ip> --ports <port>", "Inside: is the app listening on that port and on all interfaces, not only 127.0.0.1"],
        tier1=["Explain refused (nothing listens) against timeout (a firewall drops it)", "Add the firewall rule with the customer if it is missing"],
        escalate_when=["The app listens and the server firewall allows it, but outside still times out"],
        escalate_to="Tier 2 or the network team",
        reply="Hi {name}, I tested port {port} on {server}: {finding}. {action}",
    ),
]

FIELDS = [("Customer says", "customer_says"), ("Ask for", "ask_for"), ("Check", "check"), ("Tier 1 may fix", "tier1"),
          ("Escalate when", "escalate_when"), ("Escalate to", "escalate_to"), ("Reply (template)", "reply")]


def get(mid):
    for m in MACROS:
        if m["id"] == mid:
            return m
    raise KeyError(mid)


def markdown(m):
    out = [f"# {m['title']}", "", f"Macro id: `{m['id']}`", ""]
    for label, key in FIELDS:
        val = m[key]
        out.append(f"## {label}")
        out.append("")
        if isinstance(val, list):
            out += [f"- {x}" for x in val]
        elif key == "reply":
            out.append(f"> {val}")
        elif key == "customer_says":
            out.append(f"\"{val}\"")
        else:
            out.append(val)
        out.append("")
    return "\n".join(out)


def index_markdown():
    out = ["# Ticket macros", "", "Generated from `vpscheck/macros.py`. One page per common VPS ticket.", "",
           "| Macro | Customer says | Escalate to |", "|---|---|---|"]
    out += [f"| [{m['title']}]({m['id']}.md) | {m['customer_says']} | {m['escalate_to']} |" for m in MACROS]
    return "\n".join(out) + "\n"
