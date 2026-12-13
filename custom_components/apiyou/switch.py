from homeassistant.components.switch import SwitchEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([ApiYouSwitch(hass.data[DOMAIN][entry.entry_id])])


class ApiYouSwitch(CoordinatorEntity, SwitchEntity):
    _attr_name = "ApiYou Marche/Arrêt"
    _attr_unique_id = "apiyou_power_switch"

    @property
    def device_info(self):
        return self.coordinator.device_info

    @property
    def is_on(self):
        return bool(self.coordinator.data.get("stat_on"))

    async def async_turn_on(self, **kwargs):
        await self.coordinator.api.send(self.coordinator.stove_id, 809, 1)
        await self.coordinator.async_request_refresh()

    async def async_turn_off(self, **kwargs):
        await self.coordinator.api.send(self.coordinator.stove_id, 809, 0)
        await self.coordinator.async_request_refresh()