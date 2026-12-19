import unittest
import pandas as pd
from train import read,OUT,FEATURES,average_precision_score

class TestRanking(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a=pd.read_csv(OUT/'validation.csv')
        cls.c=pd.read_csv(OUT/'candidates.csv')
        cls.all=pd.concat([cls.a,cls.c])
    def test_population(self):
        clean=read().dropna(subset=FEATURES)
        self.assertCountEqual(clean.kepoi_name,self.all.kepoi_name)
    def test_labels(self):
        self.assertTrue(self.c.y.isna().all())
        self.assertEqual(set(self.c.koi_disposition),{'CANDIDATE'})
        self.assertTrue(self.a.y.eq(self.a.koi_disposition.eq('CONFIRMED')).all())
    def test_host_isolation(self):
        self.assertEqual(self.all.fold.nunique(),5)
        self.assertTrue(self.all.groupby('kepid').fold.nunique().eq(1).all())
    def test_features(self):
        self.assertEqual(len(FEATURES),9)
        self.assertFalse(any(s in f for f in FEATURES for s in ('disposition','flag','score','kepid','name')))
    def test_metrics(self):
        for name,hits,ap in [('trees',1423,.953341),('linear',1012,.659041)]:
            self.assertTrue(self.all[name].between(0,1).all())
            self.assertAlmostEqual(average_precision_score(self.a.y,self.a[name]),ap,places=5)
            self.assertEqual(self.a.nlargest(len(self.a)//5,name).y.sum(),hits)
    def test_queue(self):
        self.assertTrue(self.c.trees.is_monotonic_decreasing)
