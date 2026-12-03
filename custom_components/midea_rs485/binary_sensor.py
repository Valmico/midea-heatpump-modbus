from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
    BinarySensorEntityDescription,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import MideaDataUpdateCoordinator
from .entity import MideaCoordinatorEntity
from .models import DeviceState
import logging

_LOGGER = logging.getLogger(__name__)


@dataclass(slots=True, frozen=True)
class BinarySensorDescription:
    entity: BinarySensorEntityDescription
    value_fn: Callable[[DeviceState], bool | None]


BINARY_SENSORS: tuple[BinarySensorDescription, ...] = (
    BinarySensorDescription(
        entity=BinarySensorEntityDescription(
            key="defrost_active",
            name="Defrost",
            device_class=BinarySensorDeviceClass.RUNNING,
            icon="mdi:snowflake-melt",
        ),
        value_fn=lambda state: state.defrost_active,
    ),
    BinarySensorDescription(
        entity=BinarySensorEntityDescription(
            key="dhw_function_enabled",
            name="DHW Function Enabled",
            device_class=BinarySensorDeviceClass.RUNNING,
            icon="mdi:water-boiler",
        ),
        value_fn=lambda state: state.dhw_function_enabled,
    ),
    BinarySensorDescription(
        entity=BinarySensorEntityDescription(
            key="heater_stage_1_active",
            name="Heater Stage 1",
            device_class=BinarySensorDeviceClass.HEAT,
            icon="mdi:radiator",
        ),
        value_fn=lambda state: state.heater_stage_1_active,
    ),
    BinarySensorDescription(
        entity=BinarySensorEntityDescription(
            key="heater_stage_2_active",
            name="Heater Stage 2",
            device_class=BinarySensorDeviceClass.HEAT,
            icon="mdi:radiator",
        ),
        value_fn=lambda state: state.heater_stage_2_active,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: MideaDataUpdateCoordinator = hass.data["midea_rs485"][entry.entry_id]["coordinator"]
    _LOGGER.info("Setting up %s binary sensor entities", len(BINARY_SENSORS))
    async_add_entities(
        MideaBinarySensor(coordinator, description) for description in BINARY_SENSORS
    )


class MideaBinarySensor(MideaCoordinatorEntity, BinarySensorEntity):
    def __init__(
        self,
        coordinator: MideaDataUpdateCoordinator,
        description: BinarySensorDescription,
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
