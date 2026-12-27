"""Use the first Workshop export for comparison even after a study is adopted."""


def original_model(game_file):
    archived = game_file.parents[1] / "studies" / "original" / game_file.name
    return archived if archived.is_file() else game_file
