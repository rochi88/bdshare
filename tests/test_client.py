# _*_ coding:utf-8 _*_
'''
Offline tests for the BDShare client's response cache.
'''
import unittest
from unittest import mock

import pandas as pd

import bdshare


class TestClientCache(unittest.TestCase):

    def setUp(self):
        self.calls = 0

        def fake_codes():
            self.calls += 1
            return pd.DataFrame({"symbol": ["GP", "BATBC"]})

        patcher = mock.patch.object(bdshare, "get_current_trading_code", fake_codes)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_second_call_is_a_cache_hit(self):
        bd = bdshare.BDShare(cache_enabled=True)
        first = bd.get_trading_codes(use_cache=True)
        second = bd.get_trading_codes(use_cache=True)
        self.assertIs(first, second)
        self.assertEqual(self.calls, 1)

    def test_use_cache_false_always_fetches(self):
        bd = bdshare.BDShare(cache_enabled=True)
        bd.get_trading_codes(use_cache=False)
        bd.get_trading_codes(use_cache=False)
        self.assertEqual(self.calls, 2)

    def test_cache_disabled_always_fetches(self):
        bd = bdshare.BDShare(cache_enabled=False)
        bd.get_trading_codes()
        bd.get_trading_codes()
        self.assertEqual(self.calls, 2)

    def test_clear_cache_forces_a_new_fetch(self):
        bd = bdshare.BDShare(cache_enabled=True)
        bd.get_trading_codes()
        bd.clear_cache()
        bd.get_trading_codes()
        self.assertEqual(self.calls, 2)

    def test_empty_result_is_cached_too(self):
        def empty():
            self.calls += 1
            return pd.DataFrame()

        with mock.patch.object(bdshare, "get_current_trading_code", empty):
            bd = bdshare.BDShare(cache_enabled=True)
            bd.get_trading_codes()
            bd.get_trading_codes()
        self.assertEqual(self.calls, 1)
