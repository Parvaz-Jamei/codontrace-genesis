"""Pure-Python CRC-16/CCITT-FALSE line framing for serial/stream transports.

Author: parvaz-jamie
License note: Adapted from the author's MIT-licensed C++ reference
``CodonTraceSwarm/src/cts/LineFrame.h`` (Copyright (c) 2026 Parvaz Jamei) and
contributed by the same author into ``codontrace-genesis`` under
``AGPL-3.0-or-later``.

Standard algorithm specification (CRC RevEng catalogue alias
``CRC-16/IBM-3740`` / ``CRC-16/CCITT-FALSE`` / ``CRC-16/AUTOSAR``):

* width = 16
* poly = ``0x1021``
* init = ``0xFFFF``
* refin = False, refout = False
* xorout = ``0x0000``
* check (``b"123456789"``) = ``0x29B1``
* residue = ``0x0000``

Wire format: ``<payload>*<XXXX>\\n``, where ``<XXXX>`` is the 4-digit uppercase
hexadecimal CRC-16/CCITT-FALSE of the UTF-8 encoded payload bytes.

Fail-closed policy: unlike ``cts::LineFrameDecoder`` (which permits zero-length
payloads as ``*FFFF\\n``), ``format_line_frame`` and ``parse_line_frame`` reject
empty payloads with ``ValueError``.
"""

from __future__ import annotations

__all__ = ["crc16_ccitt_false", "format_line_frame", "parse_line_frame"]

_POLY = 0x1021
_INIT = 0xFFFF
_UPPER_HEX = frozenset("0123456789ABCDEF")
_FORBIDDEN_PAYLOAD_CHARS = ("\x00", "\r", "\n", "*")


def crc16_ccitt_false(data: bytes) -> int:
    """Compute CRC-16/CCITT-FALSE (poly 0x1021, init 0xFFFF, no reflect, xorout 0x0000)."""
    crc = _INIT
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ _POLY) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def format_line_frame(payload: str) -> str:
    """Format a non-empty payload as ``<payload>*<XXXX>\\n`` matching ``cts::formatLineFrame``."""
    if not payload:
        raise ValueError("bad_frame: payload must not be empty")
    for bad in _FORBIDDEN_PAYLOAD_CHARS:
        if bad in payload:
            raise ValueError(f"invalid_char: payload must not contain {bad!r}")
    crc = crc16_ccitt_false(payload.encode("utf-8"))
    return f"{payload}*{crc:04X}\n"


def parse_line_frame(raw_line: str) -> str:
    """Strictly verify and unwrap ``<payload>*<XXXX>[\\n]`` matching ``cts::LineFrameDecoder``."""
    if "\x00" in raw_line or "\r" in raw_line:
        raise ValueError("invalid_char: frame must not contain NUL or CR")
    line = raw_line.removesuffix("\n")
    if "\n" in line:
        raise ValueError("bad_frame: embedded LF inside frame")
    star = line.find("*")
    if star < 0:
        raise ValueError("bad_frame: missing '*' CRC delimiter")
    if line.find("*", star + 1) >= 0:
        raise ValueError("bad_frame: multiple '*' delimiters")
    payload = line[:star]
    crc_hex = line[star + 1 :]
    if len(crc_hex) != 4:
        raise ValueError("bad_frame: CRC must be exactly 4 uppercase hex digits")
    if any(ch not in _UPPER_HEX for ch in crc_hex):
        raise ValueError("bad_frame: CRC must use uppercase hex digits [0-9A-F]")
    if not payload:
        raise ValueError("bad_frame: payload must not be empty")
    expected = int(crc_hex, 16)
    actual = crc16_ccitt_false(payload.encode("utf-8"))
    if actual != expected:
        raise ValueError(f"bad_crc: expected {expected:04X}, computed {actual:04X}")
    return payload
