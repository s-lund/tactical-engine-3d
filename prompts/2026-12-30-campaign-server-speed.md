# Campaign server speed

Measure real campaign fights over HTTP, then remove the largest causes of slow requests one at a time. Rules, dice, replies and saves must stay the same.

```powershell
uv run --project engine-backend --locked python scripts/benchmark_campaign.py --mode combat-regional --repeats 1
uv run --project engine-backend --locked python scripts/benchmark_campaign.py --mode combat-district --repeats 1
uv run --project engine-backend --locked python scripts/benchmark_campaign.py --mode measured --repeats 1
```

Export the commit before the change into a second folder with the same benchmark script. Run both versions alternately, one process at a time, and compare the line `replies` and the final state digests before looking at the times. The results are in [the benchmark record](../docs/restructuring/benchmark.md#10-campaign-fights-and-the-room-map-30-december-2026).

Keep the storage guards as strict as they are: identity, types, aliases and callbacks. `tests/test_fast_copy.py` compares the copies with `copy.deepcopy`, and `tests/test_campaign_combat_view_reuse.py` compares every reply of a district fight with a fresh view.
