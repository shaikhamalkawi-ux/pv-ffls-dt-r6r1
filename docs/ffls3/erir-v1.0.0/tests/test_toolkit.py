import unittest,random, json
from pathlib import Path
from fractions import Fraction as F
from erir_toolkit import *
from erir_toolkit.core import oracle
ROOT=Path(__file__).resolve().parents[1]
class ToolkitTests(unittest.TestCase):
 def test_fixtures(self):
    for p in json.loads((ROOT/'examples/presets.json').read_text()):
      d=ROOT/'examples'/p['id'];cal=read_csv(d/'calibration.csv');test=read_csv(d/'holdout.csv')
      for mode,j in [('guaranteed',1),('possible',0)]:
       for r in (0,1,2):
        z=audit(cal,test,r,mode);self.assertEqual((F(z['shift']),F(z['dilation'])),oracle([o.residual()[j] for o in cal],r))
        self.assertEqual(sum(z['counts']['holdout'].values()),5);self.assertGreaterEqual(z['retained'],6-r)
        # Changing holdout cannot alter fit.
        zz=audit(cal,[Observation('fresh',0,0,10000,10000)],r,mode)
        self.assertEqual((z['shift'],z['dilation'],z['retained']),(zz['shift'],zz['dilation'],zz['retained']))
        for row,o in zip(z['rows'],cal+test):
          l,u=map(F,(row['repaired_lower'],row['repaired_upper'])); y0,y1=o.measurement_lower,o.measurement_upper
          answer='guaranteed' if l<=y0 and y1<=u else 'impossible' if y1<l or u<y0 else 'ambiguous'
          self.assertEqual(row['status'],answer)
 def test_oracle_and_scaling(self):
    rng=random.Random(27122026);n=240
    for _ in range(n):
      k=rng.randint(2,8);r=rng.randrange(k);I=[(F(rng.randint(-20,20),10),F(rng.randint(-20,20),10)) for _ in range(k)]
      s,w,keep=solve(I,r);self.assertEqual((s,w),oracle(I,r))
      c=F(rng.randint(1,9),7);S,W,K=solve([(a*c,b*c) for a,b in I],r)
      self.assertEqual((S,W,K),(s*c,w*c,keep))
 def test_errors(self):
    a=Observation('cal',0,1,0,1);b=Observation('test',0,1,0,1)
    for r in (-1,1,True,0.5):
     with self.assertRaises(ValueError):audit([a],[b],r)
    for rows in (([a],[a]),([a,a],[b]),([], [b])):
     with self.assertRaises(ValueError):audit(*rows)
    for values in [('',0,1,0,1),('x',2,1,0,1),('x',0,1,2,1),('x','NaN',1,0,1),('x','1e1000',1,0,1)]:
     with self.assertRaises(ValueError):Observation(*values)
 def test_closed_endpoints(self):
    cal=[Observation('c',0,1,0,1)]
    test=[Observation('point',0,1,1,1),Observation('touch',0,1,1,2),Observation('disjoint',0,1,'1.00001',2)]
    z=audit(cal,test);self.assertEqual([r['status'] for r in z['rows'][1:]],['guaranteed','ambiguous','impossible'])
if __name__=='__main__':unittest.main()
