from homeassistant.components.number import NumberEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    coord = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        ApiYouNumber(coord, 806, "setpt_power", "Puissance", 0, 100, 1, 1),
        ApiYouNumber(coord, 800, "setpt_tzone1", "Consigne température", 5, 30, 0.5, 10),
    ])


class ApiYouNumber(CoordinatorEntity, NumberEntity):
    def __init__(self, coord, params_id, key, name, mn, mx, step, scale):
        super().__init__(coord)
        self._params_id = params_id
        self._key = key
        self._scale = scale
        self._attr_name = f"ApiYou {name}"
        self._attr_unique_id = f"apiyou_{key}"
        self._attr_native_min_value = mn
        self._attr_native_max_value = mx
        self._attr_native_step = step

    @property
    def device_info(self):
        return self.coordinator.device_info

    @property
    def native_value(self):
        v = self.coordinator.data.get(self._key)
        return round(v / self._scale, 1) if v is not None else None

    async def async_set_native_value(self, value):
        raw = int(value * self._scale)
        await self.coordinator.api.send(self.coordinator.stove_id, self._params_id, raw)
        await self.coordinator.async_request_refresh()