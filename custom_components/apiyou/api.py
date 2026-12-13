import logging
import aiohttp

from .const import BASE_URL, LOGIN_URL

_LOGGER = logging.getLogger(__name__)


class ApiYouAuthError(Exception):
    pass


class ApiYouApi:
    def __init__(self, session, username, password, token=None):
        self._session = session
        self._username = username
        self._password = password
        self._token = token
        self._on_token_refreshed = None

    def set_token_callback(self, cb):
        self._on_token_refreshed = cb

    async def login(self):
        async with self._session.get(LOGIN_URL) as r:
            flow = await r.json()
        csrf = next(
            (n["attributes"]["value"] for n in flow["ui"]["nodes"]
             if n["attributes"].get("name") == "csrf_token"),
            "",
        )
        async with self._session.post(
            flow["ui"]["action"],
            json={
                "identifier": self._username,
                "password": self._password,
                "method": "password",
                "csrf_token": csrf,
            },
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "User-Agent": "Dart/3.9 (dart:io)",
            },
        ) as r:
            if r.status not in (200, 201):
                raise ApiYouAuthError(f"login failed {r.status}")
            data = await r.json()
        self._token = data["session_token"]
        if self._on_token_refreshed:
            self._on_token_refreshed(self._token)
        return self._token

    def _headers(self):
        return {"Authorization": f"Bearer {self._token}", "Accept": "application/json"}

    async def _request(self, method, path, **kwargs):
        url = f"{BASE_URL}{path}"
        async with self._session.request(method, url, headers=self._headers(), **kwargs) as r:
            if r.status == 401:
                _LOGGER.warning("Token expiré (401), reconnexion...")
                await self.login()
                async with self._session.request(
                    method, url, headers=self._headers(), **kwargs
                ) as r2:
                    r2.raise_for_status()
                    return await r2.json()
            r.raise_for_status()
            return await r.json()

    async def get_live(self, stove_id):
        return (await self._request(
            "GET", f"/api/v1/stoves/users/stoves/{stove_id}/live"
        ))["data"]

    async def send(self, stove_id, params_id, value):
        return await self._request(
            "POST",
            f"/api/v1/stoves/users/stoves/{stove_id}/send_message",
            json={"params": [{"paramsId": params_id, "value": value}]},
        )
