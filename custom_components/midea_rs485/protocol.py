from __future__ import annotations

import asyncio
import logging
import socket
import time
from dataclasses import dataclass
from typing import Final

from .exceptions import (
    ModbusCrcError,
    ModbusExceptionResponse,
    ModbusProtocolError,
)
from .transport import Rs485Transport

_LOGGER = logging.getLogger(__name__)

MODBUS_READ_HOLDING_REGISTERS: Final = 0x03
MODBUS_WRITE_SINGLE_REGISTER: Final = 0x06
DEFAULT_TCP_CONNECT_DELAY: Final = 5.0
DEFAULT_TCP_MESSAGE_WAIT: Final = 0.05


def _crc16_modbus(data: bytes) -> int:
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ 0xA001 if crc & 0x0001 else crc >> 1
    return crc & 0xFFFF


def _append_crc(data: bytes) -> bytes:
    crc = _crc16_modbus(data)
    return data + crc.to_bytes(2, byteorder="little")


def _validate_crc(frame: bytes) -> None:
    if len(frame) < 4:
        raise ModbusProtocolError("Modbus RTU frame is too short")
    payload = frame[:-2]
    expected = int.from_bytes(frame[-2:], byteorder="little")
    actual = _crc16_modbus(payload)
    if actual != expected:
        raise ModbusCrcError(
            f"CRC mismatch, expected 0x{expected:04x} got 0x{actual:04x}",
        )


@dataclass(slots=True, frozen=True)
class ProtocolTransaction:
    unit_id: int
    function_code: int
    register: int
    count: int = 0
    value: int = 0


class MideaModbusClient:
    """Minimal Modbus RTU client for documented holding register access."""

    def __init__(
        self,
        transport: Rs485Transport,
        unit_id: int,
        retries: int,
        verbose_logging: bool = False,
    ) -> None:
        self._transport = transport
        self._unit_id = unit_id
        self._retries = retries
        self._verbose_logging = verbose_logging

    async def read_holding_registers(self, register: int, count: int) -> list[int]:
        request = ProtocolTransaction(
            unit_id=self._unit_id,
            function_code=MODBUS_READ_HOLDING_REGISTERS,
            register=register,
            count=count,
        )
        frame = bytes(
            [
                request.unit_id,
                request.function_code,
                (request.register >> 8) & 0xFF,
                request.register & 0xFF,
                (request.count >> 8) & 0xFF,
                request.count & 0xFF,
            ],
        )
        response = await self._request_with_retry(
            _append_crc(frame),
            5 + (count * 2),
            request,
        )
        self._check_response_header(response, request.function_code)
        byte_count = response[2]
        expected_byte_count = count * 2
        if byte_count != expected_byte_count:
            raise ModbusProtocolError(
                f"Unexpected byte count {byte_count}, expected {expected_byte_count}",
            )
        registers: list[int] = []
        payload = response[3:-2]
        for index in range(0, len(payload), 2):
            registers.append(int.from_bytes(payload[index : index + 2], byteorder="big"))
        return registers

    async def write_single_register(self, register: int, value: int) -> int:
        request = ProtocolTransaction(
            unit_id=self._unit_id,
            function_code=MODBUS_WRITE_SINGLE_REGISTER,
            register=register,
            value=value,
        )
        frame = bytes(
            [
                request.unit_id,
                request.function_code,
                (request.register >> 8) & 0xFF,
                request.register & 0xFF,
                (request.value >> 8) & 0xFF,
                request.value & 0xFF,
            ],
        )
        response = await self._request_with_retry(_append_crc(frame), 8, request)
        self._check_response_header(response, request.function_code)
        echoed_register = int.from_bytes(response[2:4], byteorder="big")
        echoed_value = int.from_bytes(response[4:6], byteorder="big")
        if echoed_register != register:
            raise ModbusProtocolError(
                f"Unexpected echoed register {echoed_register}, expected {register}",
            )
        return echoed_value

    async def _request_with_retry(
        self,
        frame: bytes,
        expected_length: int,
        transaction: ProtocolTransaction,
    ) -> bytes:
        last_error: Exception | None = None
        for attempt in range(1, self._retries + 2):
            try:
                response = await self._transport.exchange(frame, expected_length)
                if len(response) != expected_length:
                    raise ModbusProtocolError(
                        f"Received {len(response)} bytes, expected {expected_length}",
                    )
                _validate_crc(response)
                return response
            except Exception as err:  # noqa: BLE001
                last_error = err
                if self._verbose_logging:
                    _LOGGER.debug(
                        "Transaction failed (attempt %s/%s) for unit=%s fn=%s register=%s: %s",
                        attempt,
                        self._retries + 1,
                        transaction.unit_id,
                        transaction.function_code,
                        transaction.register,
                        err,
                    )
                if attempt <= self._retries:
                    await asyncio.sleep(0.2)
        raise ModbusProtocolError(
            f"Modbus transaction failed for register {transaction.register}: {last_error}",
        ) from last_error

    def _check_response_header(self, response: bytes, expected_function_code: int) -> None:
        if response[0] != self._unit_id:
            raise ModbusProtocolError(
                f"Unexpected unit id {response[0]}, expected {self._unit_id}",
            )
        function_code = response[1]
        if function_code == (expected_function_code | 0x80):
            raise ModbusExceptionResponse(f"Device returned Modbus exception code {response[2]}")
        if function_code != expected_function_code:
            raise ModbusProtocolError(
                f"Unexpected function code {function_code}, expected {expected_function_code}",
            )


class MideaModbusTcpClient:
    """Minimal Modbus TCP client for gateways exposing holding registers over IP."""

    def __init__(
        self,
        host: str,
        port: int,
        unit_id: int,
        timeout: float,
        retries: int,
        verbose_logging: bool = False,
    ) -> None:
        self._host = host
        self._port = port
        self._unit_id = unit_id
        self._timeout = timeout
        self._retries = retries
        self._verbose_logging = verbose_logging
        self._lock = asyncio.Lock()
        self._socket: socket.socket | None = None
        self._last_request_at = 0.0
        self._transaction_id = 0
        self._socket: socket.socket | None = None
        self._last_request_at = 0.0

    async def read_holding_registers(self, register: int, count: int) -> list[int]:
        pdu = bytes(
            [
                MODBUS_READ_HOLDING_REGISTERS,
                (register >> 8) & 0xFF,
                register & 0xFF,
                (count >> 8) & 0xFF,
                count & 0xFF,
            ],
        )
        response = await self._request_with_retry(pdu, expected_pdu_length=2 + (count * 2))
        function_code = response[0]
        self._check_response_function(function_code, MODBUS_READ_HOLDING_REGISTERS, response)
        byte_count = response[1]
        if byte_count != count * 2:
            raise ModbusProtocolError(
                f"Unexpected Modbus TCP byte count {byte_count}, expected {count * 2}",
            )
        payload = response[2:]
        return [
            int.from_bytes(payload[index : index + 2], byteorder="big")
            for index in range(0, len(payload), 2)
        ]

    async def write_single_register(self, register: int, value: int) -> int:
        pdu = bytes(
            [
                MODBUS_WRITE_SINGLE_REGISTER,
                (register >> 8) & 0xFF,
                register & 0xFF,
                (value >> 8) & 0xFF,
                value & 0xFF,
            ],
        )
        response = await self._request_with_retry(pdu, expected_pdu_length=5)
        function_code = response[0]
        self._check_response_function(function_code, MODBUS_WRITE_SINGLE_REGISTER, response)
        echoed_register = int.from_bytes(response[1:3], byteorder="big")
        echoed_value = int.from_bytes(response[3:5], byteorder="big")
        if echoed_register != register:
            raise ModbusProtocolError(
                f"Unexpected echoed register {echoed_register}, expected {register}",
            )
        return echoed_value

    async def _request_with_retry(self, pdu: bytes, expected_pdu_length: int) -> bytes:
        last_error: Exception | None = None
        for attempt in range(1, self._retries + 2):
            try:
                async with self._lock:
                    return await asyncio.get_running_loop().run_in_executor(
                        None,
                        self._request_sync,
                        pdu,
                        expected_pdu_length,
                    )
            except Exception as err:  # noqa: BLE001
                last_error = err
                if self._verbose_logging:
                    _LOGGER.debug(
                        "Modbus TCP transaction failed (attempt %s/%s) host=%s port=%s: %s",
                        attempt,
                        self._retries + 1,
                        self._host,
                        self._port,
                        err,
                    )
                if attempt <= self._retries:
                    await asyncio.sleep(0.2)
        raise ModbusProtocolError(f"Modbus TCP transaction failed: {last_error}") from last_error

    def _request_sync(self, pdu: bytes, expected_pdu_length: int) -> bytes:
        self._transaction_id = (self._transaction_id + 1) & 0xFFFF
        mbap = (
            self._transaction_id.to_bytes(2, byteorder="big")
            + b"\x00\x00"
            + (len(pdu) + 1).to_bytes(2, byteorder="big")
            + bytes([self._unit_id])
        )
        frame = mbap + pdu
        if self._verbose_logging:
            _LOGGER.debug("TCP TX %s", frame.hex(" "))

        try:
            sock = self._ensure_socket()
            self._respect_message_wait()
            sock.sendall(frame)
            header = self._recv_exact(sock, 7)
            transaction_id = int.from_bytes(header[0:2], byteorder="big")
            if transaction_id != self._transaction_id:
                raise ModbusProtocolError(
                    f"Unexpected transaction id {transaction_id}, expected {self._transaction_id}",
                )
            protocol_id = int.from_bytes(header[2:4], byteorder="big")
            if protocol_id != 0:
                raise ModbusProtocolError(f"Unexpected protocol id {protocol_id}")
            length = int.from_bytes(header[4:6], byteorder="big")
            unit_id = header[6]
            if unit_id != self._unit_id:
                raise ModbusProtocolError(f"Unexpected unit id {unit_id}, expected {self._unit_id}")
            payload = self._recv_exact(sock, length - 1)
            self._last_request_at = time.monotonic()
        except Exception:
            self.close()
            raise
        if self._verbose_logging:
            _LOGGER.debug("TCP RX %s", (header + payload).hex(" "))
        if len(payload) != expected_pdu_length:
            raise ModbusProtocolError(
                f"Unexpected Modbus TCP payload length {len(payload)}, expected {expected_pdu_length}",
            )
        return payload

    @staticmethod
    def _recv_exact(sock: socket.socket, size: int) -> bytes:
        chunks = bytearray()
        while len(chunks) < size:
            data = sock.recv(size - len(chunks))
            if not data:
                raise ModbusProtocolError("Connection closed before full response was received")
            chunks.extend(data)
        return bytes(chunks)

    def _ensure_socket(self) -> socket.socket:
        if self._socket is not None:
            self._socket.settimeout(self._timeout)
            return self._socket
        self._socket = socket.create_connection((self._host, self._port), timeout=self._timeout)
        self._socket.settimeout(self._timeout)
        time.sleep(DEFAULT_TCP_CONNECT_DELAY)
        return self._socket

    def _respect_message_wait(self) -> None:
        elapsed = time.monotonic() - self._last_request_at
        if elapsed < DEFAULT_TCP_MESSAGE_WAIT:
            time.sleep(DEFAULT_TCP_MESSAGE_WAIT - elapsed)

    def close(self) -> None:
        if self._socket is not None:
            try:
                self._socket.close()
            finally:
                self._socket = None

    @staticmethod
    def _check_response_function(
        function_code: int,
        expected_function_code: int,
        response: bytes,
    ) -> None:
        if function_code == (expected_function_code | 0x80):
            raise ModbusExceptionResponse(f"Device returned Modbus exception code {response[1]}")
        if function_code != expected_function_code:
            raise ModbusProtocolError(
                f"Unexpected function code {function_code}, expected {expected_function_code}",
            )


class MideaRtuOverTcpClient:
    """Modbus RTU frames transported over a plain TCP socket without MBAP."""

    def __init__(
        self,
        host: str,
        port: int,
        unit_id: int,
        timeout: float,
        retries: int,
        verbose_logging: bool = False,
    ) -> None:
        self._host = host
        self._port = port
        self._unit_id = unit_id
        self._timeout = timeout
        self._retries = retries
        self._verbose_logging = verbose_logging
        self._lock = asyncio.Lock()

    async def read_holding_registers(self, register: int, count: int) -> list[int]:
        frame = bytes(
            [
                self._unit_id,
                MODBUS_READ_HOLDING_REGISTERS,
                (register >> 8) & 0xFF,
                register & 0xFF,
                (count >> 8) & 0xFF,
                count & 0xFF,
            ],
        )
        response = await self._request_with_retry(
            _append_crc(frame),
            expected_length=5 + (count * 2),
        )
        if response[1] == (MODBUS_READ_HOLDING_REGISTERS | 0x80):
            raise ModbusExceptionResponse(f"Device returned Modbus exception code {response[2]}")
        if response[0] != self._unit_id or response[1] != MODBUS_READ_HOLDING_REGISTERS:
            raise ModbusProtocolError("Unexpected RTU-over-TCP response header")
        byte_count = response[2]
        if byte_count != count * 2:
            raise ModbusProtocolError(
                f"Unexpected RTU-over-TCP byte count {byte_count}, expected {count * 2}",
            )
        payload = response[3:-2]
        return [
            int.from_bytes(payload[index : index + 2], byteorder="big")
            for index in range(0, len(payload), 2)
        ]

    async def write_single_register(self, register: int, value: int) -> int:
        frame = bytes(
            [
                self._unit_id,
                MODBUS_WRITE_SINGLE_REGISTER,
                (register >> 8) & 0xFF,
                register & 0xFF,
                (value >> 8) & 0xFF,
                value & 0xFF,
            ],
        )
        response = await self._request_with_retry(_append_crc(frame), expected_length=8)
        if response[1] == (MODBUS_WRITE_SINGLE_REGISTER | 0x80):
            raise ModbusExceptionResponse(f"Device returned Modbus exception code {response[2]}")
        if response[0] != self._unit_id or response[1] != MODBUS_WRITE_SINGLE_REGISTER:
            raise ModbusProtocolError("Unexpected RTU-over-TCP response header")
        echoed_register = int.from_bytes(response[2:4], byteorder="big")
        echoed_value = int.from_bytes(response[4:6], byteorder="big")
        if echoed_register != register:
            raise ModbusProtocolError(
                f"Unexpected echoed register {echoed_register}, expected {register}",
            )
        return echoed_value

    async def _request_with_retry(self, frame: bytes, expected_length: int) -> bytes:
        last_error: Exception | None = None
        for attempt in range(1, self._retries + 2):
            try:
                async with self._lock:
                    response = await asyncio.get_running_loop().run_in_executor(
                        None,
                        self._request_sync,
                        frame,
                        expected_length,
                    )
                _validate_crc(response)
                return response
            except Exception as err:  # noqa: BLE001
                last_error = err
                if self._verbose_logging:
                    _LOGGER.debug(
                        "RTU-over-TCP transaction failed (attempt %s/%s) host=%s port=%s: %s",
                        attempt,
                        self._retries + 1,
                        self._host,
                        self._port,
                        err,
                    )
                if attempt <= self._retries:
                    await asyncio.sleep(0.2)
        raise ModbusProtocolError(f"RTU-over-TCP transaction failed: {last_error}") from last_error

    def _request_sync(self, frame: bytes, expected_length: int) -> bytes:
        if self._verbose_logging:
            _LOGGER.debug("RTU/TCP TX %s", frame.hex(" "))
        try:
            sock = self._ensure_socket()
            self._respect_message_wait()
            sock.sendall(frame)
            response = self._recv_exact(sock, expected_length)
            self._last_request_at = time.monotonic()
        except Exception:
            self.close()
            raise
        if self._verbose_logging:
            _LOGGER.debug("RTU/TCP RX %s", response.hex(" "))
        if len(response) != expected_length:
            raise ModbusProtocolError(
                f"Unexpected RTU-over-TCP payload length {len(response)}, expected {expected_length}",
            )
        return response

    @staticmethod
    def _recv_exact(sock: socket.socket, size: int) -> bytes:
        chunks = bytearray()
        while len(chunks) < size:
            data = sock.recv(size - len(chunks))
            if not data:
                raise ModbusProtocolError("Connection closed before full response was received")
            chunks.extend(data)
        return bytes(chunks)

    def _ensure_socket(self) -> socket.socket:
        if self._socket is not None:
            self._socket.settimeout(self._timeout)
            return self._socket
        self._socket = socket.create_connection((self._host, self._port), timeout=self._timeout)
        self._socket.settimeout(self._timeout)
        time.sleep(DEFAULT_TCP_CONNECT_DELAY)
        return self._socket

    def _respect_message_wait(self) -> None:
        elapsed = time.monotonic() - self._last_request_at
        if elapsed < DEFAULT_TCP_MESSAGE_WAIT:
            time.sleep(DEFAULT_TCP_MESSAGE_WAIT - elapsed)

    def close(self) -> None:
        if self._socket is not None:
            try:
                self._socket.close()
            finally:
                self._socket = None
