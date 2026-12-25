"""Development-only preflight of mutation drivers, never fresh-import evidence."""
from evaluate_raw import BASE, write
from route_harness import loaded
from negative_probes import check, mutations

original = loaded(0)[0].ir.model_dump(mode='json')
check(original)
rows = []
for name, payload, expected in mutations(original):
    try:
        check(payload)
    except ValueError as exc:
        rows.append(dict(name=name, rejected=True, error=str(exc)))
    else:
        rows.append(dict(name=name, rejected=False))
assert len(rows) == 15 and all(r['rejected'] for r in rows)
folder = BASE / 'development-preflight'
folder.mkdir(exist_ok=True)
write(folder / 'negative.json', dict(scope='Development fixture only, before freeze; not import acceptance', probes=rows))
print('PASS: all15 negative probes isolated against the separate valid development fixture.')
