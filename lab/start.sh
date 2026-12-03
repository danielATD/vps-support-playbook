#!/bin/sh
# Start the services a customer would use, then stay up. No systemd in a container, so vpscheck falls back to pgrep.
set -e
ssh-keygen -A >/dev/null
/usr/sbin/sshd
nginx
exec sleep infinity
