#!/bin/sh
# Starts CycloTron Coach as the unprivileged user "cyclotron" instead of root (v1 entrypoint.sh): the data folder
# is handed to the app user first, then root is dropped for good (setpriv is part of Debian's util-linux).
set -e
if [ "$(id -u)" = "0" ]; then
  chown -R cyclotron:cyclotron /data
  exec setpriv --reuid=cyclotron --regid=cyclotron --init-groups "$@"
fi
exec "$@"
