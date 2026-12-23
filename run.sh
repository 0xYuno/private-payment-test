#!/bin/bash
# Needs: Canton 3.4.11 open source, Daml SDK 3.4.11, Java 21, Postgres 16 running with user canton/canton (superuser).
set -e
cd "$(dirname "$0")"
CANTON=${CANTON:-canton}; DAMLC=${DAMLC:-damlc}
export PGPASSWORD=canton
for d in sequencer1 mediator1 alice bob outsider auditor; do
  dropdb -h 127.0.0.1 -U canton --if-exists $d; createdb -h 127.0.0.1 -U canton -E UTF8 -T template0 $d
done
$DAMLC build
rm -f parties.json
$CANTON daemon -c canton.conf --bootstrap bootstrap.canton > canton.out 2>&1 < /dev/null &
trap "kill $!" EXIT
for i in $(seq 1 240); do [ -f parties.json ] && break; sleep 1; done
python3 test.py | tee results.txt
