"""Umumiy schema'lar: sahifalash va oddiy javoblar."""

from math import ceil
from typing import Generic, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class Message(BaseModel):
    """Oddiy matnli javob."""

    detail: str = Field(examples=["Muvaffaqiyatli bajarildi"])


class PageOut(BaseModel, Generic[T]):
    """Sahifalangan ro'yxat javobi."""

    items: list[T]
    total: int = Field(description="Filtrga mos keluvchi jami yozuvlar soni")
    page: int
    page_size: int
    pages: int = Field(description="Jami sahifalar soni")

    @classmethod
    def create(cls, items: list[T], total: int, page: int, page_size: int) -> "PageOut[T]":
        return cls(
            items=items,
            total=total,
            page=page,
            page_size=page_size,
            pages=ceil(total / page_size) if page_size else 0,
        )
