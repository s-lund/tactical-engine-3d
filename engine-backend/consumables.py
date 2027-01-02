"""Party inventory owns stock; unit feature counts are derived UI projections."""

from collections.abc import Callable

from models import CharacterRecord

POTION = "item.potion_healing"


class ConsumableStock:
    def __init__(
        self,
        shared: dict[str, int],
        characters: list[CharacterRecord],
        persist: Callable[[CharacterRecord], None] | None = None,
    ) -> None:
        self.shared = shared
        self.characters = {record.id: record for record in characters}
        self.persist = persist

    def count(self, character_id: str, item_id: str = POTION) -> int:
        record = self.characters.get(character_id)
        personal = sum(item.id == item_id for item in record.stash) if record else 0
        carried = sum(s.qty for s in record.carried if s.id == item_id and s.qty > 0 and s.identified) if record else 0
        return max(0, self.shared.get(item_id, 0)) + personal + carried

    def spend(self, character_id: str, item_id: str = POTION) -> None:
        shared = self.shared.get(item_id, 0)
        if shared > 0:
            if shared == 1:
                self.shared.pop(item_id)
            else:
                self.shared[item_id] = shared - 1
            return
        record = self.characters.get(character_id)
        if record is not None:
            for index, item in enumerate(record.stash):
                if item.id == item_id:
                    updated = record.model_copy(deep=True)
                    updated.stash.pop(index)
                    # Persist before changing combat state or spending the Bonus Action.
                    if self.persist is not None:
                        self.persist(updated)
                    record.stash = updated.stash
                    return
            for index, stack in enumerate(record.carried):
                if stack.id == item_id and stack.qty > 0 and stack.identified:
                    updated = record.model_copy(deep=True)
                    updated.carried[index].qty -= 1
                    updated.carried = [s for s in updated.carried if s.qty > 0]
                    if self.persist is not None:
                        self.persist(updated)
                    record.carried = updated.carried
                    return
        raise ValueError("No consumables remaining")
