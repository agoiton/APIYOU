from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


async def async_setup_entry(hass, entry, async_add_entities):
    coord = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([
        ApiYouTemp(coord, "in_tzone1", "Température pièce"),
        ApiYouTemp(coord, "in_tfumes", "Température fumées"),
        ApiYouSensor(coord, "stat_power", "Puissance réelle", "%"),
        ApiYouSensor(coord, "stat_on", "État", None),
    ])


class ApiYouBase(CoordinatorEntity, SensorEntity):
    def __init__(self, coord, key, name, unit=None):
        super().__init__(coord)
        self._key = key
        self._attr_name = name
        self._attr_native_unit_of_measurement = unit
        self._attr_unique_id = f"apiyou_{key}"
        self._attr_device_info = coord.device_info


class ApiYouSensor(ApiYouBase):
    @property
    def native_value(self):
        return self.coordinator.data.get(self._key)


class ApiYouTemp(ApiYouBase):
    @property
    def native_value(self):
        v = self.coordinator.data.get(self._key)
        return round(v / 10, 1) if v is not None else None