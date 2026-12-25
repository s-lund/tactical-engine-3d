"""Worker-scoped immutable campaign storage seeds with per-case isolation.

Builds the opening candidate state once per worker process into a frozen,
primitive-only seed, then materializes a brand-new State, Snapshot, UUID
identities, and independent RNG state on every factory call. Never shares
mutable sessions/records across tests and never collapses all five imported
candidate runs into a single cached fixture.
"""
from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import hashlib
import random
from uuid import uuid4

from adventure import district_state as d
from adventure.campaign_state import CampaignRecord, PackagePin, RandomState, Snapshot
from test_district import opening


@dataclass(frozen=True, slots=True)
class OpeningStorageSeed:
    """Deeply immutable snapshot template captured once per worker process."""

    run: int
    seed: int
    package_id: str
    revision: int
    state_json: str
    state_sha256: str
    rng_version: int
    rng_words: tuple[int, ...]
    rng_gaussian: float | None


_TEMPLATE_INSTANCE_ID = "00000000-0000-0000-0000-000000000000"


@lru_cache(maxsize=1)
def _cached_opening_storage_seed(run: int, seed: int) -> OpeningStorageSeed:
    session = opening(run, seed=seed)
    state = session.state.model_copy(deep=True)
    state.instance_id = _TEMPLATE_INSTANCE_ID
    state_json = state.model_dump_json()
    state_sha256 = hashlib.sha256(state_json.encode("utf-8")).hexdigest()
    version, words, gaussian = session.rng_state()
    return OpeningStorageSeed(
        run=run,
        seed=seed,
        package_id=state.package_id,
        revision=state.revision,
        state_json=state_json,
        state_sha256=state_sha256,
        rng_version=version,
        rng_words=tuple(words),
        rng_gaussian=gaussian,
    )


def opening_storage_seed(*, run: int = 1, seed: int = 10) -> OpeningStorageSeed:
    """Build and cache one immutable opening storage seed per worker process.

    Uses ``maxsize=1`` on canonical ``(run, seed)`` keys so distinct imported
    candidate runs (``run=1..5``) are never bundled together as one shared
    cache, and retains only immutable primitives (JSON string + RNG tuple)
    while discarding the temporary session.
    """
    return _cached_opening_storage_seed(run, seed)


opening_storage_seed.cache_info = _cached_opening_storage_seed.cache_info  # type: ignore[attr-defined]
opening_storage_seed.cache_clear = _cached_opening_storage_seed.cache_clear  # type: ignore[attr-defined]


def fresh_rng(seed: int | None = None) -> random.Random:
    """Return a new independent ``random.Random`` instance for one test case."""
    return random.Random() if seed is None else random.Random(seed)


def fresh_random_state(seed: int | None = None) -> RandomState:
    """Return a new independent ``RandomState`` snapshot for one test case."""
    return RandomState.capture(fresh_rng(seed).getstate())


def opening_state(*, instance_id: str | None = None, run: int = 1) -> d.State:
    """Materialize a fresh deeply independent ``State`` with a new ``instance_id``."""
    template = opening_storage_seed(run=run)
    state = d.State.model_validate_json(template.state_json)
    state.instance_id = str(uuid4()) if instance_id is None else instance_id
    return state


def opening_snapshot(
    *,
    instance_id: str | None = None,
    rng_seed: int | None = None,
    run: int = 1,
) -> Snapshot:
    """Materialize a fresh ``Snapshot`` with independent ``State`` and ``RandomState``."""
    state = opening_state(instance_id=instance_id, run=run)
    return Snapshot(state=state, rng=fresh_random_state(rng_seed))


def opening_campaign_record(
    *,
    instance_id: str | None = None,
    party_id: str | None = None,
    campaign_id: str = "blackmarsh",
    package_version: int = 1,
    package_fingerprint: str = "a" * 64,
    rng_seed: int | None = None,
    run: int = 1,
) -> CampaignRecord:
    """Build a fresh ``CampaignRecord`` with disjoint UUID identities and fresh RNG."""
    snapshot = opening_snapshot(instance_id=instance_id, rng_seed=rng_seed, run=run)
    state = snapshot.state
    return CampaignRecord(
        id=state.instance_id,
        party_id=str(uuid4()) if party_id is None else party_id,
        campaign_id=campaign_id,
        packages=[
            PackagePin(
                id=state.package_id,
                version=package_version,
                fingerprint=package_fingerprint,
            )
        ],
        revision=state.revision,
        snapshot=snapshot,
    )
