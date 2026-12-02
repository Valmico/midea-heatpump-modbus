from homeassistant.components.binary_sensor import BinarySensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN, BITS
from . import device_info

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator, _ = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([BitSensor(coordinator, entry, *row) for row in BITS])

class BitSensor(CoordinatorEntity, BinarySensorEntity):
    def __init__(self, coordinator, entry, name, bit, device_class):
        super().__init__(coordinator)
        self.bit = bit
        self._attr_name = name
        self._attr_unique_id = f"bit_{bit}_{name.lower()}"
        self._attr_device_class = device_class
        self._attr_device_info = device_info(entry)

    @property
    def is_on(self):
        return bool(self.coordinator.data[129] & (1 << self.bit))

