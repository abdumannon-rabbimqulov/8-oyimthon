"""Umumiy ustun turlari."""

from sqlalchemy import JSON
from sqlalchemy.dialects.postgresql import JSONB

# PostgreSQL da JSONB (indekslash va `@>` operatori uchun),
# boshqa dialektlarda (testdagi SQLite) oddiy JSON.
JSONList = JSON().with_variant(JSONB, "postgresql")
