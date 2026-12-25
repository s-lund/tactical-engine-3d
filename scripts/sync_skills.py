"""Compatibility entrypoint; skills are canonical, only client adapters are generated."""
from sync_agent_config import main, synchronize

if __name__ == "__main__":
    raise SystemExit(main())
