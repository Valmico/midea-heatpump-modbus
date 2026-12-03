from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .const import HeaterPowerMode, ProtocolProfile


@dataclass(slots=True, frozen=True)
class SerialSettings:
    port: str
    baudrate: int
    bytesize: int
    parity: str
    stopbits: int
    timeout: float


@dataclass(slots=True, frozen=True)
class TcpSettings:
    host: str
    port: int
    timeout: float


@dataclass(slots=True, frozen=True)
class IntegrationOptions:
    name: str
    device_address: int
    scan_interval: int
    timeout: float
    retries: int
    verbose_logging: bool
    protocol_profile: ProtocolProfile
    heater_power_mode: HeaterPowerMode
    heater_stage_1_power_kw: float
    heater_stage_2_power_kw: float
    connection_type: str
    modbus_type: str
    serial: SerialSettings
    tcp: TcpSettings


@dataclass(slots=True)
class DeviceState:
    compressor_frequency_hz: float | None = None
    compressor_target_frequency_hz: float | None = None
    pmv_opening_percent: float | None = None
    water_inlet_temperature: float | None = None
    heat_exchanger_temperature: float | None = None
    climate_curve_zone_1: int | None = None
    climate_curve_zone_2: int | None = None
    climate_curve_enabled_1: bool | None = None
    climate_curve_enabled_2: bool | None = None
    climate_curve_target_1: float | None = None
    climate_curve_target_2: float | None = None
    outdoor_temperature: float | None = None
    og1_temperature: float | None = None
    og2_temperature: float | None = None
    og1_heating_enabled: bool | None = None
    og2_heating_enabled: bool | None = None
    dhw_enabled: bool | None = None
    defrost_active: bool | None = None
    thermal_power_kw: float | None = None
    electrical_power_kw: float | None = None
    heater_stage_1_active: bool | None = None
    heater_stage_2_active: bool | None = None
    dhw_function_enabled: bool | None = None
    heater_power_kw: float | None = None
    device_heater_stage_1_power_kw: float | None = None
    device_heater_stage_2_power_kw: float | None = None
    tank_heater_power_kw: float | None = None
    operating_mode: int | None = None
    status_word_1: int | None = None
    load_output_word: int | None = None
    control_word: int | None = None
    capability_word: int | None = None
    parameter_word_1: int | None = None
    raw_data: dict[str, Any] = field(default_factory=dict)
