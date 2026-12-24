"""Offline regression evidence checker for a single synchronous operation."""
import argparse
import json
from pathlib import Path

VERSION = "0.1.0"
ROLES = ("before", "blocked", "rebuild", "contrast")


def example(mode="pass"):
    doc = {"schema": 1, "contract": {"operation": "sim.submit", "stage": "submit",
           "context": "common", "trigger": "error", "control": "ok",
           "allowed": {"error": ["rejected"], "ok": ["accepted"]}}}
    for i, role in enumerate(ROLES):
        reached = role != "blocked"
        control = role == "contrast"
        doc[role] = dict(run=str(i), request="r"+str(i), build="old" if not i else "new",
                         operation="sim.submit", stage="submit", context="common",
                         enabled=i >= 2, gate="allow" if reached else "deny",
                         reached=reached, complete=True, implementation="mapper",
                         origin="dependency" if reached else None,
                         fact=("ok" if control else "error") if reached else None,
                         reply="r"+str(i) if reached else None,
                         output=None if not reached else ("rejected" if i == 2 else "accepted"))
    if mode == "masked":
        doc["rebuild"]["output"] = "accepted"
    elif mode == "constant":
        doc["contrast"]["output"] = "rejected"
    elif mode == "drift":
        doc["rebuild"]["context"] = "alternate"
    elif mode == "gap":
        doc["blocked"]["complete"] = False
    return doc


def require(condition, message):
    if not condition:
        raise ValueError(message)


def label(x):
    return isinstance(x, str) and bool(x.strip())


def evaluate(doc):
    require(isinstance(doc, dict) and type(doc.get("schema")) is int and doc["schema"] == 1,
            "expected schema 1")
    c = doc["contract"]
    for key in ("operation", "stage", "context", "trigger", "control"):
        require(label(c[key]), "invalid contract." + key)
    require(c["trigger"] != c["control"], "identical input categories")
    allowed = c["allowed"]
    for name in (c["trigger"], c["control"]):
        a = allowed[name]
        require(isinstance(a, list) and a and all(map(label, a)), "invalid allowed set")
    old, block, rebuild, control = rows = [doc[k] for k in ROLES]
    for role, row in zip(ROLES, rows):
        require(isinstance(row, dict), role)
        for k in ("run", "request", "build", "operation", "stage", "implementation", "gate"):
            require(label(row[k]), role + "." + k)
        for k in ("enabled", "complete", "reached"):
            require(type(row[k]) is bool, role + "." + k)
        for k in ("context", "fact", "reply", "output", "origin"):
            require(row[k] is None or label(row[k]), role + "." + k)
        require(row["gate"] in ("allow", "deny"), "invalid gate")
    require(len({r["run"] for r in rows}) == 4, "duplicate run")
    result = dict(status="PENDING", upstream="UNKNOWN", downstream="UNKNOWN",
                  original_trigger="UNKNOWN", findings=[])
    notes = result["findings"]

    def pending(reason):
        notes.append(reason)
        return result

    if any(r[k] != c[k] for r in rows for k in ("operation", "stage")):
        return pending("OPERATION_OR_STAGE_MISMATCH")
    if old["build"] == block["build"] or len({r["build"] for r in rows[1:]}) != 1:
        return pending("BUILD_MISMATCH")
    if [r["enabled"] for r in rows] != [False, False, True, True]:
        return pending("CONFIGURATION_MISMATCH")
    if block["reached"] or block["gate"] == "allow":
        result.update(status="FAIL", upstream="FAIL")
        return pending("PROHIBITED_REQUEST_ADMITTED")
    if not block["complete"] or any(block[k] is not None for k in ("origin","fact","reply","output")):
        return pending("UNPROVEN_BLOCK")
    if not (old["complete"] and old["reached"] and old["gate"] == "allow"
            and old["origin"] == "dependency" and old["fact"] == c["trigger"]
            and old["reply"] == old["request"] and old["output"] is not None):
        return pending("BASELINE_UNPROVEN")
    if old["output"] in allowed[c["trigger"]]:
        return pending("BASELINE_NOT_FAILING")
    result["original_trigger"] = "LOST"
    if any(r["gate"] != "allow" or not r["reached"] for r in (rebuild,control)):
        return pending("LEGAL_PATH_UNPROVEN")
    result["upstream"] = "PASS"
    if len({r["implementation"] for r in rows[1:]}) != 1:
        return pending("TARGET_CHANGED")
    if any(r["context"] != c["context"] for r in (old,rebuild,control)):
        return pending("SEMANTIC_CONTEXT_UNPROVEN")
    overlap = set(allowed[c["trigger"]]) & set(allowed[c["control"]])
    if overlap:
        result["overlap"] = sorted(overlap)
        notes.append("NON_SEPARATING_PAIR")
    for role, row, key in (("rebuild", rebuild, "trigger"), ("contrast", control, "control")):
        if not row["complete"] or row["origin"] != "dependency" or row["fact"] != c[key]:
            notes.append(role + ":INPUT_UNPROVEN")
        elif row["output"] is None and row["reply"] is None:
            notes.append(role + ":MISSING_REQUIRED_REPLY")
            result.update(status="FAIL", downstream="FAIL")
        elif row["reply"] != row["request"] or row["output"] is None:
            notes.append(role + ":CORRELATION_UNPROVEN")
        elif row["output"] not in allowed[c[key]]:
            notes.append(role + ":WRONG_OUTPUT")
            result.update(status="FAIL", downstream="FAIL")
    if not notes:
        result.update(status="PASS", downstream="PASS")
    return result


def unique(pairs):
    d = {}
    for k, v in pairs:
        require(k not in d, "duplicate field " + k)
        d[k] = v
    return d


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version="TriggerProof " + VERSION)
    sub = parser.add_subparsers(dest="command", required=True)
    demo = sub.add_parser("example", help="print synthetic JSON")
    demo.add_argument("mode", choices=["pass","masked","constant","drift","gap"])
    sub.add_parser("check", help="check a UTF-8 JSON trace").add_argument("path", type=Path)
    args = parser.parse_args()
    if args.command == "example":
        print(json.dumps(example(args.mode), indent=2))
        return 0
    try:
        report = evaluate(json.loads(args.path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique))
    except (OSError, ValueError, KeyError, TypeError, RecursionError) as exc:
        print(json.dumps({"status":"INVALID","reason":str(exc)}))
        return 3
    print(json.dumps(report,sort_keys=True,indent=2))
    return {"PASS":0, "FAIL":1, "PENDING":2}[report["status"]]
