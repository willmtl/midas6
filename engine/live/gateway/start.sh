#!/bin/sh
# Writes IBC's settings from the environment (IB_USER, IB_PASSWORD, TRADING_MODE paper|live) and starts Gateway.
# --java-path: the installer's inst_jre.cfg points at its deleted temp dir. The API is on port 4002 in both modes, reachable only from this container's network (the wheel service shares it).
set -e
mkdir -p /root/ibc /root/jts-settings
printf '%s\n' "IbLoginId=$IB_USER" "IbPassword=$IB_PASSWORD" "TradingMode=${TRADING_MODE:-paper}" \
    AcceptIncomingConnectionAction=reject ReadOnlyApi=no OverrideTwsApiPort=4002 AcceptNonBrokerageAccountWarning=yes \
    ExistingSessionDetectedAction=primary "AutoRestartTime=11:45 PM" \
    ReloginAfterSecondFactorAuthenticationTimeout=yes > /root/ibc/config.ini
chmod 600 /root/ibc/config.ini
Xvfb :1 -screen 0 1024x768x16 & export DISPLAY=:1
exec /opt/ibc/scripts/ibcstart.sh 1053 --gateway --tws-path=/root/Jts --tws-settings-path=/root/jts-settings \
    --ibc-path=/opt/ibc --java-path=/root/Jts/ibgateway/1053/jre/bin --ibc-ini=/root/ibc/config.ini --mode="${TRADING_MODE:-paper}"
