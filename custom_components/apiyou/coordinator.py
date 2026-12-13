import logging
from datetime import timedelta

import aiohttp
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, SCAN_INTERVAL
from .api import ApiYouApi

_LOGGER = logging.getLogger(__name__)


class ApiYouCoordinator(DataUpdateCoordinator):
    """Coordinator qui interroge l'API ApiFire et gère le token."""

    def __init__(self, hass, entry):
        self.entry = entry
        self.api = ApiYouApi(
            aiohttp.ClientSession(),
            entry.data["username"],
            entry.data["password"],
            token=entry.data.get("token"),
        )
        self.api.set_token_callback(self._persist_token)
        self.stove_id = entry.data["stove_id"]
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=SCAN_INTERVAL),
        )

    @property
    def device_info(self):
        """Informations communes à toutes les entités (registre HA)."""
        return DeviceInfo(
            identifiers={(DOMAIN, self.entry.entry_id)},
            name="Poêle Ravelli",
            manufacturer="Ravelli",
            model="Poêle à pellets",
        )

    def _persist_token(self, token):
        """Enregistre le nouveau token dans la config entry."""
        self.hass.config_entries.async_update_entry(
            self.entry,
            data={**self.entry.data, "token": token},
        )

    async def _async_update_data(self):
        """Récupère les données live du poêle."""
        try:
            return await self.api.get_live(self.stove_id)
        except Exception as err:
            raise UpdateFailed(f"Erreur de récupération des données : {err}") from err