import json
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from time_aware_demand import generate,allocate
from nchu_demand import load_counts
from time_aware_env import composite
class TestStudy(unittest.TestCase):
    def test_allocation(self):
        self.assertEqual(sum(allocate(240,[1,2,3])),240)
    def test_demand(self):
        cfg=json.loads((Path(__file__).resolve().parents[1]/"configs/time_aware_v1.json").read_text())
        with tempfile.TemporaryDirectory() as d:
            for n,s in cfg["scenarios"].items():
                p,_=generate(Path(d)/n,n,s)
                totals=Counter()
                for b in load_counts(p).values():
                    for (_,_,m),v in b.items():totals[m]+=v
                self.assertEqual(dict(totals),s["demand"])
    def test_priority(self):
        w=dict(waiting=.4,delay=.3,queue=.2,throughput=.1,overall=.5,priority=.5,switching=.05)
        c=Counter({("motorcycle","waiting"):500})
        self.assertAlmostEqual(composite(c,"motorcycle",w),.4)
        self.assertAlmostEqual(composite(c,"pedestrian",w),.2)
        self.assertLess(composite(Counter({("car","throughput"):10}),"motorcycle",w),0)
if __name__=="__main__":unittest.main()
