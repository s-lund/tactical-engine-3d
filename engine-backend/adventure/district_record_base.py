"""Unchanged shared record base and Roll, separate from State's typed children.

The State6 botanical records reuse this exact Roll through district_state's
re-export. This prevents an import cycle; it adds no rules or durable fields.
"""
from pydantic import ConfigDict

from fast_copy import FastCopyModel


class Model(FastCopyModel):
    model_config = ConfigDict(extra="forbid")


class Roll(Model):
    hero: str
    d20: int
    total: int
    success: bool
