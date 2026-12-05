"""Pinned digest of docs/prereg/jr5/PREREG_V2.record.json (the v2 draft freeze).

Kept apart from ``jr5_v2`` so the record can hash that module without hashing
its own digest. Every reviewed commit that writes a new v2 record updates this
value and the pin in tests/test_jr5_prereg_v2.py together.
"""

from __future__ import annotations

V2_RECORD_DIGEST = "c52c5e7e4015e999891e62dcf45cd8e61cf732b99ff70509a7ba0017fbb82b3f"
