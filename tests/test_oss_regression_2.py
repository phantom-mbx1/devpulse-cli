import io
import ssl
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from devpulse import build_parser, load_plugins


class TestSSLChainAudit(unittest.TestCase):
    def test_certificate_expiry_warning_threshold(self):
        plugins = load_plugins(strict_security=True)
        assert "ssl_chain_audit" in plugins, "ssl_chain_audit should be available as a CLI command"
        plugin = plugins["ssl_chain_audit"]
        parser = build_parser(plugins)

        def audit(*flags):
            args = parser.parse_args(["ssl_chain_audit", "--host", "192.0.2.1", *flags])
            output = io.StringIO()
            with redirect_stdout(output):
                status = plugin.run(args)
            return status, output.getvalue()

        now = ssl.cert_time_to_seconds("Jan  1 00:00:00 2030 GMT")
        with patch.object(plugin, "_peer_certificate") as fetch, patch.object(plugin, "time", return_value=now):
            fetch.return_value = {"notAfter": "Jan 15 00:00:00 2030 GMT"}
            status, message = audit()
            self.assertEqual(status, 1)
            self.assertIn("--allow-remote", message)
            fetch.assert_not_called()

            status, message = audit("--allow-remote")
            self.assertEqual(status, 2)
            self.assertIn("WARNING", message)
            self.assertIn("14 days", message)

            status, message = audit("--allow-remote", "--warn-days", "13")
            self.assertEqual(status, 0)
            self.assertNotIn("WARNING", message)
            self.assertIn("14 days", message)

            fetch.return_value = {"notAfter": "Jan 16 00:00:00 2030 GMT"}
            self.assertEqual(audit("--allow-remote")[0], 0)
