from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from .const import DOMAIN, REGISTERS
from . import device_info

async def async_setup_entry(hass, entry, async_add_entities):
    coordinator, _ = hass.data[DOMAIN][entry.entry_id]
    async_add_entities([RegisterSensor(coordinator, entry, row) for row in REGISTERS]
                       + [HeaterPower(coordinator, entry)])

class RegisterSensor(CoordinatorEntity, SensorEntity):
    def __init__(self, coordinator, entry, row):
        super().__init__(coordinator)
        address, name, unit, signed, scale, device_class = row
        self.address = address
        self._attr_name = name
        self._attr_unique_id = {129: "load_output", 250: "ibh1_kw", 251: "ibh2_kw"}.get(
            address, f"{entry.entry_id}_{address}")
        self._attr_native_unit_of_measurement = unit
        self._attr_device_class = device_class
        if unit:
            self._attr_state_class = "measurement"
        self._attr_device_info = device_info(entry)

    @property
    def native_value(self):
        return self.coordinator.data[self.address]

class HeaterPower(CoordinatorEntity, SensorEntity):
    _attr_name = "Electric Heaters Power"
    _attr_unique_id = "electric_heaters_power_kw"
    _attr_native_unit_of_measurement = "kW"
    _attr_device_class = "power"
    _attr_state_class = "measurement"

    def __init__(self, coordinator, entry):
        super().__init__(coordinator)
        self._attr_device_info = device_info(entry)

    @property
    def native_value(self):
        data = self.coordinator.data
        return round((data[250] if data[129] & 1 else 0)
                     + (data[251] if data[129] & 2 else 0), 3)

