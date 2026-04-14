import json
import os
import requests
from .base import StateStore

class GistStateStore(StateStore):
    """Implémentation StateStore via un Gist GitHub privé."""

    BASE_URL = "https://api.github.com"

    def __init__(self, gist_id: str, token: str):
        self.gist_id = gist_id
        self.token = token
        self._session = requests.Session()
        self._session.headers.update({
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        })
        self._timeout = 10  # secondes

    @classmethod
    def from_env(cls) -> "GistStateStore":
        """Crée depuis les variables d'environnement GIST_ID et GITHUB_TOKEN."""
        gist_id = os.environ["GIST_ID"]
        token = os.environ["GITHUB_TOKEN"]
        return cls(gist_id=gist_id, token=token)

    def __repr__(self) -> str:
        return f"GistStateStore(gist_id={self.gist_id!r})"

    def _get_gist(self) -> dict:
        resp = self._session.get(f"{self.BASE_URL}/gists/{self.gist_id}", timeout=self._timeout)
        resp.raise_for_status()
        return resp.json()

    def _read_file(self, filename: str) -> str:
        gist = self._get_gist()
        files = gist.get("files", {})
        if filename not in files:
            return ""
        file_info = files[filename]
        # Si le contenu est tronqué, fetch via raw_url
        if file_info.get("truncated"):
            raw = self._session.get(file_info["raw_url"], timeout=self._timeout)
            raw.raise_for_status()
            return raw.text
        return file_info.get("content", "")

    def _write_file(self, filename: str, content: str) -> None:
        payload = {"files": {filename: {"content": content}}}
        resp = self._session.patch(
            f"{self.BASE_URL}/gists/{self.gist_id}",
            json=payload,
            timeout=self._timeout,
        )
        resp.raise_for_status()

    def _parse_json(self, content: str, filename: str):
        try:
            return json.loads(content)
        except json.JSONDecodeError as e:
            raise ValueError(f"Corrupted {filename}: {e}") from e

    def read_state(self) -> dict:
        content = self._read_file("positions.json")
        if not content:
            return {}
        return self._parse_json(content, "positions.json")

    def write_state(self, state: dict) -> None:
        self._write_file("positions.json", json.dumps(state, indent=2))

    def read_trade_log(self) -> list:
        content = self._read_file("trade_log.json")
        if not content:
            return []
        return self._parse_json(content, "trade_log.json")

    def append_trade(self, trade: dict) -> None:
        log = self.read_trade_log()
        log.append(trade)
        self._write_file("trade_log.json", json.dumps(log, indent=2))

    def read_portfolio(self) -> dict:
        content = self._read_file("portfolio.json")
        if not content:
            return {}
        return self._parse_json(content, "portfolio.json")

    def write_portfolio(self, portfolio: dict) -> None:
        self._write_file("portfolio.json", json.dumps(portfolio, indent=2))
