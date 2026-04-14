import json
import os
import unittest
from unittest.mock import MagicMock, patch

from bot.state import GistStateStore


def make_store():
    return GistStateStore(gist_id="test_gist_id", token="test_token")


def gist_response(files: dict) -> MagicMock:
    """Construit un mock de réponse GET /gists/{id}."""
    resp = MagicMock()
    resp.raise_for_status = MagicMock()
    resp.json.return_value = {"files": files}
    return resp


def patch_resp() -> MagicMock:
    """Mock de réponse PATCH."""
    resp = MagicMock()
    resp.raise_for_status = MagicMock()
    return resp


class TestReadState(unittest.TestCase):
    def test_read_state_valid(self):
        """read_state retourne le dict quand positions.json existe."""
        store = make_store()
        data = {"AAPL": {"qty": 10, "avg_price": 150.0}}
        store._session.get = MagicMock(return_value=gist_response({
            "positions.json": {"truncated": False, "content": json.dumps(data)}
        }))
        result = store.read_state()
        self.assertEqual(result, data)

    def test_read_state_missing_file(self):
        """read_state retourne {} quand positions.json absent du Gist."""
        store = make_store()
        store._session.get = MagicMock(return_value=gist_response({}))
        result = store.read_state()
        self.assertEqual(result, {})


class TestWriteState(unittest.TestCase):
    def test_write_state_calls_patch(self):
        """write_state envoie un PATCH avec le bon payload."""
        store = make_store()
        patch_mock = MagicMock(return_value=patch_resp())
        store._session.patch = patch_mock

        state = {"TSLA": {"qty": 5, "avg_price": 200.0}}
        store.write_state(state)

        patch_mock.assert_called_once()
        call_kwargs = patch_mock.call_args
        payload = call_kwargs.kwargs.get("json") or call_kwargs.args[1] if len(call_kwargs.args) > 1 else call_kwargs.kwargs["json"]
        self.assertIn("positions.json", payload["files"])
        written = json.loads(payload["files"]["positions.json"]["content"])
        self.assertEqual(written, state)


class TestReadTradeLog(unittest.TestCase):
    def test_read_trade_log_empty(self):
        """read_trade_log retourne [] quand trade_log.json absent."""
        store = make_store()
        store._session.get = MagicMock(return_value=gist_response({}))
        result = store.read_trade_log()
        self.assertEqual(result, [])


class TestAppendTrade(unittest.TestCase):
    def test_append_trade(self):
        """append_trade lit le log existant, ajoute l'entrée, écrit."""
        store = make_store()
        existing_log = [{"symbol": "AAPL", "action": "buy", "qty": 10}]
        new_trade = {"symbol": "TSLA", "action": "buy", "qty": 5}

        get_mock = MagicMock(return_value=gist_response({
            "trade_log.json": {"truncated": False, "content": json.dumps(existing_log)}
        }))
        patch_mock = MagicMock(return_value=patch_resp())
        store._session.get = get_mock
        store._session.patch = patch_mock

        store.append_trade(new_trade)

        patch_mock.assert_called_once()
        call_kwargs = patch_mock.call_args
        payload = call_kwargs.kwargs.get("json") or call_kwargs.args[1]
        written = json.loads(payload["files"]["trade_log.json"]["content"])
        self.assertEqual(len(written), 2)
        self.assertEqual(written[0], existing_log[0])
        self.assertEqual(written[1], new_trade)


class TestReadStateTruncated(unittest.TestCase):
    def test_read_state_truncated_file(self):
        """_read_file fetch via raw_url si truncated=True."""
        store = make_store()
        data = {"AAPL": {"qty": 10, "avg_price": 150.0}}

        raw_resp = MagicMock()
        raw_resp.raise_for_status = MagicMock()
        raw_resp.text = json.dumps(data)

        gist_resp = gist_response({
            "positions.json": {
                "truncated": True,
                "raw_url": "https://raw.githubusercontent.com/example",
                "content": "",
            }
        })

        def get_side_effect(url, **kwargs):
            if "raw.githubusercontent" in url:
                return raw_resp
            return gist_resp

        store._session.get = MagicMock(side_effect=get_side_effect)
        result = store.read_state()
        self.assertEqual(result, data)


class TestReadStateInvalidJson(unittest.TestCase):
    def test_read_state_invalid_json(self):
        """read_state lève ValueError si le JSON est corrompu."""
        store = make_store()
        store._session.get = MagicMock(return_value=gist_response({
            "positions.json": {"truncated": False, "content": "invalid json {{{"}
        }))
        with self.assertRaises(ValueError) as ctx:
            store.read_state()
        self.assertIn("positions.json", str(ctx.exception))


class TestFromEnv(unittest.TestCase):
    def test_from_env(self):
        """from_env crée l'instance depuis les variables d'environnement."""
        env = {"GIST_ID": "env_gist_123", "GITHUB_TOKEN": "env_token_abc"}
        with patch.dict(os.environ, env):
            store = GistStateStore.from_env()
        self.assertEqual(store.gist_id, "env_gist_123")
        self.assertEqual(store.token, "env_token_abc")


if __name__ == "__main__":
    unittest.main()
