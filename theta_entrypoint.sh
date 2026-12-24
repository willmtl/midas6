#!/bin/sh
# Launch the v3 Theta Terminal with the API key (it reads THETADATA_API_KEY from env; no password needed since
# terminal 20260615), then expose its REST API (127.0.0.1:25503) on 0.0.0.0:8080 for the backend container.
set -e
: "${THETADATA_API_KEY:?set THETADATA_API_KEY}"
socat TCP-LISTEN:8080,fork,reuseaddr TCP:127.0.0.1:25503 &  # forwards per connection, so it can start before the terminal
exec java -jar /opt/theta/ThetaTerminalv3.jar
