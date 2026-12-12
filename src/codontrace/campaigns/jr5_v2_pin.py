"""Pinned digest of docs/prereg/jr5/PREREG_V2.record.json (the v2 draft freeze).

Kept apart from ``jr5_v2`` so the record can hash that module without hashing
its own digest. Every reviewed commit that writes a new v2 record updates this
value and the pin in tests/test_jr5_prereg_v2.py together.
"""

from __future__ import annotations

V2_RECORD_DIGEST = "58f7588e03eda29f6ce8cb7fdfdf47ddb6f801ac562e29efdbdbafd3239b0b8b"
