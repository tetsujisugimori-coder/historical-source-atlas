import copy
import json
import unittest
from ledger import Ledger, canonical, digest, record, restore, strict

def add(l, branch="base", kind="transcription", parent=None, tip=None, **more):
    p=dict(branch=branch,kind=kind,locator="synthetic:witness-1:page-01:lines-02-03",
           expected_tip=tip,parent=parent,source="[SYN-SOURCE-A]",alignment="[SYN-ALIGN-A]",note="dummy, no actual translation")
    p.update(more)
    return l.push(expected=l.head,actor="editor-a",op="revise",**p)["digest"]

def approve(l, revision):
    row=l.layers[revision]
    return l.push(expected=l.head,actor="reviewer-b",op="approve",revision=revision,
                  source_hash=digest([row["locator"],row["source"]]),reason="synthetic fixture")["digest"]

def replay_with_rehash(records):
    new=[]
    from ledger import ROOT
    for e in records:
        new.append(record(len(new)+1,new[-1]["digest"] if new else ROOT,e["actor"],e["op"],e["payload"]))
    return new

class SyntheticContract(unittest.TestCase):
    def setUp(self):
        self.l=Ledger()
        self.a=add(self.l)
        self.b=approve(self.l,self.a)
        self.trusted=self.l.head
    def test_roundtrip(self):
        r=restore(self.l.backup_bytes(),self.trusted)
        self.assertEqual(r.backup_bytes(),self.l.backup_bytes())
        self.assertEqual(r.reference(self.b,r.head)["kind"],"transcription")
    def test_edit_fork(self):
        b=add(self.l,branch="edited-copy",kind="edited",parent=self.a)
        self.assertEqual(self.l.branches["base"],self.a)
        self.assertEqual(self.l.layers[b]["parent"],self.a)
    def test_separate_layers(self):
        b=self.a
        for k in ["edited","literal","readable","gloss","variant","unclear"]:
            b=add(self.l,branch=k,kind=k,parent=b)
            self.assertEqual(self.l.layers[b]["kind"],k)
        self.assertEqual(len(self.l.layers),7)
    def test_leaf_mutation(self):
        x=strict(self.l.backup_bytes())
        x["records"][0]["payload"]["source"]="MUTATED"
        with self.assertRaisesRegex(ValueError,"event-digest"):restore(canonical(x),self.trusted)
    def test_paired_forgery_full_rechain(self):
        x=strict(self.l.backup_bytes()); p=x["records"][0]["payload"]
        p["source"],p["alignment"]="FORGED-SOURCE","FORGED-ALIGNMENT"
        first=replay_with_rehash(x["records"])[0]["digest"]
        x["records"][1]["payload"].update(revision=first,source_hash=digest([p["locator"],p["source"]]))
        x["records"]=replay_with_rehash(x["records"])
        self.assertEqual(restore(canonical(x),x["records"][-1]["digest"]).head,x["records"][-1]["digest"])
        with self.assertRaisesRegex(ValueError,"external-checkpoint-mismatch"):restore(canonical(x),self.trusted)
    def test_wrong_order(self):
        x=strict(self.l.backup_bytes());x["records"].reverse()
        with self.assertRaisesRegex(ValueError,"chain-position"):restore(canonical(x),self.trusted)
    def test_deleted_review(self):
        x=strict(self.l.backup_bytes());x["records"].pop()
        with self.assertRaisesRegex(ValueError,"external-checkpoint-mismatch"):restore(canonical(x),self.trusted)
    def test_revoke_does_not_delete(self):
        self.l.push(expected=self.l.head,actor="reviewer-b",op="revoke",approval=self.b,reason="synthetic correction")
        r=restore(self.l.backup_bytes(),self.l.head)
        self.assertIn(self.b,r.approvals);self.assertEqual(len(r.log),3)
        with self.assertRaisesRegex(ValueError,"not-currently-approved"):r.reference(self.b,r.head)
        with self.assertRaisesRegex(ValueError,"stale-external-trust"):r.reference(self.b,self.trusted)
    def test_revoke_other_actor(self):
        with self.assertRaisesRegex(ValueError,"revoke-target-or-actor"):
            self.l.push(expected=self.l.head,actor="reviewer-c",op="revoke",approval=self.b,reason="other")
        self.assertEqual(self.l.head,self.trusted)
    def test_correction_needs_separate_approval(self):
        rev=add(self.l,tip=self.a,parent=self.a,source="[SYN-CORRECTION]")
        self.assertNotEqual(rev,self.l.approvals[self.b]["revision"])
        latest=approve(self.l,rev)
        self.assertEqual(self.l.reference(latest,self.l.head)["source"],"[SYN-CORRECTION]")
    def test_two_asynchronous_writers(self):
        h=self.l.head
        rev=add(self.l,tip=self.a,parent=self.a)
        p=copy.deepcopy(self.l.log[-1]["payload"])
        with self.assertRaisesRegex(ValueError,"stale-log-checkpoint"):
            self.l.push(expected=h,actor="editor-b",op="revise",**p)
        with self.assertRaisesRegex(ValueError,"stale-branch-tip"):
            self.l.push(expected=self.l.head,actor="editor-b",op="revise",**p)
        self.assertEqual(self.l.branches["base"],rev)
        self.assertNotEqual(add(self.l,branch="merge-later",parent=self.a),rev)
    def test_top_duplicate_key(self):
        with self.assertRaisesRegex(ValueError,"duplicate-key:format"):
            strict('{"format":"x","format":"y","records":[]}')
    def test_nested_escape_duplicate(self):
        with self.assertRaisesRegex(ValueError,"duplicate-key:kind"):
            strict(r'{"x":[{"kind":"A","kin\u0064":"B"}]}')
    def test_invalid_numeric(self):
        with self.assertRaisesRegex(ValueError,"non-finite"):strict('{"x":NaN}')
    def test_wrong_source_anchor(self):
        with self.assertRaisesRegex(ValueError,"source-anchor"):
            self.l.push(expected=self.l.head,actor="reviewer-b",op="approve",revision=self.a,source_hash="0"*64,reason="mutated")
    def test_editor_cannot_approve(self):
        row=self.l.layers[self.a]
        with self.assertRaisesRegex(ValueError,"independent-review-role"):
            self.l.push(expected=self.l.head,actor="editor-a",op="approve",revision=self.a,source_hash=digest([row["locator"],row["source"]]),reason="self")
    def test_external_checkpoint_required(self):
        with self.assertRaisesRegex(ValueError,"external-checkpoint-required"):
            restore(self.l.backup_bytes(),None)

if __name__=="__main__":
    unittest.main(verbosity=2)
