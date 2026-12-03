from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.exceptions import HomeAssistantError

from .const import DOMAIN
from .entity import MideaCoordinatorEntity


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry,
                            async_add_entities: AddEntitiesCallback) -> None:
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    async_add_entities(MideaCurveSelect(coordinator, zone) for zone in (1, 2))


class MideaCurveSelect(MideaCoordinatorEntity, SelectEntity):
    _attr_options = [str(i) for i in range(1, 10)]
    _attr_icon = "mdi:chart-line"

    def __init__(self, coordinator, zone: int) -> None:
        super().__init__(coordinator, f"climate_curve_select_{zone}")
        self._zone = zone
        self._attr_name = f"OG{zone} Climate Curve Selection"

    @property
    def current_option(self) -> str | None:
        data = self.coordinator.data
        value = getattr(data, f"climate_curve_zone_{self._zone}", None)
        return str(value) if value in range(1, 10) else None

    @property
    def available(self) -> bool:
        return super().available and getattr(
            self.coordinator.data, f"climate_curve_zone_{self._zone}", None
        ) is not None

    async def async_select_option(self, option: str) -> None:
        if option not in self.options:
            raise HomeAssistantError("Invalid curve")
        try:
            await self.coordinator.device.async_set_curve(self._zone, int(option))
        except Exception as err:
            raise HomeAssistantError(str(err)) from err
        finally:
            await self.coordinator.async_refresh()
