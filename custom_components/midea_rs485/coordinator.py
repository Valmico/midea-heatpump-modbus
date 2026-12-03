from __future__ import annotations

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .device import MideaHeatPumpDevice
from .models import DeviceState, IntegrationOptions

_LOGGER = logging.getLogger(__name__)


class MideaDataUpdateCoordinator(DataUpdateCoordinator[DeviceState]):
    def __init__(
        self,
        hass: HomeAssistant,
        *,
        config_entry: ConfigEntry,
        device: MideaHeatPumpDevice,
        options: IntegrationOptions,
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=f"{options.name}_coordinator",
            update_interval=timedelta(seconds=options.scan_interval),
        )
        self.config_entry = config_entry
        self.device = device
        self.options = options

    async def _async_update_data(self) -> DeviceState:
        try:
            return await self.device.async_read_state()
        except Exception as err:  # noqa: BLE001
            raise UpdateFailed(f"Failed to update Midea RS485 state: {err}") from err
