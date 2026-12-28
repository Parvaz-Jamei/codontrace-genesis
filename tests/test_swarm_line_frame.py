"""Unit and parity tests for CRC-16/CCITT-FALSE line framing."""

from __future__ import annotations

import pytest

from codontrace.swarm.transport.line_frame import (
    crc16_ccitt_false,
    format_line_frame,
    parse_line_frame,
)


def _reference_lineframe_h_crc16(data: bytes) -> int:
    """Bit-for-bit Python mirror of ``cts::crc16CcittFalse`` in LineFrame.h."""
    crc = 0xFFFF
    for byte in data:
        crc = (crc ^ (byte << 8)) & 0xFFFF
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def test_crc16_ccitt_false_standard_vectors() -> None:
    # CRC RevEng catalogue check value for CRC-16/IBM-3740 (alias CRC-16/CCITT-FALSE).
    assert crc16_ccitt_false(b"123456789") == 0x29B1
    assert crc16_ccitt_false(b"") == 0xFFFF
    assert crc16_ccitt_false(b"\x00") == _reference_lineframe_h_crc16(b"\x00")


@pytest.mark.parametrize(
    "payload",
    [
        "HELLO",
        "RESET",
        "FRAME CRC16",
        "STEP 1001 42 15230 1 0",
        '{"ok":true,"cmd":"STEP","guard_fault":"none","guard_latched":false,"crc_errors":0}',
        "sensor:alpha=1.25",
    ],
)
def test_line_frame_roundtrip_and_lineframe_h_parity(payload: str) -> None:
    expected_crc = _reference_lineframe_h_crc16(payload.encode("utf-8"))
    framed = format_line_frame(payload)
    assert framed == f"{payload}*{expected_crc:04X}\n"
    assert parse_line_frame(framed) == payload
    assert parse_line_frame(framed.removesuffix("\n")) == payload


def test_line_frame_rejects_empty_payload() -> None:
    with pytest.raises(ValueError, match="empty"):
        format_line_frame("")
    for empty_frame in ("", "\n", "*FFFF\n", "*FFFF", "*1234\n"):
        with pytest.raises(ValueError):
            parse_line_frame(empty_frame)


@pytest.mark.parametrize(
    "bad_frame",
    [
        '{"ok":true}',  # missing '*' delimiter
        '{"ok":true}*123\n',  # truncated CRC
        '{"ok":true}*12345\n',  # overlong CRC
        '{"ok":true}*zzzz\n',  # non-hex CRC
        '{"ok":true}**1234\n',  # duplicate '*'
        'a*b*1234\n',  # extra '*' inside payload
        '{"ok":true}*1234\r\n',  # trailing CRLF rejected
        '{"ok":true}\r*1234\n',  # embedded CR rejected
        '{"ok":true}\x00*1234\n',  # embedded NUL rejected
        '{"ok":true}\n*1234\n',  # embedded LF rejected
        '{"ok":true}*1234\n\n',  # trailing double LF rejected
    ],
)
def test_parse_line_frame_rejects_malformed(bad_frame: str) -> None:
    with pytest.raises(ValueError):
        parse_line_frame(bad_frame)


def test_line_frame_rejects_bad_crc_and_lowercase_hex() -> None:
    framed = format_line_frame('{"ok":true,"cmd":"STEP","u_cmd":15.0000}')
    payload_flipped = bytearray(framed.encode("utf-8"))
    idx = payload_flipped.index(b"15.0000") + 1
    payload_flipped[idx] ^= 0x01
    with pytest.raises(ValueError, match="bad_crc"):
        parse_line_frame(payload_flipped.decode("utf-8"))

    crc_flipped = bytearray(framed.encode("utf-8"))
    crc_flipped[-2] = ord("0") if crc_flipped[-2] != ord("0") else ord("1")
    with pytest.raises(ValueError, match="bad_crc"):
        parse_line_frame(crc_flipped.decode("utf-8"))

    # Guarantee a payload whose CRC contains an alpha hex nibble (A-F).
    for i in range(200):
        cand = format_line_frame(f"probe_{i}")
        body, crc_hex = cand.removesuffix("\n").split("*")
        if any(ch.isalpha() for ch in crc_hex):
            with pytest.raises(ValueError, match="uppercase"):
                parse_line_frame(f"{body}*{crc_hex.lower()}\n")
            return
    pytest.fail("Could not find payload with alpha CRC hex digit")


@pytest.mark.parametrize("bad_payload", ["a*b", "a\rb", "a\nb", "a\x00b", "\r", "\n", "\x00", "*"])
def test_format_line_frame_rejects_reserved_and_control_chars(bad_payload: str) -> None:
    with pytest.raises(ValueError, match="invalid_char"):
        format_line_frame(bad_payload)
