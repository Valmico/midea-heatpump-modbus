from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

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
    ProtocolProfile,
    SERIAL_PARITY_OPTIONS,
)


def _base_common_schema(defaults: dict[str, Any]) -> dict:
    return {
        vol.Required(
            CONF_DEVICE_NAME,
            default=defaults.get(CONF_DEVICE_NAME, DEFAULT_NAME),
        ): selector.TextSelector(),
        vol.Required(
            CONF_DEVICE_ADDRESS,
            default=defaults.get(CONF_DEVICE_ADDRESS, DEFAULT_DEVICE_ADDRESS),
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(min=1, max=247, mode=selector.NumberSelectorMode.BOX),
        ),
        vol.Required(
            CONF_SCAN_INTERVAL,
            default=defaults.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(min=30, max=300, mode=selector.NumberSelectorMode.BOX),
        ),
        vol.Required(
            CONF_TIMEOUT,
            default=defaults.get(CONF_TIMEOUT, DEFAULT_TIMEOUT),
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(min=0.2, max=10, step=0.1, mode=selector.NumberSelectorMode.BOX),
        ),
        vol.Required(
            CONF_RETRIES,
            default=defaults.get(CONF_RETRIES, DEFAULT_RETRIES),
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(min=0, max=10, mode=selector.NumberSelectorMode.BOX),
        ),
        vol.Required(
            CONF_HEATER_POWER_MODE,
            default=defaults.get(CONF_HEATER_POWER_MODE, HeaterPowerMode.AUTO.value),
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[mode.value for mode in HeaterPowerMode],
                mode=selector.SelectSelectorMode.DROPDOWN,
            ),
        ),
        vol.Required(
            CONF_HEATER_STAGE_1_POWER_KW,
            default=defaults.get(
                CONF_HEATER_STAGE_1_POWER_KW,
                DEFAULT_HEATER_STAGE_1_POWER_KW,
            ),
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(min=0, max=30, step=0.1, mode=selector.NumberSelectorMode.BOX),
        ),
        vol.Required(
            CONF_HEATER_STAGE_2_POWER_KW,
            default=defaults.get(
                CONF_HEATER_STAGE_2_POWER_KW,
                DEFAULT_HEATER_STAGE_2_POWER_KW,
            ),
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(min=0, max=30, step=0.1, mode=selector.NumberSelectorMode.BOX),
        ),
        vol.Required(
            CONF_PROTOCOL_PROFILE,
            default=defaults.get(CONF_PROTOCOL_PROFILE, ProtocolProfile.MIDEA.value),
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[profile.value for profile in ProtocolProfile],
                mode=selector.SelectSelectorMode.DROPDOWN,
            ),
        ),
        vol.Required(
            CONF_VERBOSE_LOGGING,
            default=defaults.get(CONF_VERBOSE_LOGGING, False),
        ): selector.BooleanSelector(),
    }


def _connection_schema(defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_CONNECTION_TYPE,
                default=defaults.get(CONF_CONNECTION_TYPE, ConnectionType.SERIAL.value),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[mode.value for mode in ConnectionType],
                    mode=selector.SelectSelectorMode.DROPDOWN,
                ),
            ),
        },
    )


def _modbus_type_schema(defaults: dict[str, Any]) -> vol.Schema:
    return vol.Schema(
        {
            vol.Required(
                CONF_MODBUS_TYPE,
                default=defaults.get(CONF_MODBUS_TYPE, ModbusType.TCP.value),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[mode.value for mode in ModbusType],
                    mode=selector.SelectSelectorMode.DROPDOWN,
                ),
            ),
        },
    )


def _serial_schema(defaults: dict[str, Any]) -> vol.Schema:
    schema = {
        vol.Required(
            CONF_SERIAL_PORT,
            default=defaults.get(CONF_SERIAL_PORT, "/dev/ttyUSB0"),
        ): selector.TextSelector(),
        vol.Required(
            CONF_BAUDRATE,
            default=defaults.get(CONF_BAUDRATE, DEFAULT_BAUDRATE),
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(min=1200, max=115200, mode=selector.NumberSelectorMode.BOX),
        ),
        vol.Required(
            CONF_BYTESIZE,
            default=defaults.get(CONF_BYTESIZE, DEFAULT_BYTESIZE),
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(min=7, max=8, mode=selector.NumberSelectorMode.BOX),
        ),
        vol.Required(
            CONF_PARITY,
            default=defaults.get(CONF_PARITY, DEFAULT_PARITY),
        ): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=list(SERIAL_PARITY_OPTIONS),
                mode=selector.SelectSelectorMode.DROPDOWN,
            ),
        ),
        vol.Required(
            CONF_STOPBITS,
            default=defaults.get(CONF_STOPBITS, DEFAULT_STOPBITS),
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(min=1, max=2, mode=selector.NumberSelectorMode.BOX),
        ),
    }
    schema.update(_base_common_schema(defaults))
    return vol.Schema(schema)


def _modbus_schema(defaults: dict[str, Any]) -> vol.Schema:
    schema = {
        vol.Required(
            CONF_HOST,
            default=defaults.get(CONF_HOST, "127.0.0.1"),
        ): selector.TextSelector(),
        vol.Required(
            CONF_PORT,
            default=defaults.get(CONF_PORT, DEFAULT_TCP_PORT),
        ): selector.NumberSelector(
            selector.NumberSelectorConfig(min=1, max=65535, mode=selector.NumberSelectorMode.BOX),
        ),
    }
    schema.update(_base_common_schema(defaults))
    return vol.Schema(schema)


class MideaRs485ConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._config: dict[str, Any] = {}

    async def async_step_user(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            self._config.update(user_input)
            if user_input[CONF_CONNECTION_TYPE] == ConnectionType.MODBUS.value:
                return await self.async_step_modbus_type()
            return await self.async_step_serial()
        return self.async_show_form(
            step_id="user",
            data_schema=_connection_schema(self._config),
        )

    async def async_step_modbus_type(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            self._config.update(user_input)
            return await self.async_step_modbus()
        return self.async_show_form(
            step_id="modbus_type",
            data_schema=_modbus_type_schema(self._config),
        )

    async def async_step_serial(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            self._config.update(user_input)
            return await self._async_finish_flow()
        return self.async_show_form(
            step_id="serial",
            data_schema=_serial_schema(self._config),
        )

    async def async_step_modbus(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            self._config.update(user_input)
            return await self._async_finish_flow()
        return self.async_show_form(
            step_id="modbus",
            data_schema=_modbus_schema(self._config),
        )

    async def _async_finish_flow(self):
        if self._config[CONF_CONNECTION_TYPE] == ConnectionType.MODBUS.value:
            unique_id = (
                f"{self._config[CONF_MODBUS_TYPE]}::{self._config[CONF_HOST]}::"
                f"{self._config[CONF_PORT]}::{self._config[CONF_DEVICE_ADDRESS]}"
            )
        else:
            unique_id = (
                f"serial::{self._config[CONF_SERIAL_PORT]}::"
                f"{self._config[CONF_DEVICE_ADDRESS]}"
            )
        await self.async_set_unique_id(unique_id)
        self._abort_if_unique_id_configured()
        return self.async_create_entry(
            title=self._config[CONF_DEVICE_NAME],
            data=self._config,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return MideaRs485OptionsFlow(config_entry)


class MideaRs485OptionsFlow(config_entries.OptionsFlow):
    def __init__(self, config_entry) -> None:
        self.config_entry = config_entry
        self._config: dict[str, Any] = dict(config_entry.data) | dict(config_entry.options)

    async def async_step_init(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            self._config.update(user_input)
            if user_input[CONF_CONNECTION_TYPE] == ConnectionType.MODBUS.value:
                return await self.async_step_modbus_type()
            return await self.async_step_serial()
        return self.async_show_form(
            step_id="init",
            data_schema=_connection_schema(self._config),
        )

    async def async_step_modbus_type(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            self._config.update(user_input)
            return await self.async_step_modbus()
        return self.async_show_form(
            step_id="modbus_type",
            data_schema=_modbus_type_schema(self._config),
        )

    async def async_step_serial(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            self._config.update(user_input)
            return self.async_create_entry(title="", data=self._config)
        return self.async_show_form(
            step_id="serial",
            data_schema=_serial_schema(self._config),
        )

    async def async_step_modbus(self, user_input: dict[str, Any] | None = None):
        if user_input is not None:
            self._config.update(user_input)
            return self.async_create_entry(title="", data=self._config)
        return self.async_show_form(
            step_id="modbus",
            data_schema=_modbus_schema(self._config),
        )
