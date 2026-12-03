from __future__ import annotations

from dataclasses import dataclass
from typing import Awaitable, Callable

from homeassistant.components.switch import SwitchDeviceClass, SwitchEntity, SwitchEntityDescription
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import MideaDataUpdateCoordinator
from .entity import MideaCoordinatorEntity
from .models import DeviceState
import logging

_LOGGER = logging.getLogger(__name__)


@dataclass(slots=True, frozen=True)
class SwitchDescription:
    entity: SwitchEntityDescription
    value_fn: Callable[[DeviceState], bool | None]
    turn_on_fn: Callable[[MideaDataUpdateCoordinator], Awaitable[None]]
    turn_off_fn: Callable[[MideaDataUpdateCoordinator], Awaitable[None]]


SWITCHES: tuple[SwitchDescription, ...] = (
    SwitchDescription(
        entity=SwitchEntityDescription(
            key="climate_curve_enabled_2", name="OG2 Climate Curve",
            icon="mdi:chart-line", device_class=SwitchDeviceClass.SWITCH,
        ),
        value_fn=lambda state: state.climate_curve_enabled_2,
        turn_on_fn=lambda coordinator: coordinator.async_change_curve(2, enabled=True),
        turn_off_fn=lambda coordinator: coordinator.async_change_curve(2, enabled=False),
    ),
    SwitchDescription(
        entity=SwitchEntityDescription(
            key="climate_curve_enabled_1", name="OG1 Climate Curve",
            icon="mdi:chart-line", device_class=SwitchDeviceClass.SWITCH,
        ),
        value_fn=lambda state: state.climate_curve_enabled_1,
        turn_on_fn=lambda coordinator: coordinator.async_change_curve(1, enabled=True),
        turn_off_fn=lambda coordinator: coordinator.async_change_curve(1, enabled=False),
    ),
    SwitchDescription(
        entity=SwitchEntityDescription(
            key="og1_heating_enabled",
            name="OG1 Heating",
            icon="mdi:heating-coil",
            device_class=SwitchDeviceClass.SWITCH,
        ),
        value_fn=lambda state: state.og1_heating_enabled,
        turn_on_fn=lambda coordinator: coordinator.device.async_set_og1_heating_enabled(True),
        turn_off_fn=lambda coordinator: coordinator.device.async_set_og1_heating_enabled(False),
    ),
    SwitchDescription(
        entity=SwitchEntityDescription(
            key="og2_heating_enabled",
            name="OG2 Heating",
            icon="mdi:heating-coil",
            device_class=SwitchDeviceClass.SWITCH,
        ),
        value_fn=lambda state: state.og2_heating_enabled,
        turn_on_fn=lambda coordinator: coordinator.device.async_set_og2_heating_enabled(True),
        turn_off_fn=lambda coordinator: coordinator.device.async_set_og2_heating_enabled(False),
    ),
    SwitchDescription(
        entity=SwitchEntityDescription(
            key="dhw_enabled",
            name="DHW Heating",
            icon="mdi:water-boiler",
            device_class=SwitchDeviceClass.SWITCH,
        ),
        value_fn=lambda state: state.dhw_enabled,
        turn_on_fn=lambda coordinator: coordinator.device.async_set_dhw_enabled(True),
        turn_off_fn=lambda coordinator: coordinator.device.async_set_dhw_enabled(False),
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: MideaDataUpdateCoordinator = hass.data["midea_rs485"][entry.entry_id]["coordinator"]
    _LOGGER.info("Setting up %s switch entities", len(SWITCHES))
    async_add_entities(MideaSwitch(coordinator, description) for description in SWITCHES)


class MideaSwitch(MideaCoordinatorEntity, SwitchEntity):
    def __init__(
        self,
        coordinator: MideaDataUpdateCoordinator,
        description: SwitchDescription,
    ) -> None:
        super().__init__(coordinator, description.entity.key)
        self.entity_description = description.entity
        self._description = description
        self._attr_name = description.entity.name

    @property
    def is_on(self) -> bool | None:
        if self.coordinator.data is None:
            return None
        return self._description.value_fn(self.coordinator.data)

    async def async_turn_on(self, **kwargs: object) -> None:
        await self._description.turn_on_fn(self.coordinator)
        if not self.entity_description.key.startswith("climate_curve_enabled_"):
            await self.coordinator.async_refresh()

    async def async_turn_off(self, **kwargs: object) -> None:
        await self._description.turn_off_fn(self.coordinator)
        if not self.entity_description.key.startswith("climate_curve_enabled_"):
            await self.coordinator.async_refresh()
