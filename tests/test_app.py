import json
import os
import unittest
from unittest.mock import patch

import app
from fastapi import Request, Response


class ChatEndpointTests(unittest.TestCase):
    def setUp(self):
        app.session_history.clear()

    @staticmethod
    def upstream_response(reply):
        class Response:
            def __enter__(self):
                return self

            def __exit__(self, *_):
                return False

            def read(self):
                return json.dumps({"choices": [{"message": {"content": reply}}]}).encode()

        return Response()

    @patch.dict(os.environ, {"API_KEY": "test-key", "MODEL": "test-model"})
    @patch("app.urlopen")
    def test_remembers_messages_for_the_same_session(self, mocked_urlopen):
        mocked_urlopen.side_effect = [
            self.upstream_response("Hello!"),
            self.upstream_response("We were discussing Python."),
        ]

        first_reply = app.respond_to_message("Hi", "session-one")
        second_reply = app.respond_to_message("What were we discussing?", "session-one")

        self.assertEqual(first_reply, "Hello!")
        self.assertEqual(second_reply, "We were discussing Python.")
        second_request = mocked_urlopen.call_args_list[1].args[0]
        payload = json.loads(second_request.data)
        self.assertEqual(payload["model"], "test-model")
        self.assertEqual(
            payload["messages"][-3:],
            [
                {"role": "user", "content": "Hi"},
                {"role": "assistant", "content": "Hello!"},
                {"role": "user", "content": "What were we discussing?"},
            ],
        )
        self.assertEqual(second_request.get_header("Authorization"), "Bearer " + "test-key")

    @patch.dict(os.environ, {}, clear=True)
    def test_requires_an_api_key(self):
        with self.assertRaises(app.HTTPException) as error:
            app.respond_to_message("Hi", "session-one")

        self.assertEqual(error.exception.status_code, 503)

    @patch("app.respond_to_message", return_value="Hello!")
    def test_replaces_invalid_session_cookie(self, _):
        request = Request(
            {
                "type": "http",
                "http_version": "1.1",
                "method": "POST",
                "scheme": "http",
                "path": "/chat",
                "raw_path": b"/chat",
                "query_string": b"",
                "headers": [(b"cookie", b"chat_session=not-a-uuid%0d%0aSet-Cookie%3Ainjected")],
                "server": ("testserver", 80),
                "client": ("testclient", 123),
                "root_path": "",
            }
        )
        response = Response()

        app.chat(app.ChatMessage(message="Hi"), request, response)

        cookie = response.headers["set-cookie"]
        self.assertIn("HttpOnly", cookie)
        self.assertNotIn("%0d", cookie.lower())
        self.assertNotIn("Set-Cookie:injected", cookie)


if __name__ == "__main__":
    unittest.main()
