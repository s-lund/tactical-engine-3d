"""Smoking Bay sites and the former 14×12 opening anchors for the viewer.

Each item gives the encounter, level, two swim passages and old scenery anchors.
Both versions use the underwater campaign projection in sizes.resized_opening.
"""

DIVES = {
    "fleet": ("smoking_bay", "encounter.bmsb.1112_wreck", 9, ((4, 12), (14, 12)),
              {"frames": (4, 6), "port": (3, 7), "hold": (7, 6)}),
    "garden": ("smoking_bay", "encounter.bmsb.2416_azure_trial", 9, ((3, 8), (12, 8)),
               {"west": (3, 6), "east": (8, 5)}),
    "trench": ("smoking_bay", "encounter.bmsb.2714_skeleton", 9, ((2, 11), (13, 11)),
               {"ribs": (2, 5), "spine": (5, 6), "drift": (8, 5)}),
}
