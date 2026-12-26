"""Offline checks. No API key or network required."""
import unittest
from monitor import choose
from ranking import net, pairs
from universe import slim,gun
from liquidity import volatility

class TestMonitor(unittest.TestCase):
 def test_age_and_price(self):
  def quote(price,stamp):
   return dict(sellPrice=price,updateTime=stamp)
  main={'BUFF':quote(11,9960),'C5':quote(7,9099),'YOUPIN':quote(13,9900)}
  extra={'BUFF':quote(5,9900),'YOUPIN':quote(10,9990)}
  ordered=choose(main,extra,10000)
  self.assertEqual([r['sellPrice'] for r in ordered],[10,11,7])
  self.assertEqual(ordered[0]['updateTime'],9990)
 def test_volume_field_and_currency(self):
  usd={'native_currency':{'code':'USD','ask':12},'ask_volume':100}
  steam={'volume_24h':53,'sell_order_count':3000,'updated_at':'2026-12-25T00:00:00.123Z'}
  rows=slim({'a':{'steam':steam,'buff':usd},'b':{'steam':{'sell_order_count':99}}})
  self.assertEqual(rows['a'][0],53)
  self.assertFalse(rows['a'][2])
  self.assertNotIn('b',rows)
 def test_exact_pair(self):
  p=pairs({1:8,2:7,4:7},{8:11.5,10:11.5},15)
  self.assertEqual(len(p),1)
  self.assertEqual(p[0][1],80)
  self.assertEqual(net(11.50),1000)
 def test_coverage(self):
  self.assertIsNone(volatility({d:10 for d in range(20)},30))
  self.assertEqual(volatility({d:10 for d in range(21)},30),0)
  self.assertTrue(gun('StatTrak™ AK-47 | Redline (Field-Tested)'))
  self.assertFalse(gun('Sticker | Redline'))
if __name__=='__main__':unittest.main()
