import unittest
from planner import HERE, GAP, START, END, solve, sigma
import pandas as pd
import numpy as np
from itertools import product

class ScheduleTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w=pd.read_csv(HERE/'opportunities.csv',dtype={'toi':str})
    def test_timing(self):
        self.assertAlmostEqual(sigma(3/1440,1/1440,4),5)
        w=self.w
        expected=w.sigma_min*2+20
        d=pd.read_csv(HERE/'tess.csv',dtype={'toi':str}).set_index('toi')
        np.testing.assert_allclose((w.end-w.start)*720,expected+d.loc[w.toi,'pl_trandurh'].values*30,atol=.00001)
    def test_visibility(self):
        w=self.w
        self.assertTrue(((w.min_alt>=30)&(w.max_sun<=-18)&(w.start>=START)&(w.end<=END)).all())
    def test_conflicts(self):
        for k in ['earliest','priority_earliest','risk_first','optimized']:
            a=self.w[self.w[k]].sort_values('start')
            self.assertTrue(a.toi.is_unique)
            self.assertTrue((a.start.values[1:]-a.end.values[:-1]>=GAP-1e-8).all())
    def test_benchmark(self):
        def objective(a):
            return (int(a.urgent.sum()),len(a))
        for k in ['earliest','priority_earliest','risk_first']:
            self.assertGreaterEqual(objective(self.w[self.w.optimized]),objective(self.w[self.w[k]]))
    def test_exhaustive(self):
        w=pd.DataFrame(dict(toi=list('abacde'),start=[0,.03,.1,.2,.3,.4],end=[.08,.09,.19,.29,.45,.5],urgent=[1,1,1,0,0,1]))
        def value(a):
            return (a.urgent.sum(),len(a),-round((a.end-a.start).sum(),6))
        possible=[]
        for mask in product([True,False],repeat=len(w)):
            a=w[list(mask)]
            if a.toi.is_unique and (a.start.values[1:]-a.end.values[:-1]>=GAP).all():
                possible.append(value(a))
        self.assertEqual(value(w[solve(w)]),max(possible))
    def test_budgeted_schedules(self):
        scores=pd.read_csv(HERE/'budgets.csv')
        for cap in [120,160,200]:
            rows=scores[scores.cap==cap]
            a=pd.read_csv(HERE/f'schedule_{cap}h.csv').sort_values('start')
            self.assertTrue(a.toi.is_unique)
            self.assertTrue((a.start.values[1:]-a.end.values[:-1]>=GAP-1e-8).all())
            self.assertTrue(a.bjd.isin(self.w.bjd).all())
            self.assertLessEqual((a.end-a.start).sum()*24,cap+1e-6)
            self.assertEqual((a.urgent.sum(),len(a)),max(zip(rows.urgent,rows.targets)))
            self.assertEqual(len(a),rows[rows.policy=='optimized'].targets.iloc[0])
