from __future__ import annotations

import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import (
    CONF_BAUDRATE,
    CONF_BYTESIZE,
    CONF_CONNECTION_TYPE,
    CONF_DEVICE_ADDRESS,
    CONF_DEVICE_NAME,
    CONF_HEATER_POWER_MODE,
    CONF_HEATER_STAGE_1_POWER_KW,
    CONF_HEATER_STAGE_2_POWER_KW,
    CONF_HOST,
    CONF_MODBUS_TYPE,
    CONF_PARITY,
    CONF_PORT,
    CONF_PROTOCOL_PROFILE,
    CONF_RETRIES,
    CONF_SCAN_INTERVAL,
    CONF_SERIAL_PORT,
    CONF_STOPBITS,
    CONF_TIMEOUT,
    CONF_VERBOSE_LOGGING,
    ConnectionType,
    DEFAULT_BAUDRATE,
    DEFAULT_BYTESIZE,
    DEFAULT_DEVICE_ADDRESS,
    DEFAULT_HEATER_STAGE_1_POWER_KW,
    DEFAULT_HEATER_STAGE_2_POWER_KW,
    DEFAULT_NAME,
    DEFAULT_PARITY,
    DEFAULT_RETRIES,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_STOPBITS,
    DEFAULT_TCP_PORT,
    DEFAULT_TIMEOUT,
    DOMAIN,
    HeaterPowerMode,
    ModbusType,
    PLATFORMS,
    ProtocolProfile,
)
from .coordinator import MideaDataUpdateCoordinator
from .device import MideaHeatPumpDevice
from .models import IntegrationOptions, SerialSettings, TcpSettings
from .protocol import MideaModbusClient, MideaModbusTcpClient, MideaRtuOverTcpClient
from .transport import Rs485Transport

_LOGGER = logging.getLogger(__name__)


def _get_value(entry: ConfigEntry, key: str, default: Any) -> Any:
    return entry.options.get(key, entry.data.get(key, default))


def _build_options(entry: ConfigEntry) -> IntegrationOptions:
    timeout = float(_get_value(entry, CONF_TIMEOUT, DEFAULT_TIMEOUT))
    serial = SerialSettings(
        port=str(_get_value(entry, CONF_SERIAL_PORT, "/dev/ttyUSB0")),
        baudrate=int(_get_value(entry, CONF_BAUDRATE, DEFAULT_BAUDRATE)),
        bytesize=int(_get_value(entry, CONF_BYTESIZE, DEFAULT_BYTESIZE)),
        parity=str(_get_value(entry, CONF_PARITY, DEFAULT_PARITY)),
        stopbits=int(_get_value(entry, CONF_STOPBITS, DEFAULT_STOPBITS)),
        timeout=timeout,
    )
    return IntegrationOptions(
        name=str(_get_value(entry, CONF_DEVICE_NAME, DEFAULT_NAME)),
        device_address=int(_get_value(entry, CONF_DEVICE_ADDRESS, DEFAULT_DEVICE_ADDRESS)),
        scan_interval=int(_get_value(entry, CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)),
        timeout=timeout,
        retries=int(_get_value(entry, CONF_RETRIES, DEFAULT_RETRIES)),
        verbose_logging=bool(_get_value(entry, CONF_VERBOSE_LOGGING, False)),
        protocol_profile=ProtocolProfile(
            _get_value(entry, CONF_PROTOCOL_PROFILE, ProtocolProfile.MIDEA.value),
        ),
        heater_power_mode=HeaterPowerMode(
            _get_value(entry, CONF_HEATER_POWER_MODE, HeaterPowerMode.AUTO.value),
        ),
        heater_stage_1_power_kw=float(
            _get_value(
                entry,
                CONF_HEATER_STAGE_1_POWER_KW,
                DEFAULT_HEATER_STAGE_1_POWER_KW,
            ),
        ),
        heater_stage_2_power_kw=float(
            _get_value(
                entry,
                CONF_HEATER_STAGE_2_POWER_KW,
                DEFAULT_HEATER_STAGE_2_POWER_KW,
            ),
        ),
        connection_type=str(
            _get_value(entry, CONF_CONNECTION_TYPE, ConnectionType.SERIAL.value),
        ),
        modbus_type=str(
            _get_value(entry, CONF_MODBUS_TYPE, ModbusType.TCP.value),
        ),
        serial=serial,
        tcp=TcpSettings(
            host=str(_get_value(entry, CONF_HOST, "127.0.0.1")),
            port=int(_get_value(entry, CONF_PORT, DEFAULT_TCP_PORT)),
            timeout=timeout,
        ),
    )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    options = _build_options(entry)
    transport: Rs485Transport | None = None
    if options.connection_type == ConnectionType.MODBUS.value:
        if options.modbus_type == ModbusType.RTU_OVER_TCP.value:
            client = MideaRtuOverTcpClient(
                host=options.tcp.host,
                port=options.tcp.port,
                unit_id=options.device_address,
                timeout=options.timeout,
                retries=options.retries,
                verbose_logging=options.verbose_logging,
            )
        else:
            client = MideaModbusTcpClient(
                host=options.tcp.host,
                port=options.tcp.port,
                unit_id=options.device_address,
                timeout=options.timeout,
                retries=options.retries,
                verbose_logging=options.verbose_logging,
            )
    else:
        transport = Rs485Transport(options.serial, options.verbose_logging)
        await transport.open()
        client = MideaModbusClient(
            transport=transport,
            unit_id=options.device_address,
            retries=options.retries,
            verbose_logging=options.verbose_logging,
        )
    device = MideaHeatPumpDevice(client, options)
    coordinator = MideaDataUpdateCoordinator(
        hass,
        config_entry=entry,
        device=device,
        options=options,
    )
    await coordinator.async_refresh()
    if not coordinator.last_update_success:
        _LOGGER.warning(
            "Initial refresh failed for %s; integration will load with unavailable entities "
            "so connection settings can still be edited.",
            options.name,
        )
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "transport": transport,
        "client": client,
        "device": device,
        "coordinator": coordinator,
        "options": options,
    }

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    _LOGGER.info(
        "Loaded %s entry %s with platforms %s (last_update_success=%s)",
        DOMAIN,
        entry.entry_id,
        ",".join(PLATFORMS),
        coordinator.last_update_success,
    )
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if not unload_ok:
        return False
    data = hass.data[DOMAIN].pop(entry.entry_id, None)
    if data is not None:
        await data["coordinator"].async_cancel_curve_refresh()
        transport = data["transport"]
        if transport is not None:
            await transport.close()
        client = data["client"]
        if hasattr(client, "close"):
            await hass.async_add_executor_job(client.close)
    return unload_ok


async def async_reload_entry(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await async_unload_entry(hass, entry)
    await async_setup_entry(hass, entry)
