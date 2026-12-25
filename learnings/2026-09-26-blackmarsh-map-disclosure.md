# Painted maps need a separate disclosure contract

BM07 exposed three existing-map assumptions that do not generalize: fixed art
tables infer layout from the full graph; a clipped image still downloads all
concealed rooms; and every route bend receives a crypt-door marker.

The district projector filters nodes before assembling edges, images and map
dimensions. It derives visited rooms from the existing campaign state, uses
separate room images, suppresses dark-room pictures without carried light, and
never sends an asset registry to the player projection. Its strict manifest
rejects public/concealed image sharing and cross-room concealed sheets. No BM06
save fields or fingerprints changed. Legacy maps retain their old behavior.

The shared UI accepts backend image URLs, aspect ratio and marker size; waypoint
rectangles remain limited to legacy maps. Review also caught default center
thumbnails and all-ground labels: authored anchors and visited-room levels fix
both. Recorded preview states come from actual intents, are served one at a time,
and are explicitly not BM08 player-journey evidence.

Image generation also added an unsupported western coastline and an apparent
loot barrel. Visual source/semantic review rejected those outputs; targeted
ImageGen edits fixed them. Asset-count/schema checks cannot replace that review.
