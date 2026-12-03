from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass

from .const import CURVE_POLL_INTERVAL_SECONDS, HeaterPowerMode, ProtocolProfile, SLOW_POLL_INTERVAL_SECONDS
from .models import DeviceState, IntegrationOptions
from .protocol import MideaModbusClient


@dataclass(slots=True, frozen=True)
class RegisterMap:
    climate_curve_selection: int = 6
    compressor_frequency: int = 100
    compressor_target_frequency: int = 132
    pmv_opening: int = 103
    water_inlet_temperature: int = 104
    heat_exchanger_temperature: int = 106
    outdoor_temperature: int = 107
    og1_temperature: int = 110
    og2_temperature: int = 111
    operating_mode: int = 101
    status_word_1: int = 128
    load_output_word: int = 129
    control_word: int = 0
    capability_word: int = 209
    parameter_word_1: int = 210
    heater_stage_1_power: int = 250
    heater_stage_2_power: int = 251
    tank_heater_power: int = 252
    thermal_power: int = 140
    og1_control_bit: int = 1
    og2_control_bit: int = 3
    dhw_control_bit: int = 2


PROFILE_MAP: dict[ProtocolProfile, RegisterMap] = {
    ProtocolProfile.MIDEA: RegisterMap(),
    ProtocolProfile.KAISAI_OEM: RegisterMap(),
}


class MideaHeatPumpDevice:
    """Protocol mapping layer isolated from Home Assistant entities."""

    def __init__(self, client: MideaModbusClient, options: IntegrationOptions) -> None:
        self._client = client
        self._options = options
        self._registers = PROFILE_MAP[options.protocol_profile]
        self._slow_cache: dict[int, int] = {}
        self._slow_cache_at = 0.0
        self._curve_cache: dict[int, int] = {}
        self._curve_cache_at = float("-inf")
        self._lock = asyncio.Lock()

    async def async_read_state(self) -> DeviceState:
        async with self._lock:
            reads = await self._read_required_registers()

        control_word = reads[self._registers.control_word]
        status_word_1 = reads[self._registers.status_word_1]
        load_output_word = reads[self._registers.load_output_word]

        device_stage_1_power = self._decode_power_setting(reads[self._registers.heater_stage_1_power])
        device_stage_2_power = self._decode_power_setting(reads[self._registers.heater_stage_2_power])
        tank_heater_power = self._decode_power_setting(reads[self._registers.tank_heater_power])

        heater_stage_1_active = bool(load_output_word & (1 << 0))
        heater_stage_2_active = bool(load_output_word & (1 << 1))

        heater_power_kw = self._resolve_heater_power_kw(
            heater_stage_1_active=heater_stage_1_active,
            heater_stage_2_active=heater_stage_2_active,
            device_stage_1_power=device_stage_1_power,
            device_stage_2_power=device_stage_2_power,
        )

        raw_data = {
            "registers": {str(index): value for index, value in sorted(reads.items())},
        }

        return DeviceState(
            compressor_frequency_hz=float(reads[self._registers.compressor_frequency]),
            compressor_target_frequency_hz=float(reads[self._registers.compressor_target_frequency]),
            pmv_opening_percent=float(reads[self._registers.pmv_opening]),
            climate_curve_zone_1=reads[6] & 0x00FF if 6 in reads else None,
            climate_curve_zone_2=(reads[6] >> 8) & 0x00FF if 6 in reads else None,
            climate_curve_enabled_1=bool(reads[5] & (1 << 12)) if 5 in reads else None,
            climate_curve_enabled_2=bool(reads[5] & (1 << 13)) if 5 in reads else None,
            climate_curve_target_1=self._to_signed_temperature(reads[136]) if 136 in reads else None,
            climate_curve_target_2=self._to_signed_temperature(reads[137]) if 137 in reads else None,
            water_inlet_temperature=self._to_signed_temperature(
                reads[self._registers.water_inlet_temperature],
            ),
            heat_exchanger_temperature=self._to_signed_temperature(
                reads[self._registers.heat_exchanger_temperature],
            ),
            outdoor_temperature=self._to_signed_temperature(
                reads[self._registers.outdoor_temperature],
            ),
            og1_temperature=self._to_signed_temperature(
                reads[self._registers.og1_temperature],
            ),
            og2_temperature=self._to_signed_temperature(
                reads[self._registers.og2_temperature],
            ),
            og1_heating_enabled=bool(control_word & (1 << self._registers.og1_control_bit)),
            og2_heating_enabled=bool(control_word & (1 << self._registers.og2_control_bit)),
            dhw_enabled=bool(control_word & (1 << self._registers.dhw_control_bit)),
            defrost_active=bool(status_word_1 & (1 << 1)),
            thermal_power_kw=self._decode_thermal_power_kw(
                reads[self._registers.thermal_power],
            ),
            electrical_power_kw=None,
            heater_stage_1_active=heater_stage_1_active,
            heater_stage_2_active=heater_stage_2_active,
            dhw_function_enabled=bool(reads[self._registers.parameter_word_1] & (1 << 15)),
            heater_power_kw=heater_power_kw,
            device_heater_stage_1_power_kw=device_stage_1_power,
            device_heater_stage_2_power_kw=device_stage_2_power,
            tank_heater_power_kw=tank_heater_power,
            operating_mode=reads[self._registers.operating_mode],
            status_word_1=status_word_1,
            load_output_word=load_output_word,
            control_word=control_word,
            capability_word=reads[self._registers.capability_word],
            parameter_word_1=reads[self._registers.parameter_word_1],
            raw_data=raw_data,
        )

    async def async_set_og1_heating_enabled(self, enabled: bool) -> None:
        await self._write_control_bit(bit=self._registers.og1_control_bit, enabled=enabled)

    async def async_set_og2_heating_enabled(self, enabled: bool) -> None:
        await self._write_control_bit(bit=self._registers.og2_control_bit, enabled=enabled)

    async def async_set_dhw_enabled(self, enabled: bool) -> None:
        await self._write_control_bit(bit=self._registers.dhw_control_bit, enabled=enabled)

    async def _write_control_bit(self, bit: int, enabled: bool) -> None:
        await self._write_masked(0, 1 << bit, (1 << bit) if enabled else 0)

    async def async_set_curve_enabled(self, zone: int, enabled: bool) -> None:
        if zone not in (1, 2):
            raise ValueError("Invalid zone")
        mask = 1 << (11 + zone)
        await self._write_masked(5, mask, mask if enabled else 0)

    async def async_set_curve(self, zone: int, curve: int) -> None:
        if zone not in (1, 2) or curve not in range(1, 10):
            raise ValueError("Invalid zone or curve")
        shift = 8 * (zone - 1)
        await self._write_masked(6, 0xFF << shift, curve << shift)

    async def _write_masked(self, address: int, mask: int, value: int) -> None:
        async with self._lock:
            if address in (5, 6):
                self._curve_cache_at = float("-inf")
            old = (await self._client.read_holding_registers(address, 1))[0]
            new = (old & ~mask) | (value & mask)
            if new != old:
                await self._client.write_single_register(address, new)
            if address in (5, 6):
                actual = (await self._client.read_holding_registers(address, 1))[0]
                if (actual & mask) != (value & mask):
                    raise RuntimeError(f"Register {address} did not confirm requested value")

    async def _read_required_registers(self) -> dict[int, int]:
        fast_groups = (
            (0, 1),
            (100, 1),
            (101, 1),
            (103, 2),
            (106, 2),
            (110, 2),
            (128, 2),
            (132, 1),
            (140, 1),
        )
        slow_groups = (
            (209, 2),
            (250, 3),
        )
        values: dict[int, int] = {}

        for start, count in fast_groups:
            registers = await self._client.read_holding_registers(start, count)
            for offset, value in enumerate(registers):
                values[start + offset] = value
            await asyncio.sleep(0.05)

        if (
            not self._slow_cache
            or (time.monotonic() - self._slow_cache_at) >= SLOW_POLL_INTERVAL_SECONDS
        ):
            slow_values: dict[int, int] = {}
            for start, count in slow_groups:
                registers = await self._client.read_holding_registers(start, count)
                for offset, value in enumerate(registers):
                    slow_values[start + offset] = value
                await asyncio.sleep(0.05)
            self._slow_cache = slow_values
            self._slow_cache_at = time.monotonic()

        if time.monotonic() - self._curve_cache_at >= CURVE_POLL_INTERVAL_SECONDS:
            curve_values: dict[int, int] = {}
            for start, count in ((5, 2), (136, 2)):
                try:
                    registers = await self._client.read_holding_registers(start, count)
                    curve_values.update({start + i: v for i, v in enumerate(registers)})
                except Exception:
                    # Optional registers must not break existing telemetry.
                    pass
                await asyncio.sleep(0.05)
            self._curve_cache = curve_values
            self._curve_cache_at = time.monotonic()
        values.update(self._curve_cache)
        values.update(self._slow_cache)
        return values

    def _resolve_heater_power_kw(
        self,
        *,
        heater_stage_1_active: bool,
        heater_stage_2_active: bool,
        device_stage_1_power: float | None,
        device_stage_2_power: float | None,
    ) -> float:
        if self._options.heater_power_mode is HeaterPowerMode.DEVICE:
            stage_1_power = device_stage_1_power or 0.0
            stage_2_power = device_stage_2_power or 0.0
        elif self._options.heater_power_mode is HeaterPowerMode.CONFIGURED:
            stage_1_power = self._options.heater_stage_1_power_kw
            stage_2_power = self._options.heater_stage_2_power_kw
        else:
            stage_1_power = (
                device_stage_1_power
                if device_stage_1_power not in (None, 0.0)
                else self._options.heater_stage_1_power_kw
            )
            stage_2_power = (
                device_stage_2_power
                if device_stage_2_power not in (None, 0.0)
                else self._options.heater_stage_2_power_kw
            )

        total = 0.0
        if heater_stage_1_active:
            total += stage_1_power
        if heater_stage_2_active:
            total += stage_2_power
        return round(total, 3)

    @staticmethod
    def _to_signed_temperature(value: int) -> float:
        return float(value - 0x10000 if value > 0x7FFF else value)

    @staticmethod
    def _decode_thermal_power_kw(value: int) -> float:
        return round(value * 10.0, 3)

    @staticmethod
    def _decode_power_setting(value: int) -> float | None:
        if value == 0:
            return None
        return round(value / 10.0, 3)
