import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from fastapi import HTTPException
import journal

class JournalTests(unittest.TestCase):
    def setUp(self):
        self.now=1800000000
        self.s={'events':[], 'alerts':[], 'trades':[], 'desktop':False}
        self.row={'cost':1000,'net':1250,'steam':{'updateTime':self.now,'sellPrice':15},
                  'buy':{'updateTime':self.now,'platform':'C5'}}

    def act(self,op,**kwargs):
        journal.apply(self.s,dict(op=op,name='sample',**kwargs),self.now,{'sample'})

    def tick(self):
        return journal.evaluate(self.s,{'sample':self.row},self.now)

    def test_edges(self):
        for metric,value in [('ratio',8000),('cost',1000),('steam',1500)]:
            self.act('alert',metric=metric,value=value)
        self.assertEqual(len(self.tick()),3)
        self.assertFalse(self.tick())
        self.row['buy']['updateTime']-=901
        self.row['cost']=1100
        self.assertFalse(self.tick())
        self.row['buy']['updateTime']=self.now
        self.row['cost']=1000
        self.assertFalse(self.tick())
        self.row['cost']=1100
        self.tick()
        self.row['cost']=900
        self.assertEqual(len(self.tick()),2)
        self.act('read',ids=[e['id'] for e in self.s['events']])
        self.assertTrue(all(e['read'] for e in self.s['events']))

    def test_unlock_and_split(self):
        self.act('trade',unit=900,qty=4,bought=self.now,unlock=self.now+604800,platform='test')
        t=self.s['trades'][0]
        k=t['id']
        with self.assertRaises(HTTPException):
            self.act('sell',id=k,amount=1000,qty=1,time=self.now)
        self.assertFalse(self.tick())
        self.now+=604800
        self.assertEqual(len(self.tick()),1)
        self.assertFalse(self.tick())
        self.act('sell',id=k,amount=2500,qty=2,time=self.now)
        with self.assertRaises(HTTPException):
            self.act('sell',id=k,amount=2500,qty=3,time=self.now)
        self.act('sell',id=k,amount=2300,qty=2,time=self.now)
        self.assertEqual(sum(x['amount'] for x in t['sales']),4800)
        self.act('undoSale',id=k,sale=t['sales'][-1])
        self.assertEqual(len(t['sales']),1)
        self.act('deleteTrade',id=k)
        self.assertFalse(self.s['trades'])

    def test_persistence(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(journal,'DB',Path(tmp)/'test.sqlite'):
            journal.change(lambda s:s['alerts'].append({'id':'persist'}))
            self.assertEqual(journal.view()['alerts'],[{'id':'persist'}])
            with self.assertRaises(RuntimeError):
                def abort(s):
                    s['alerts'].clear()
                    raise RuntimeError()
                journal.change(abort)
            self.assertTrue(journal.view()['alerts'])
