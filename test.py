"""Same payment on a 4-validator Besu QBFT network (Besu 26.11.3, Java 25, pip install web3)."""
import json, os, re, shutil, subprocess, time
from pathlib import Path
from eth_account import Account
from web3 import Web3
from web3.middleware import ExtraDataToPOAMiddleware

BESU = os.environ.get("BESU", "besu"); R = Path(__file__).resolve().parent / "sandbox"
ENV = {**os.environ, "JAVA_OPTS": "-Xmx400m"}
NAMES = ["alice", "bob", "outsider", "auditor"]; NOTE = b"invoice 42 secret note"
alice, bob = Account.create(), Account.create()

def besu(*a): return subprocess.run([BESU, *a], env=ENV, capture_output=True, text=True, check=True).stdout

shutil.rmtree(R, ignore_errors=True); R.mkdir()
(R/"qbft.json").write_text(json.dumps({"genesis": {"config": {"chainId": 1337, "berlinBlock": 0,
  "qbft": {"blockperiodseconds": 2, "epochlength": 30000, "requesttimeoutseconds": 4}},
  "gasLimit": "0x1fffffffffffff", "difficulty": "0x1",
  "mixHash": "0x63746963616c2062797a616e74696e65206661756c7420746f6c6572616e6365",
  "alloc": {alice.address[2:]: {"balance": "0xde0b6b3a7640000"}}},
  "blockchain": {"nodes": {"generate": True, "count": 4}}}))
besu("operator", "generate-blockchain-config", f"--config-file={R/'qbft.json'}", f"--to={R/'gen'}", "--private-key-file-name=key")
keys = sorted((R/"gen/keys").iterdir())
enodes = []
for i, k in enumerate(keys):
    out = besu("public-key", "export", f"--node-private-key-file={k/'key'}")
    enodes.append(f"enode://{re.findall(r'0x([0-9a-f]{128})', out)[-1]}@127.0.0.1:{30303+i}")
(R/"static.json").write_text(json.dumps(enodes))
procs, w3 = [], []
try:
    for i, k in enumerate(keys):
        procs.append(subprocess.Popen([BESU, f"--data-path={R/NAMES[i]}", f"--genesis-file={R/'gen/genesis.json'}",
            f"--node-private-key-file={k/'key'}", f"--p2p-port={30303+i}", "--p2p-host=127.0.0.1",
            "--discovery-enabled=false", f"--static-nodes-file={R/'static.json'}", "--sync-mode=FULL",
            "--sync-min-peers=1", "--min-gas-price=0", "--rpc-http-enabled", f"--rpc-http-port={8545+i}",
            "--rpc-http-api=ETH,NET,WEB3"], env=ENV, stdout=open(R/f"{NAMES[i]}.log", "w"), stderr=subprocess.STDOUT))
        w = Web3(Web3.HTTPProvider(f"http://127.0.0.1:{8545+i}"))
        w.middleware_onion.inject(ExtraDataToPOAMiddleware, layer=0); w3.append(w)
    for _ in range(180):
        try:
            if all(w.eth.block_number >= 2 for w in w3): break
        except Exception: pass
        time.sleep(1)
    tx = alice.sign_transaction({"chainId": 1337, "nonce": 0, "to": bob.address, "value": 425,
                                 "gas": 100000, "gasPrice": 0, "data": NOTE})
    h = w3[0].eth.send_raw_transaction(tx.raw_transaction)
    w3[0].eth.wait_for_transaction_receipt(h, timeout=60); time.sleep(5)
    print("== Besu QBFT: Alice pays Bob, read from each node ==")
    for n, w in zip(NAMES, w3):
        t = w.eth.get_transaction(h)
        print(f"  {n:8} node: sender ok={t['from']==alice.address}, recipient ok={t.to==bob.address}, "
              f"value={t.value}, note visible={bytes(t.input)==NOTE}")
finally:
    for p in procs: p.terminate()
