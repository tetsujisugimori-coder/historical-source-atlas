"""Synthetic-only append-log demonstrator. No migration, production translation, or storage."""
import hashlib
import json
import re

ROOT = "0"*64
KINDS = {"transcription", "edited", "literal", "readable", "gloss", "variant", "unclear"}
LABEL = "ATLAS-AK-SYNTHETIC-1"

def strict(raw):
    def obj(pairs):
        result = {}
        for k, v in pairs:
            if k in result:
                raise ValueError("duplicate-key:" + k)
            result[k] = v
        return result
    def bad(_):
        raise ValueError("non-finite")
    return json.loads(raw, object_pairs_hook=obj, parse_constant=bad)

def equality_keys(x, keys):
    if type(x) is not dict or set(x) != set(keys.split()):
        raise ValueError("schema")

def canonical(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()

def digest(x):
    return hashlib.sha256(canonical(x)).hexdigest()

def record(n, prev, actor, op, payload):
    content = {"n":n, "previous":prev, "actor":actor, "op":op, "payload":payload}
    return {**content, "digest":digest(content)}

class Ledger:
    def __init__(self):
        self.log = []
        self.head = ROOT
        self.layers = {}
        self.branches = {}
        self.approvals = {}

    def push(self, *, expected, actor, op, **p):
        if self.head != expected:
            raise ValueError("stale-log-checkpoint")
        event = record(len(self.log)+1, self.head, actor, op, p)
        self.accept(event)
        return event

    def accept(self, event):
        equality_keys(event,"n previous actor op payload digest")
        if type(event["n"]) is not int or event["n"] != len(self.log)+1 or event["previous"] != self.head:
            raise ValueError("chain-position")
        if event != record(event["n"], event["previous"], event["actor"], event["op"], event["payload"]):
            raise ValueError("event-digest")
        p, op, actor = (event[k] for k in ["payload","op","actor"])
        if not isinstance(actor,str) or not re.fullmatch(r"(editor|reviewer)-[a-z]+", actor):
            raise ValueError("actor")
        if op == "revise":
            equality_keys(p, "branch expected_tip parent kind locator source alignment note")
            for k in ("branch","kind","locator","source","alignment","note"):
                if not isinstance(p[k],str) or not p[k]:
                    raise ValueError("schema")
            if p["kind"] not in KINDS or not p["locator"].startswith("synthetic:"):
                raise ValueError("non-synthetic-or-unknown-layer")
            if not actor.startswith("editor-"):
                raise ValueError("editor-role")
            parent=p["parent"]
            if parent is not None and parent not in self.layers:
                raise ValueError("missing-parent")
            if self.branches.get(p["branch"]) != p["expected_tip"]:
                raise ValueError("stale-branch-tip")
            if p["expected_tip"] is not None and parent != p["expected_tip"]:
                raise ValueError("non-fast-forward-use-new-branch")
            self.layers[event["digest"]] = {**p, "editor":actor}
            self.branches[p["branch"]] = event["digest"]
        elif op == "approve":
            equality_keys(p, "revision source_hash reason")
            row=self.layers.get(p["revision"])
            if not actor.startswith("reviewer-") or not row or actor == row["editor"]:
                raise ValueError("independent-review-role")
            if p["source_hash"] != digest([row["locator"],row["source"]]):
                raise ValueError("source-anchor")
            if not isinstance(p["reason"],str) or not p["reason"].strip():
                raise ValueError("reason-required")
            self.approvals[event["digest"]] = {"revision":p["revision"],"by":actor,"revoked":False}
        elif op == "revoke":
            equality_keys(p, "approval reason")
            a=self.approvals.get(p["approval"])
            if not a or a["by"] != actor or a["revoked"]:
                raise ValueError("revoke-target-or-actor")
            if not isinstance(p["reason"],str) or not p["reason"].strip():
                raise ValueError("reason-required")
            a["revoked"]=True
        else:
            raise ValueError("operation")
        self.log.append(event)
        self.head=event["digest"]

    def reference(self, approval, trusted_head):
        if trusted_head != self.head:
            raise ValueError("stale-external-trust")
        item=self.approvals.get(approval)
        if not item or item["revoked"]:
            raise ValueError("not-currently-approved")
        return self.layers[item["revision"]].copy()

    def backup_bytes(self):
        return canonical({"format":LABEL, "records":self.log})

def restore(raw, trusted):
    if not isinstance(trusted,str) or not re.fullmatch(r"[0-9a-f]{64}", trusted):
        raise ValueError("external-checkpoint-required")
    backup=strict(raw)
    equality_keys(backup,"format records")
    if backup["format"] != LABEL or type(backup["records"]) is not list:
        raise ValueError("backup-format")
    l=Ledger()
    for e in backup["records"]:
        l.accept(e)
    if l.head != trusted:
        raise ValueError("external-checkpoint-mismatch")
    return l
