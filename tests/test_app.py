import json
import os
import unittest
from unittest.mock import patch

import app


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


if __name__ == "__main__":
    unittest.main()
