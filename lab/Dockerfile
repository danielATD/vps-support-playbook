# A small "VPS" for the lab: OpenSSH, nginx with a self-signed certificate, iptables and tc, and python3 to run vpscheck inside.
ARG BASE=ubuntu:24.04
FROM ${BASE}
RUN apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y --no-install-recommends \
      openssh-server nginx iptables iproute2 procps python3 openssl ca-certificates \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /run/sshd \
    && openssl req -x509 -nodes -newkey rsa:2048 -days 30 -subj "/CN=vps-lab" \
         -keyout /etc/ssl/private/lab.key -out /etc/ssl/certs/lab.crt 2>/dev/null
COPY nginx-site.conf /etc/nginx/sites-available/default
COPY start.sh /start.sh
RUN chmod +x /start.sh
CMD ["/start.sh"]
