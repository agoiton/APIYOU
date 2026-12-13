import aiohttp
import voluptuous as vol

from homeassistant import config_entries

from .const import DOMAIN
from .api import ApiYouApi, ApiYouAuthError

SCHEMA = vol.Schema({
    vol.Required("username"): str,
    vol.Required("password"): str,
    vol.Required("stove_id"): str,
})


class ApiYouConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            async with aiohttp.ClientSession() as session:
                api = ApiYouApi(session, user_input["username"], user_input["password"])
                try:
                    token = await api.login()
                except (ApiYouAuthError, Exception):
                    errors["base"] = "invalid_auth"
                else:
                    return self.async_create_entry(
                        title="ApiYou",
                        data={**user_input, "token": token},
                    )
        return self.async_show_form(
            step_id="user", data_schema=SCHEMA, errors=errors
        )
