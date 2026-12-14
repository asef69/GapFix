"""Guarded practice helper (P1, Day 4). Routes are added only after the core loop works."""

from fastapi import APIRouter

router = APIRouter(tags=["helper"])
