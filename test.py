import json, subprocess, urllib.request, urllib.error
P = json.load(open("parties.json"))
PORT = {"alice": 5013, "bob": 5023, "outsider": 5033, "auditor": 5043}
NOTE = "invoice 42 secret note"

def call(node, path, body=None):
    req = urllib.request.Request(f"http://127.0.0.1:{PORT[node]}{path}",
        data=None if body is None else json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=60))
    except urllib.error.HTTPError as e:
        return {"HTTP": e.code, "error": e.read().decode()[:200]}

def submit(node, cid, command):
    r = call(node, "/v2/commands/submit-and-wait", {"commands": [command], "userId": "test",
             "commandId": cid, "actAs": [P["alice"]]})
    assert "HTTP" not in r, r

def flt(party):
    return {"filtersByParty": {P[party]: {}}}

def view(node, party):
    end = call(node, "/v2/state/ledger-end")["offset"]
    acs = call(node, "/v2/state/active-contracts", {"filter": flt(party), "verbose": True, "activeAtOffset": end})
    ups = call(node, "/v2/updates/flats", {"beginExclusive": 0, "endInclusive": end, "filter": flt(party), "verbose": True})
    dump = json.dumps([acs, ups])
    if '"HTTP"' in dump:
        return f"  {party} data asked from {node} node: {dump[:250]}"
    return (f"  {party} data asked from {node} node: active contracts={len(acs)}, "
            f"history entries={len(ups)}, note visible={NOTE in dump}, amount visible={'42.5' in dump}")

def show(title):
    print(f"\n== {title} ==")
    for n in PORT: print(view(n, n))

T = "#private-payment:Payment:Payment"
show("Before payment")
submit("alice", "create-1", {"CreateCommand": {"templateId": T, "createArguments": {
    "payer": P["alice"], "payee": P["bob"], "amount": "42.5", "note": NOTE, "auditors": []}}})
import time; time.sleep(5)
show("After Alice records a payment to Bob")
print("\n== Asking the outsider's node for Alice's data ==")
print(view("outsider", "alice"))

end = call("alice", "/v2/state/ledger-end")["offset"]
acs = call("alice", "/v2/state/active-contracts", {"filter": flt("alice"), "verbose": False, "activeAtOffset": end})
cid = acs[0]["contractEntry"]["JsActiveContract"]["createdEvent"]["contractId"]
submit("alice", "grant-1", {"ExerciseCommand": {"templateId": T, "contractId": cid,
       "choice": "GrantAudit", "choiceArgument": {"auditor": P["auditor"]}}})
time.sleep(5)
show("After Alice adds the auditor as observer")
a = json.dumps(call("auditor", "/v2/updates/flats", {"beginExclusive": 0,
    "endInclusive": call("auditor", "/v2/state/ledger-end")["offset"], "filter": flt("auditor"), "verbose": True}))
print("  auditor history includes the original contract ID:", cid in a)

print("\n== Database search for the note (dump of each node's Postgres database) ==")
for db in ["alice", "bob", "outsider", "auditor", "sequencer1", "mediator1"]:
    d = subprocess.run(["pg_dump", "-h", "127.0.0.1", "-U", "canton", db], capture_output=True,
                       env={"PGPASSWORD": "canton", "PATH": "/usr/lib/postgresql/16/bin:/usr/bin"}, check=True).stdout
    print(f"  {db:11} size={len(d):>9} bytes, note found={NOTE.encode() in d or NOTE.encode().hex().encode() in d}")
