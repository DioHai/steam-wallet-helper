import unittest
import timing
from ranking import net

class TimingTests(unittest.TestCase):
    def test_only_same_closed_days(self):
        buy = {day:8 for day in range(101)}
        steam = {day:11.5 for day in range(101) if day!=98}
        buy.update({9:0.1, 10:5, 69:7, 92:6, 94:7, 98:1, 100:0.1})
        windows = timing.summarize(buy,steam,100,net)
        self.assertEqual([w['count'] for w in windows],[6,29,89])
        self.assertEqual([w['low'] for w in windows],[700,600,500])
        self.assertEqual(windows[0]['bestRatio'],70)
        self.assertEqual(windows[0]['midRatio'],80)
        self.assertEqual(windows[0]['lag'],1)
        self.assertEqual(windows[2]['bestDate'],'1970-01-11')

    def test_lowest_cost_is_not_lowest_ratio(self):
        w=timing.summarize({1:8,2:7,3:8},{1:11.5,2:8.05,3:11.5},4,net)[0]
        self.assertEqual((w['low'],w['bestCost'],w['bestRatio']),(700,800,80))
        self.assertEqual(w['bestDate'],'1970-01-04')

    def test_no_fabricated_prices(self):
        result=timing.summarize({3:1,5:2},{3:0,6:3},10,net)
        self.assertEqual([w['count'] for w in result],[0,0,0])
