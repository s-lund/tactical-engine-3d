extends Node3D
## Visuals for server-projected anchors. No collision shapes, picking or tactical units.
## Local +Z faces the referenced cell from the edge opposite the given direction.
const HOLLOWBECK := preload("res://scripts/hollowbeck_scenery.gd")
const FAMILIES := {
	grain_sacks = ["loft_sacks", "harvest_sacks", "sack_cart"],
	headstone = ["sun_headstone", "split_headstone", "shrine_headstone", "spire_headstone", "wheel_headstone"],
	crate = ["adit_chest", "adit_ore_box", "tool_crate", "braced_crate", "corded_crate", "ore_crate", "stacked_crates"],
}
# Keep the approach clear on BOTH sides of an edge, even when nobody stands there yet.
const CLEAR := .33
const HALF := Kinds.TILE / 2
const PICKS := {
	"encounter.bandits/sacks-1": "loft_sacks",
	"encounter.bandits/sacks-2": "harvest_sacks",
	"encounter.bandits/sacks-3": "harvest_sacks",
	"encounter.bandits/sacks-4": "loft_sacks",
	"encounter.adit/crates_half_cover/ore": "adit_ore_box",
	"encounter.adit/crates_half_cover/tools": "tool_crate",
	"encounter.adit/crates_half_cover/chest": "adit_chest",
}
# Pull neighbouring pieces toward their shared edge in local metres. The
# southern barricade faces north, so its local right points west.
const PACKING := {
	"encounter.bandits/sacks-1": Vector2(.23, -.05),
	"encounter.bandits/sacks-2": Vector2(-.23, .14),
	"encounter.bandits/sacks-3": Vector2(-.21, .19),
	"encounter.bandits/sacks-4": Vector2(.235, -.07),
	"encounter.adit/crates_half_cover/chest": Vector2(.11, .047),
	"encounter.adit/crates_half_cover/tools": Vector2(-.047, 0.),
}
var rows: Array[Dictionary] = []
var edges := {}      ## feature ID -> Actor
var by_unit := {}    ## existing scenery unit ID -> fitted model
var use_packing := true
var _site := ""
var _groups: Array[Dictionary] = []

func clear() -> void:
	_site = ""
	_groups.clear()
	for a: Actor in edges.values(): a.queue_free()
	edges.clear()
	by_unit.clear()
	rows.clear()

func refresh(battle: Battle, state: Dictionary) -> void:
	var keep := {}
	rows.clear()
	by_unit.clear()
	# The banks and their models are static across turns, including playback.
	if _site != battle.land.site:
		_site = battle.land.site
		_groups.clear()
		if _site: _groups = Land.REGIONS.arrange(battle.land, _site)
	if not Kinds.scenery_drawn:
		var models := {}
		if Land.REGIONS.wide(_site): models = Land.REGIONS.FARM_MINES_FORGE.MODELS
		elif Land.BAY.BANKS.has(_site): models = Land.BAY.MODELS
		elif Land.REGIONS.SHIRE_CASTLE.BANKS.has(_site): models = Land.REGIONS.SHIRE_CASTLE.MODELS
		elif Land.REGIONS.WAGONS_COVE_WARRENS.BANKS.has(_site): models = Land.REGIONS.WAGONS_COVE_WARRENS.MODELS
		elif _site in ["holms","ashdown"]: models = Land.REGIONS.BANKS.MODELS
		if models:
			for unit: Dictionary in state.units:
				if unit.controller != "scenery" or unit.kind != "authored_object": continue
				if unit.get("concealed", false) or not models.has(unit.id) or not String(unit.id).begins_with(_site + "-"): continue
				var piece := Land.REGIONS.fit(battle,unit,models[unit.id])
				rows.append(piece)
				if not piece.reason: by_unit[unit.id] = piece
		rows.append_array(_groups)
		for group in _groups:
			for part: Dictionary in group.parts:
				keep[part.id] = true
				if not edges.has(part.id):
					_place(part.id, part.key, part.origin, part.yaw, true)
					if part.key == "vent_field": Land.BAY.bubbles(edges[part.id])
					if part.key == "clay_rib": Land.REGIONS.WAGONS_COVE_WARRENS.raise_wall(edges[part.id], part.origin)
		for hint: Dictionary in state.get("scenery_placements", []):
			if not FAMILIES.has(hint.family):
				var group := HOLLOWBECK.fit(battle.land, hint)
				rows.append(group)
				for part: Dictionary in group.parts:
					keep[part.id] = true
					_place(part.id, part.key, part.origin, group.yaw, true)
				continue
			var row := _fit(battle, hint)
			rows.append(row)
			if not row.has("model"): continue
			if hint.anchor == "unit":
				by_unit[hint.unit_id] = row
				continue
			var id: String = hint.feature_id
			keep[id] = true
			_place(id, row.model, row.origin, row.yaw, false)
	for id: String in edges.keys():
		if not keep.has(id):
			edges[id].queue_free()
			edges.erase(id)

func _place(id: String, key: String, at: Vector3, yaw: float, assembly: bool) -> void:
	var a: Actor = edges.get(id)
	if a == null or a.kind != key:
		if a: a.queue_free()
		a = Kinds.make(key)
		edges[id] = a
		add_child(a)
		if assembly:
			HOLLOWBECK.add_support(a)
		else:
			var shadow := Stage.contact(.74)
			shadow.scale.z = .65
			a.add_child(shadow)
	a.position = at
	a.heading = yaw
	a.update(0)

func _fit(battle: Battle, h: Dictionary) -> Dictionary:
	var land := battle.land
	var t := Vector2i(int(h.tile.x), int(h.tile.y))
	var yaw := Figure.angle(h.facing)
	var front := Vector3.BACK.rotated(Vector3.UP, yaw)
	var edge: bool = h.anchor == "edge"
	var target := land.place(t.x, t.y, land.floor_of(t))
	var row := {hint = h, tile = t, centre = target, yaw = yaw, reason = "No compatible model"}
	if not FAMILIES.has(h.family) or h.get("support", "floor") != "floor": return row
	var tiles := [t]
	if edge:
		target -= front * HALF
		tiles.append(t - Vector2i(roundi(front.x), roundi(front.z)))
	else:
		var u: Dictionary = {}
		for unit: Dictionary in battle.state.units:
			if unit.id == h.unit_id: u = unit
		if not u or u.kind != h.family or u.controller != "scenery" or u.get("concealed", false):
			row.reason = "Unit unavailable"
			return row
		if int(u.position.x) != t.x or int(u.position.y) != t.y or Battle.tiles_of(u).size() != 1:
			row.reason = "Footprint changed"
			return row
		target = battle.spot(u, t.x, t.y, battle.feet(u))
	for cell: Vector2i in tiles:
		if not land.inside_map(cell) or land.pit.has(cell) or land.water.has(cell) or not is_equal_approx(land.floor_of(cell), target.y):
			row.reason = "Uneven or missing support"
			return row
	row.target = target
	var candidates: Array = FAMILIES[h.family]
	var first := posmod(String(h.feature_id).hash(), candidates.size())
	# A stable sequence along the row avoids identical adjacent silhouettes.
	if h.family == "headstone": first = floori(t.x / 2.0) % candidates.size()
	var options: Array = candidates.slice(first) + candidates.slice(0, first)
	if PICKS.has(h.feature_id): options.push_front(PICKS[h.feature_id])
	for key: String in options:
		var card: Dictionary = Kinds.models.get(key, {})
		if card.get("group") != h.family or not card.has("fit") or not Kinds.shown_in_3d(key): continue
		var fit: Dictionary = card.fit
		var turn := yaw - Figure.angle(fit.front)
		if not fit.rotations.has(float(posmod(roundi(rad_to_deg(turn)), 360))): continue
		var b: Array = fit.extent
		var pivot := Vector3(fit.contact[0], 0, fit.contact[1])
		# A projecting pick head can overhang the box. Centre the complete silhouette.
		if h.family == "crate": pivot.x = (b[0]+b[2])*.5
		var half_depth := HALF - (CLEAR if edge else 0.)
		if maxf(pivot.x-b[0], b[2]-pivot.x) > HALF: continue
		if maxf(pivot.z-b[1], b[3]-pivot.z) > half_depth: continue
		# Slide within the available slack only. Neither adjacent cell centre
		# can be consumed, even if a different fallback model gets selected.
		var offset: Vector2 = PACKING.get(h.feature_id, Vector2.ZERO) if use_packing else Vector2.ZERO
		pivot.x -= clampf(offset.x, pivot.x-b[0]-HALF, HALF+pivot.x-b[2])
		pivot.z -= clampf(offset.y, pivot.z-b[1]-half_depth, half_depth+pivot.z-b[3])
		row.model = key
		row.yaw = turn
		row.origin = target - pivot.rotated(Vector3.UP, turn)
		row.ground = fit.ground
		row.reason = ""
		return row
	return row
