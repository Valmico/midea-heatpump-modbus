import asyncio
import inspect
import logging
from datetime import timedelta
from time import monotonic
from pymodbus.client import AsyncModbusTcpClient
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from .const import DOMAIN, REGISTERS

PLATFORMS = ["sensor", "binary_sensor"]
_LOGGER = logging.getLogger(__name__)

async def async_setup_entry(hass, entry):
    client = AsyncModbusTcpClient(entry.data["host"], port=entry.data["port"], timeout=3)
    # Use the pymodbus version installed by Home Assistant's Modbus integration.
    parameters = inspect.signature(client.read_holding_registers).parameters
    slave_arg = "device_id" if "device_id" in parameters else "slave"
    rated = {}
    rated_at = -3600

    async def update():
        nonlocal rated_at
        try:
            if not client.connected:
                if not await client.connect():
                    raise ConnectionError("Modbus gateway unavailable")
                await asyncio.sleep(5)
            data = {}
            refresh_rated = monotonic() - rated_at >= 3600 or not rated
            for address, name, unit, signed, scale, device_class in REGISTERS:
                if address in (250, 251) and not refresh_rated:
                    data[address] = rated[address]
                    continue
                response = await client.read_holding_registers(
                    address, count=1, **{slave_arg: 1})
                await asyncio.sleep(0.05)
                if response.isError():
                    raise UpdateFailed(f"Modbus error at register {address}: {response}")
                value = response.registers[0]
                if signed and value >= 32768:
                    value -= 65536
                data[address] = round(value * scale, 3)
            if refresh_rated:
                rated.update({250: data[250], 251: data[251]})
                rated_at = monotonic()
            return data
        except Exception as err:
            raise UpdateFailed(str(err)) from err

    coordinator = DataUpdateCoordinator(
        hass, _LOGGER, name=DOMAIN, update_method=update,
        update_interval=timedelta(seconds=30))
    try:
        await coordinator.async_config_entry_first_refresh()
    except Exception:
        client.close()
        raise
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = (coordinator, client)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True

async def async_unload_entry(hass, entry):
    if not await hass.config_entries.async_unload_platforms(entry, PLATFORMS):
        return False
    _, client = hass.data[DOMAIN].pop(entry.entry_id)
    client.close()
    return True

def device_info(entry):
    return {"identifiers": {(DOMAIN, f"{entry.data['host']}:{entry.data['port']}:1")},
            "manufacturer": "Midea", "model": "Heatpump (Modbus)", "name": "Midea Heatpump"}

