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

## Limits
- "Note not found" is a plain byte search. It does **not** prove encryption; data could be compressed or encoded.
- The Canton ledger API ran without authentication. This tests which data a node holds, not user login.
- The Canton payment is a record contract, not a token transfer. The Besu payment is a native value transfer with the note in the input field.
- Besu was run without extra privacy layers or access controls.
- One machine, one operator, no performance measurements. Not production.

## Files
- `canton/`: contract, config, test (`run.sh`, needs Postgres on port 5432 with superuser `canton`/`canton`, plus `CANTON` and `DAMLC` paths)
- `besu/`: `test.py` (`BESU=/path/to/besu python3 test.py`)
- `results.txt` in each folder: raw output
