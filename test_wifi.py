import unittest
from unittest.mock import patch
import wifi

class WifiTests(unittest.TestCase):
    def test_ssid_parser_distinguishes_bssid(self):
        self.assertEqual(wifi.parse_ssid('    BSSID : 11:22\n    SSID : zzuli-student\n'), 'zzuli-student')
    def test_already_connected_avoids_switch(self):
        with patch('wifi._run_netsh', return_value=(0, '    SSID : zzuli-student\n')) as run:
            self.assertTrue(wifi.ensure_connected(lambda _: None))
            self.assertEqual(run.call_count, 1)
    def test_permission_error_never_claims_connected(self):
        with patch('wifi._run_netsh', return_value=(1, 'error 5')):
            with self.assertRaises(wifi.WifiError):
                wifi.ensure_connected(lambda _: None)
    def test_other_network_connects_then_verifies(self):
        with patch('wifi._run_netsh', side_effect=[(0, 'SSID : Other'), (0, 'accepted'), (0, 'SSID : zzuli-student')]):
            with patch('wifi.time.sleep'):
                self.assertTrue(wifi.ensure_connected(lambda _: None))
