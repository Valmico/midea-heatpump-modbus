from __future__ import annotations

import asyncio
import logging
from dataclasses import asdict

import serial

from .exceptions import TransportNotOpenError
from .models import SerialSettings

_LOGGER = logging.getLogger(__name__)


class Rs485Transport:
    """Thread-safe serial transport for blocking pyserial access."""

    def __init__(self, settings: SerialSettings, verbose_logging: bool = False) -> None:
        self._settings = settings
        self._verbose_logging = verbose_logging
        self._serial: serial.Serial | None = None
        self._lock = asyncio.Lock()

    async def open(self) -> None:
        await asyncio.get_running_loop().run_in_executor(None, self._open_sync)

    def _open_sync(self) -> None:
        if self._serial and self._serial.is_open:
            return
        self._serial = serial.Serial(
            port=self._settings.port,
            baudrate=self._settings.baudrate,
            bytesize=self._settings.bytesize,
            parity=self._settings.parity,
            stopbits=self._settings.stopbits,
            timeout=self._settings.timeout,
            write_timeout=self._settings.timeout,
        )
        if self._verbose_logging:
            _LOGGER.debug("Opened RS485 transport: %s", asdict(self._settings))

    async def close(self) -> None:
        await asyncio.get_running_loop().run_in_executor(None, self._close_sync)

    def _close_sync(self) -> None:
        if self._serial is None:
            return
        if self._serial.is_open:
            self._serial.close()
            if self._verbose_logging:
                _LOGGER.debug("Closed RS485 transport on %s", self._settings.port)
        self._serial = None

    async def exchange(self, request: bytes, expected_response_length: int) -> bytes:
        async with self._lock:
            return await asyncio.get_running_loop().run_in_executor(
                None,
                self._exchange_sync,
                request,
                expected_response_length,
            )

    def _exchange_sync(self, request: bytes, expected_response_length: int) -> bytes:
        if self._serial is None or not self._serial.is_open:
            raise TransportNotOpenError("RS485 transport is not open")

        if self._verbose_logging:
            _LOGGER.debug("TX %s", request.hex(" "))

        self._serial.reset_input_buffer()
        self._serial.write(request)
        self._serial.flush()

        response = self._serial.read(expected_response_length)
        if self._verbose_logging:
            _LOGGER.debug("RX %s", response.hex(" "))
        return response
