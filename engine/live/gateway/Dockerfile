# IB Gateway (IBKR "latest" channel: ib_async 3.1.0 needs 10.51+, stable is 10.50) run headless by IBC 3.24.2 under Xvfb.
# IBC is archived (2026-09-01); this zip was scanned 2026-12-13 (RESEARCH_LOG) and is pinned by its hash.
FROM debian:bookworm-slim
RUN apt-get update && apt-get install -y --no-install-recommends xvfb unzip curl ca-certificates procps \
        libgtk-3-0 libxtst6 libxrender1 libxi6 libasound2 fonts-dejavu-core && rm -rf /var/lib/apt/lists/*
RUN curl -fsSL -o /tmp/gw.sh https://download2.interactivebrokers.com/installers/ibgateway/latest-standalone/ibgateway-latest-standalone-linux-x64.sh \
    && sh /tmp/gw.sh -q -dir /root/Jts/ibgateway/1053 && rm /tmp/gw.sh
RUN curl -fsSL -o /tmp/ibc.zip https://github.com/IbcAlpha/IBC/releases/download/3.24.2/IBCLinux-3.24.2.zip \
    && echo "cc097ca1dfa75413a5fbe02e4743050af15f3308eb6a97c769b3cff9850c80c5  /tmp/ibc.zip" | sha256sum -c \
    && unzip -q /tmp/ibc.zip -d /opt/ibc && chmod +x /opt/ibc/*.sh /opt/ibc/scripts/*.sh && rm /tmp/ibc.zip
COPY start.sh /start.sh
CMD ["sh", "/start.sh"]
