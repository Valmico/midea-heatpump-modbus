from __future__ import annotations

from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MideaDataUpdateCoordinator


class MideaCoordinatorEntity(CoordinatorEntity[MideaDataUpdateCoordinator]):
    def __init__(self, coordinator: MideaDataUpdateCoordinator, key: str) -> None:
        super().__init__(coordinator)
        self._key = key
        self._attr_has_entity_name = True
        self._attr_unique_id = (
            f"{DOMAIN}_{coordinator.config_entry.entry_id}_{coordinator.options.device_address}_{key}"
        )

    @property
    def device_info(self) -> DeviceInfo:
        return DeviceInfo(
            identifiers={(DOMAIN, self.coordinator.config_entry.entry_id)},
            manufacturer="Midea",
            model=f"RS485 {self.coordinator.options.protocol_profile.value}",
            name=self.coordinator.options.name,
            sw_version="Protocol map from Modbus KHA_KMK KHC v2",
        )
