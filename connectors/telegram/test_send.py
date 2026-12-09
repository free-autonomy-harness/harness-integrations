"""Тесты Telegram-коннектора (P4.2)."""
from __future__ import annotations

import io
import sys
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from connectors.telegram import send  # noqa: E402


class FormatEventTest(unittest.TestCase):
    def test_short_human_string(self) -> None:
        text = send.format_event({
            "type": "publish_dispatched",
            "title": "[fain] #43",
            "detail": "success via minimax",
            "url": "https://example.com/run",
        })
        self.assertIn("publish_dispatched", text)
        self.assertIn("[fain] #43", text)
        self.assertIn("success via minimax", text)
        self.assertIn("https://example.com/run", text)

    def test_empty_fields_ok(self) -> None:
        text = send.format_event({"type": "daily_digest", "title": "Дайджест"})
        self.assertIn("daily_digest", text)


class SendRetryTest(unittest.TestCase):
    def test_429_then_success(self) -> None:
        calls = []

        def fake_send(token, chat_id, text, *, timeout=0):
            calls.append(1)
            if len(calls) == 1:
                raise urllib.error.HTTPError("url", 429, "Too Many", {}, io.BytesIO(b"{}"))
            return {"ok": True}

        with mock.patch.object(send, "send_message", side_effect=fake_send), \
             mock.patch.object(send.time, "sleep", return_value=None):
            ok = send.send_with_retry("t", "c", "text")
        self.assertTrue(ok)
        self.assertEqual(len(calls), 2)

    def test_network_error_fail_soft(self) -> None:
        def fake_send(token, chat_id, text, *, timeout=0):
            raise urllib.error.URLError("down")

        with mock.patch.object(send, "send_message", side_effect=fake_send), \
             mock.patch.object(send.time, "sleep", return_value=None):
            ok = send.send_with_retry("t", "c", "text", attempts=2)
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()
