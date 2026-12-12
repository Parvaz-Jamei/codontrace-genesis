"""Pinned digest of docs/prereg/jr5/PREREG_V2.record.json (the v2 draft freeze).

Kept apart from ``jr5_v2`` so the record can hash that module without hashing
its own digest. Every reviewed commit that writes a new v2 record updates this
value and the pin in tests/test_jr5_prereg_v2.py together.
"""

from __future__ import annotations

V2_RECORD_DIGEST = "127dcb25158dad3b8e6b9a2522c7558aed2fa4d657778e09edf59de94082ec47"
