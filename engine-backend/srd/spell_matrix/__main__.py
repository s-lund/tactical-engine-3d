"""`uv run --project engine-backend python -m srd.spell_matrix [--table] [--require-zero-gaps]`."""
import sys

from srd.spell_matrix import main

raise SystemExit(main(sys.argv[1:]))
