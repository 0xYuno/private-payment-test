# Who can read a payment? Canton vs permissioned Besu

Alice records one payment to Bob with the note `invoice 42 secret note`. Who can read it?
Tests run on 23 December 2026 on one local machine with throwaway parties and keys.

## Versions
Canton 3.4.11 (open source), Daml SDK 3.4.11, Postgres 16, Java 21. Besu 26.11.3, Java 25, 4 QBFT validators.

## Results

| Who | Canton | Besu |
|---|---|---|
| Sender and recipient | Can read | Can read |
| Unrelated member, own node | Sees nothing | Reads sender, recipient, value and note |
| Auditor, before access | Sees nothing | Reads everything (member node) |
| Auditor, after being added as observer | Reads the current contract; history does not include the original contract ID | No change needed |
| Coordinating node database | Note not found in sequencer or mediator dumps | Not applicable (validators hold the ledger) |

On Canton, the note was found in the database dumps of the Alice, Bob and Auditor participants, and not in the Outsider's. Whoever runs a participant that holds the data can read it.

## Steps to reproduce

Tested on Ubuntu 24.04 (x86_64), 1 CPU and 3 GB RAM. Run from the repository root.

**1. Install packages**

```bash
sudo apt update
sudo apt install -y openjdk-21-jre-headless openjdk-25-jre-headless postgresql curl python3-pip
pip install web3 --break-system-packages
```

**2. Download Canton, the Daml SDK and Besu**

```bash
mkdir -p ~/tools
D=https://github.com/digital-asset/daml/releases/download/v3.4.11
curl -L $D/canton-open-source-3.4.11.tar.gz | tar xz -C ~/tools
curl -L $D/daml-sdk-3.4.11-linux-x86_64.tar.gz | tar xz -C ~/tools
curl -L https://github.com/hyperledger/besu/releases/download/26.11.3/besu-26.11.3.tar.gz | tar xz -C ~/tools
```

**3. Prepare Postgres**

```bash
sudo service postgresql start
sudo -u postgres psql -c "create user canton password 'canton' superuser"
sudo -u postgres psql -c "alter system set max_connections = 400"
sudo service postgresql restart
```

**4. Run the Canton test**

```bash
JAVA_HOME=/usr/lib/jvm/java-21-openjdk-amd64 JAVA_OPTS=-Xmx2g \
PATH=/usr/lib/postgresql/16/bin:$PATH \
CANTON=$HOME/tools/canton-open-source-3.4.11/bin/canton \
DAMLC=$HOME/tools/sdk-3.4.11/damlc/damlc \
bash canton/run.sh
```

`run.sh` drops and recreates the databases `sequencer1`, `mediator1`, `alice`, `bob`, `outsider` and `auditor`. Use a test Postgres server.

**5. Run the Besu test**

```bash
JAVA_HOME=/usr/lib/jvm/java-25-openjdk-amd64 \
BESU=$HOME/tools/besu-26.11.3/bin/besu \
python3 besu/test.py | tee besu/results.txt
```

**6. Compare** the output with the Results table. Party IDs, keys and database sizes can differ between runs.

These steps were written from the commands used for the test; they have not been replayed on a second, clean machine.

## Limits
- "Note not found" is a plain byte search. It does **not** prove encryption; data could be compressed or encoded.
- The Canton ledger API ran without authentication. This tests which data a node holds, not user login.
- The Canton payment is a record contract, not a token transfer. The Besu payment is a native value transfer with the note in the input field.
- Besu was run without extra privacy layers or access controls.
- One machine, one operator, no performance measurements. Not production.

## Files
- `canton/`: contract, config and test
- `besu/`: test
- `results.txt` in each folder: raw outputq
