from __future__ import annotations


class MideaRs485Error(Exception):
    """Base exception for the integration."""


class TransportNotOpenError(MideaRs485Error):
    """Raised when serial transport is used before opening."""


class ModbusCrcError(MideaRs485Error):
    """Raised when a Modbus RTU frame has an invalid CRC."""


class ModbusProtocolError(MideaRs485Error):
    """Raised when a device responds with an unexpected frame."""


class ModbusExceptionResponse(MideaRs485Error):
    """Raised when a Modbus exception response is returned."""


class UnsupportedProfileError(MideaRs485Error):
    """Raised when profile-specific mapping is not available."""
