from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import UnitOfPower, UnitOfTemperature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .coordinator import MideaDataUpdateCoordinator
from .entity import MideaCoordinatorEntity
from .models import DeviceState
import logging

_LOGGER = logging.getLogger(__name__)


@dataclass(slots=True, frozen=True)
class SensorDescription:
    entity: SensorEntityDescription
    value_fn: Callable[[DeviceState], float | None]


SENSORS: tuple[SensorDescription, ...] = (
    SensorDescription(
        entity=SensorEntityDescription(
            key="climate_curve_target_2", name="OG2 Climate Curve Target",
            device_class=SensorDeviceClass.TEMPERATURE,
            native_unit_of_measurement=UnitOfTemperature.CELSIUS,
            state_class=SensorStateClass.MEASUREMENT,
        ),
        value_fn=lambda state: state.climate_curve_target_2,
    ),
    SensorDescription(
        entity=SensorEntityDescription(
            key="climate_curve_target_1", name="OG1 Climate Curve Target",
            device_class=SensorDeviceClass.TEMPERATURE,
            native_unit_of_measurement=UnitOfTemperature.CELSIUS,
            state_class=SensorStateClass.MEASUREMENT,
        ),
        value_fn=lambda state: state.climate_curve_target_1,
    ),
    SensorDescription(
        entity=SensorEntityDescription(
            key="compressor_frequency_hz",
            name="Compressor Frequency",
            native_unit_of_measurement="Hz",
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:sine-wave",
        ),
        value_fn=lambda state: state.compressor_frequency_hz,
    ),
    SensorDescription(
        entity=SensorEntityDescription(
            key="compressor_target_frequency_hz",
            name="Compressor Target Frequency",
            native_unit_of_measurement="Hz",
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:target",
        ),
        value_fn=lambda state: state.compressor_target_frequency_hz,
    ),
    SensorDescription(
        entity=SensorEntityDescription(
            key="pmv_opening_percent",
            name="PMV Opening",
            native_unit_of_measurement="P",
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:valve",
        ),
        value_fn=lambda state: state.pmv_opening_percent,
    ),
    SensorDescription(
        entity=SensorEntityDescription(
            key="water_inlet_temperature",
            name="Water Inlet Temperature",
            device_class=SensorDeviceClass.TEMPERATURE,
            native_unit_of_measurement=UnitOfTemperature.CELSIUS,
            state_class=SensorStateClass.MEASUREMENT,
        ),
        value_fn=lambda state: state.water_inlet_temperature,
    ),
    SensorDescription(
        entity=SensorEntityDescription(
            key="heat_exchanger_temperature",
            name="Condenser Temperature",
            device_class=SensorDeviceClass.TEMPERATURE,
            native_unit_of_measurement=UnitOfTemperature.CELSIUS,
            state_class=SensorStateClass.MEASUREMENT,
        ),
        value_fn=lambda state: state.heat_exchanger_temperature,
    ),
    SensorDescription(
        entity=SensorEntityDescription(
            key="climate_curve_zone_1",
            name="Climate Curve Zone 1",
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:chart-bell-curve-cumulative",
        ),
        value_fn=lambda state: float(state.climate_curve_zone_1)
        if state.climate_curve_zone_1 is not None
        else None,
    ),
    SensorDescription(
        entity=SensorEntityDescription(
            key="climate_curve_zone_2",
            name="Climate Curve Zone 2",
            state_class=SensorStateClass.MEASUREMENT,
            icon="mdi:chart-bell-curve-cumulative",
        ),
        value_fn=lambda state: float(state.climate_curve_zone_2)
        if state.climate_curve_zone_2 is not None
        else None,
    ),
    SensorDescription(
        entity=SensorEntityDescription(
            key="outdoor_temperature",
            name="Outdoor Temperature",
            device_class=SensorDeviceClass.TEMPERATURE,
            native_unit_of_measurement=UnitOfTemperature.CELSIUS,
            state_class=SensorStateClass.MEASUREMENT,
        ),
        value_fn=lambda state: state.outdoor_temperature,
    ),
    SensorDescription(
        entity=SensorEntityDescription(
            key="og1_temperature",
            name="OG1 Temperature",
            device_class=SensorDeviceClass.TEMPERATURE,
            native_unit_of_measurement=UnitOfTemperature.CELSIUS,
            state_class=SensorStateClass.MEASUREMENT,
        ),
        value_fn=lambda state: state.og1_temperature,
    ),
    SensorDescription(
        entity=SensorEntityDescription(
            key="og2_temperature",
            name="OG2 Temperature",
            device_class=SensorDeviceClass.TEMPERATURE,
            native_unit_of_measurement=UnitOfTemperature.CELSIUS,
            state_class=SensorStateClass.MEASUREMENT,
        ),
        value_fn=lambda state: state.og2_temperature,
    ),
    SensorDescription(
        entity=SensorEntityDescription(
            key="thermal_power_kw",
            name="Thermal Power",
            device_class=SensorDeviceClass.POWER,
            native_unit_of_measurement=UnitOfPower.WATT,
            state_class=SensorStateClass.MEASUREMENT,
        ),
        value_fn=lambda state: state.thermal_power_kw,
    ),
    SensorDescription(
        entity=SensorEntityDescription(
            key="electrical_power_kw",
            name="Electrical Power",
            device_class=SensorDeviceClass.POWER,
            native_unit_of_measurement=UnitOfPower.KILO_WATT,
            state_class=SensorStateClass.MEASUREMENT,
        ),
        value_fn=lambda state: state.electrical_power_kw,
    ),
    SensorDescription(
        entity=SensorEntityDescription(
            key="heater_power_kw",
            name="Heater Power",
            device_class=SensorDeviceClass.POWER,
            native_unit_of_measurement=UnitOfPower.KILO_WATT,
            state_class=SensorStateClass.MEASUREMENT,
        ),
        value_fn=lambda state: state.heater_power_kw,
    ),
    SensorDescription(
        entity=SensorEntityDescription(
            key="device_heater_stage_1_power_kw",
            name="Heater Stage 1 Rated Power",
            device_class=SensorDeviceClass.POWER,
            native_unit_of_measurement=UnitOfPower.KILO_WATT,
            state_class=SensorStateClass.MEASUREMENT,
            entity_category=EntityCategory.DIAGNOSTIC,
        ),
        value_fn=lambda state: state.device_heater_stage_1_power_kw,
    ),
    SensorDescription(
        entity=SensorEntityDescription(
            key="device_heater_stage_2_power_kw",
            name="Heater Stage 2 Rated Power",
            device_class=SensorDeviceClass.POWER,
            native_unit_of_measurement=UnitOfPower.KILO_WATT,
            state_class=SensorStateClass.MEASUREMENT,
            entity_category=EntityCategory.DIAGNOSTIC,
        ),
        value_fn=lambda state: state.device_heater_stage_2_power_kw,
    ),
    SensorDescription(
        entity=SensorEntityDescription(
            key="tank_heater_power_kw",
            name="Tank Heater Rated Power",
            device_class=SensorDeviceClass.POWER,
            native_unit_of_measurement=UnitOfPower.KILO_WATT,
            state_class=SensorStateClass.MEASUREMENT,
            entity_category=EntityCategory.DIAGNOSTIC,
        ),
        value_fn=lambda state: state.tank_heater_power_kw,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    coordinator: MideaDataUpdateCoordinator = hass.data["midea_rs485"][entry.entry_id]["coordinator"]
    _LOGGER.info("Setting up %s sensor entities", len(SENSORS))
    async_add_entities(MideaSensor(coordinator, description) for description in SENSORS)


class MideaSensor(MideaCoordinatorEntity, SensorEntity):
    def __init__(
        self,
        coordinator: MideaDataUpdateCoordinator,
        description: SensorDescription,
    ) -> None:
        super().__init__(coordinator, description.entity.key)
        self.entity_description = description.entity
        self._description = description
        self._attr_name = description.entity.name

    @property
    def native_value(self) -> float | None:
        if self.coordinator.data is None:
            return None
        return self._description.value_fn(self.coordinator.data)

    @property
    def extra_state_attributes(self) -> dict[str, str] | None:
        if self._description.entity.key not in {"og1_temperature", "og2_temperature"}:
            return None
        return {
            "source_note": "Mapped from registers 110 and 111 based on device-side verification.",
        }
