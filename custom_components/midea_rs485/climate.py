from homeassistant.components.climate import ClimateEntity, ClimateEntityFeature, HVACMode
from homeassistant.const import UnitOfTemperature, ATTR_TEMPERATURE
from homeassistant.exceptions import HomeAssistantError
from .const import DOMAIN
from .entity import MideaCoordinatorEntity


async def async_setup_entry(hass, entry, async_add_entities):
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(MideaWaterClimate(coordinator, zone) for zone in (1, 2))


class MideaWaterClimate(MideaCoordinatorEntity, ClimateEntity):
    _attr_temperature_unit = UnitOfTemperature.CELSIUS
    _attr_target_temperature_step = 1
    _attr_hvac_modes = [HVACMode.HEAT, HVACMode.OFF]
    _enable_turn_on_off_backwards_compatibility = False

    def __init__(self, coordinator, zone):
        super().__init__(coordinator, f"og{zone}_water_climate")
        self._zone = zone
        self._attr_name = f"OG{zone} Water Temperature"

    def _value(self, name):
        return getattr(self.coordinator.data, name, None)

    def _byte(self, address):
        data = self.coordinator.data
        value = data.raw_data.get("registers", {}).get(str(address)) if data else None
        return (value >> (8 * (self._zone - 1))) & 255 if value is not None else None

    @property
    def current_temperature(self):
        return self._value(f"og{self._zone}_temperature")

    @property
    def target_temperature(self):
        active = self._value(f"climate_curve_enabled_{self._zone}")
        if active is True:
            return self._value(f"climate_curve_target_{self._zone}")
        value = self._byte(2)
        return value if active is False and value not in (None, 255) else None

    @property
    def hvac_mode(self):
        return HVACMode.HEAT if self._value(f"og{self._zone}_heating_enabled") else HVACMode.OFF

    @property
    def supported_features(self):
        low, high = self._byte(204), self._byte(203)
        if self._value(f"climate_curve_enabled_{self._zone}") is False and low is not None and high is not None and 22 <= low <= high <= 70:
            return ClimateEntityFeature.TARGET_TEMPERATURE
        return ClimateEntityFeature(0)

    @property
    def min_temp(self):
        return self._byte(204) if self._byte(204) in range(22, 71) else 22

    @property
    def max_temp(self):
        return self._byte(203) if self._byte(203) in range(22, 71) else 70

    async def async_set_temperature(self, **kwargs):
        if not self.supported_features & ClimateEntityFeature.TARGET_TEMPERATURE:
            raise HomeAssistantError("Manual temperature unavailable; disable the curve and check limits")
        if ATTR_TEMPERATURE in kwargs:
            await self.coordinator.async_change_temperature(self._zone, kwargs[ATTR_TEMPERATURE])

    async def async_set_hvac_mode(self, hvac_mode):
        if hvac_mode not in self.hvac_modes:
            raise HomeAssistantError("Unsupported HVAC mode")
        setter = getattr(self.coordinator.device, f"async_set_og{self._zone}_heating_enabled")
        await setter(hvac_mode == HVACMode.HEAT)
        await self.coordinator.async_refresh()
