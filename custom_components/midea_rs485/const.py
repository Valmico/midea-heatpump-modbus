from __future__ import annotations

from datetime import timedelta
from enum import StrEnum
from typing import Final

DOMAIN: Final = "midea_rs485"
PLATFORMS: Final = ("sensor", "binary_sensor", "switch", "select", "climate")

DEFAULT_NAME: Final = "Midea Heat Pump"
DEFAULT_DEVICE_ADDRESS: Final = 1
DEFAULT_SCAN_INTERVAL: Final = 30
DEFAULT_TIMEOUT: Final = 1.5
DEFAULT_RETRIES: Final = 3
DEFAULT_BAUDRATE: Final = 9600
DEFAULT_BYTESIZE: Final = 8
DEFAULT_PARITY: Final = "N"
DEFAULT_STOPBITS: Final = 1
DEFAULT_HEATER_STAGE_1_POWER_KW: Final = 0.0
DEFAULT_HEATER_STAGE_2_POWER_KW: Final = 0.0
SLOW_POLL_INTERVAL_SECONDS: Final = 120

DEFAULT_UPDATE_INTERVAL = timedelta(seconds=DEFAULT_SCAN_INTERVAL)

CONF_DEVICE_NAME: Final = "device_name"
CONF_SERIAL_PORT: Final = "serial_port"
CONF_BAUDRATE: Final = "baudrate"
CONF_BYTESIZE: Final = "bytesize"
CONF_PARITY: Final = "parity"
CONF_STOPBITS: Final = "stopbits"
CONF_DEVICE_ADDRESS: Final = "device_address"
CONF_SCAN_INTERVAL: Final = "scan_interval"
CONF_TIMEOUT: Final = "timeout"
CONF_RETRIES: Final = "retries"
CONF_HEATER_STAGE_1_POWER_KW: Final = "heater_stage_1_power_kw"
CONF_HEATER_STAGE_2_POWER_KW: Final = "heater_stage_2_power_kw"
CONF_HEATER_POWER_MODE: Final = "heater_power_mode"
CONF_VERBOSE_LOGGING: Final = "verbose_logging"
CONF_PROTOCOL_PROFILE: Final = "protocol_profile"
CONF_CONNECTION_TYPE: Final = "connection_type"
CONF_MODBUS_TYPE: Final = "modbus_type"
CONF_HOST: Final = "host"
CONF_PORT: Final = "port"

DEFAULT_TCP_PORT: Final = 502


class ProtocolProfile(StrEnum):
    MIDEA = "midea"
    KAISAI_OEM = "kaisai_oem"


class HeaterPowerMode(StrEnum):
    AUTO = "auto"
    DEVICE = "device"
    CONFIGURED = "configured"


class ConnectionType(StrEnum):
    SERIAL = "serial"
    MODBUS = "modbus"


class ModbusType(StrEnum):
    TCP = "modbus_tcp"
    RTU_OVER_TCP = "rtu_over_tcp"


SERIAL_PARITY_OPTIONS: Final[tuple[str, ...]] = ("N", "E", "O")
SERIAL_STOPBIT_OPTIONS: Final[tuple[int, ...]] = (1, 2)

REGISTER_CONTROL_FLAGS: Final = 0
REGISTER_MODE_FLAGS: Final = 1
REGISTER_FUNCTION_FLAGS: Final = 5
REGISTER_RUNTIME_BASE: Final = 100
REGISTER_RUNTIME_COUNT: Final = 47
REGISTER_PARAMETERS_BASE: Final = 209
REGISTER_PARAMETERS_COUNT: Final = 44

CURVE_POLL_INTERVAL_SECONDS: Final = 300
