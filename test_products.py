import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import products
from urllib.parse import unquote
from fastapi import HTTPException

class ProductsTest(unittest.TestCase):
    def test_links(self):
        name='StatTrak™ AK-47 | Example & Test (Field-Tested)'
        q={p:dict(platformItemId=i) for p,i in [('C5','1017112849440555008'),('HALOSKINS','21'),('BUFF','27')]}
        meta=products.metadata({'links':{'youpin':'https://youpin898.com/market/goods-list?templateId=34&gameId=730'}})
        urls=products.links(name,q,meta)
        self.assertEqual(len(urls),4)
        self.assertEqual(unquote(urls['C5'].split('/')[-2]),name)
        self.assertIn('/1017112849440555008/',urls['C5'])
        self.assertIn('templateId=34&',urls['YOUPIN'])
        self.assertEqual(urls['BUFF'],'https://buff.163.com/goods/27')
        self.assertEqual(urls['HALOSKINS'],'https://www.haloskins.com/market/21')

    def test_untrusted_links(self):
        meta=products.metadata({'links':{'buff':'https://buff.163.com/goods/42','youpin':'https://invalid.local/?templateId=22'}})
        q={'BUFF':{'platformItemId':'33'},'C5':{'platformItemId':'1/other'}}
        self.assertEqual(products.links('skin',q,meta),{})
        with self.assertRaises(ValueError):
            products.fetch('http://127.0.0.1/')
        with self.assertRaises(HTTPException):
            products.icon('../bad')

    def test_disk_cache(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(products.feed,'DB',Path(tmp)/'test.sqlite'), patch.object(products,'CACHE',Path(tmp)/'pictures'):
            url='https://community.fastly.steamstatic.com/economy/image/fake_id'
            products.store({'sample':{'icon_url':url}},['sample'])
            with patch.object(products,'fetch',return_value=b'image') as fetch:
                for _ in range(2):
                    self.assertEqual(products.icon(products.digest(url)).body,b'image')
                fetch.assert_called_once_with(url)
