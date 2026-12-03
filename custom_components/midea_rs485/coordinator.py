from __future__ import annotations

import logging
import asyncio
from dataclasses import replace
from homeassistant.exceptions import HomeAssistantError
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
        self._curve_task = None
        self._pending_curves = {}
        self._curve_command_lock = asyncio.Lock()

    async def _async_update_data(self) -> DeviceState:
        try:
            return await self.device.async_read_state()
        except Exception as err:  # noqa: BLE001
            raise UpdateFailed(f"Failed to update Midea RS485 state: {err}") from err

    def _publish_curves(self, reads):
        if self.data is None or not self.last_update_success:
            return
        raw = dict(self.data.raw_data)
        registers = dict(raw.get("registers", {}))
        for address in (2, 5, 6, 136, 137, 203, 204):
            registers.pop(str(address), None)
            if address in reads:
                registers[str(address)] = reads[address]
        raw["registers"] = registers
        self.async_set_updated_data(replace(
            self.data,
            raw_data=raw,
            climate_curve_zone_1=reads[6] & 255 if 6 in reads else None,
            climate_curve_zone_2=(reads[6] >> 8) & 255 if 6 in reads else None,
            climate_curve_enabled_1=bool(reads[5] & 4096) if 5 in reads else None,
            climate_curve_enabled_2=bool(reads[5] & 8192) if 5 in reads else None,
            climate_curve_target_1=self.device.curve_target(reads, 1),
            climate_curve_target_2=self.device.curve_target(reads, 2),
        ))

    async def async_change_curve(self, zone, *, curve=None, enabled=None):
        async with self._curve_command_lock:
            try:
                if curve is not None:
                    await self.device.async_set_curve(zone, curve)
                else:
                    await self.device.async_set_curve_enabled(zone, enabled)
                    self._publish_curves(self.device.curve_snapshot())
            except Exception as err:
                raise HomeAssistantError(str(err)) from err
            self._pending_curves.setdefault(zone, {}).update(
                {"curve": curve} if curve is not None else {"enabled": enabled}
            )
            if self._curve_task is not None:
                self._curve_task.cancel()
            self._curve_task = self.hass.async_create_task(self._verify_curves())

    async def async_change_temperature(self, zone, temperature):
        async with self._curve_command_lock:
            try:
                await self.device.async_set_manual_temperature(zone, temperature)
            except Exception as err:
                raise HomeAssistantError(str(err)) from err
            self._pending_curves.setdefault(zone, {})["temperature"] = int(temperature)
            if self._curve_task is not None:
                self._curve_task.cancel()
            self._curve_task = self.hass.async_create_task(self._verify_curves())

    async def _verify_curves(self):
        await asyncio.sleep(10)
        async with self._curve_command_lock:
            pending = dict(self._pending_curves)
            reads = await self.device.async_read_curves(set(pending))
            self._pending_curves.clear()
            self._publish_curves(reads)
            for zone, expected in pending.items():
                actual = (reads[6] >> (8 * (zone - 1))) & 255 if 6 in reads else None
                enabled = bool(reads[5] & (1 << (11 + zone))) if 5 in reads else None
                manual = (reads[2] >> (8 * (zone - 1))) & 255 if 2 in reads else None
                if "temperature" in expected and manual != expected["temperature"]:
                    _LOGGER.warning("OG%s manual temperature verification failed", zone)
                if ("curve" in expected and actual != expected["curve"]) or (
                    "enabled" in expected and enabled != expected["enabled"]
                ):
                    _LOGGER.warning("OG%s curve verification failed: %s", zone, expected)

    async def async_cancel_curve_refresh(self):
        if self._curve_task is not None:
            self._curve_task.cancel()
            await asyncio.gather(self._curve_task, return_exceptions=True)
            self._curve_task = None
