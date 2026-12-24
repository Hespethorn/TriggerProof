import unittest
from triggerproof.core import example, evaluate

class TraceTests(unittest.TestCase):
    def test_examples(self):
        for mode,status in zip(["pass","constant","masked","drift","gap"],["PASS","FAIL","FAIL","PENDING","PENDING"]):
            with self.subTest(mode=mode):
                self.assertEqual(evaluate(example(mode))["status"],status)

    def test_changes(self):
        for role,fields,status in [
            ("before",dict(output="rejected"),"PENDING"),
            ("before",dict(complete=False),"PENDING"),
            ("blocked",dict(reached=True),"FAIL"),
            ("blocked",dict(gate="allow"),"FAIL"),
            ("blocked",dict(fact="error"),"PENDING"),
            ("contrast",dict(build="other"),"PENDING"),
            ("contrast",dict(implementation="stub"),"PENDING"),
            ("contrast",dict(origin="stub-output"),"PENDING"),
            ("contrast",dict(reply="old"),"PENDING"),
            ("contrast",dict(fact="error"),"PENDING"),
            ("contrast",dict(context=None),"PENDING"),
            ("contrast",dict(reply=None,output=None),"FAIL"),
            ("contrast",dict(complete=False,reply=None,output=None),"PENDING")]:
            with self.subTest(role=role,fields=fields):
                d=example()
                d[role].update(fields)
                self.assertEqual(evaluate(d)["status"],status)

    def test_overlap(self):
        d=example("constant")
        d["contract"]["allowed"]["ok"].append("rejected")
        self.assertEqual(evaluate(d)["status"],"PENDING")

    def test_retain_failure(self):
        d=example("masked")
        d["contrast"]["complete"]=False
        self.assertEqual(evaluate(d)["status"],"FAIL")

    def test_bad_input(self):
        for k,v in (("run","0"),("complete","false"),("gate","?")):
            d=example()
            d["rebuild"][k]=v
            with self.assertRaises(ValueError):evaluate(d)
