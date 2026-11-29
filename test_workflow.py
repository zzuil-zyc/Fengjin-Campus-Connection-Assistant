import unittest
from unittest.mock import patch

import app


class WorkflowTests(unittest.TestCase):
    def test_wifi_failure_never_submits_login(self):
        with patch('app.wifi.ensure_connected', side_effect=RuntimeError('no network')), patch('app.portal.login') as login:
            with self.assertRaises(RuntimeError):
                app.run_connection('user', 'secret', '校园网', lambda _: None)
            login.assert_not_called()

    def test_connect_passes_fields_to_portal(self):
        with patch('app.wifi.ensure_connected', return_value=True), patch('app.portal.login', return_value={'status': 'submitted'}) as login:
            callback = lambda _: None
            result = app.run_connection('user', 'secret', '校园网', callback)
            self.assertEqual(result['status'], 'submitted')
            login.assert_called_once_with('user', 'secret', '校园网', callback)

    def test_false_wifi_result_cannot_submit(self):
        with patch('app.wifi.ensure_connected', return_value=False), patch('app.portal.login') as login:
            with self.assertRaises(RuntimeError):
                app.run_connection('user', 'secret', '校园网', lambda _: None)
            login.assert_not_called()

if __name__ == '__main__':
    unittest.main()
