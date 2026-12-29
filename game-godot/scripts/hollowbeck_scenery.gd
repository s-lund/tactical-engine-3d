extends RefCounted
## Model choices and offsets in metres, relative to a visible server anchor.
## Each group is built as a unit so a missing model cannot leave a floating sill.
const KERB_HEIGHT := .34
const PEN_INSET := .41
const JAMB := 1.028
const EDGE_MODELS := {
	workbench = "pit_bench", spoil = "shale_crib", barrel = "powder_kegs", bedding = "straw_pallet",
}
const SLIDE := {
	"bench": -.22, "west_bank": -.91, "east_bank": .93, "return": .38,
	"powder": .9, "west_head": .16, "west_foot": -.44, "east_head": -.51, "east_foot": -.69,
}

static func fit(land: Land, h: Dictionary) -> Dictionary:
	var tile := Vector2i(int(h.tile.x), int(h.tile.y))
	var centre := land.place(tile.x, tile.y, land.floor_of(tile))
	var yaw := Figure.angle(h.facing)
	var name_ := String(h.feature_id).get_slice("/", 1)
	var row := {hint = h, tile = tile, centre = centre, yaw = yaw, target = centre,
		reason = "", parts = [], span = 5.1, height = .0}
	if h.get("cover_tile") is Dictionary:
		row.cover_tile = Vector2i(int(h.cover_tile.x), int(h.cover_tile.y))
	if not land.inside_map(tile) or land.pit.has(tile) or land.water.has(tile):
		row.reason = "Missing support"
		return row
	match h.anchor:
		"edge":
			if EDGE_MODELS.has(h.family) and SLIDE.has(name_):
				var offset := Vector3(SLIDE[name_], 0, -Kinds.TILE*.5)
				row.target += offset.rotated(Vector3.UP, yaw)
				var key: String = EDGE_MODELS[h.family]
				row.title = Kinds.title(key)
				_piece(row, key)
		"deck":
			# One two-tile module per pair of raised tiles. Feet on the lower floor.
			row.title = "Plank ramp"
			row.span = 16.5
			row.target.x += Kinds.TILE*.5
			for i in range(-2,3):
				_piece(row, "haul_ramp", Vector3(i*Kinds.TILE*2, -centre.y, 0))
		"rim":
			match h.family:
				"iron_door", "chain_wall": _pen(row, name_)
				"shelf": _bay(row, name_)
				"rock_face": _cut(row)
	if not row.parts or row.reason:
		if not row.reason: row.reason = "Unknown anchor"
		row.parts.clear()
		row.erase("model")
	return row

static func _cut(row: Dictionary) -> void:
	row.title = "West working face"
	row.span = 9.7
	row.target += Vector3(-1.22,0,0)
	_piece(row, "split_boulder", Vector3(-.73,0,-2.36))
	_piece(row, "basalt_boulder", Vector3(-1.14,0,-.25))
	_piece(row, "split_boulder", Vector3(-.91,0,1.76))
	_piece(row, "rail_spoil", Vector3(.19,0,-1.47))
	_piece(row, "quartz_spoil", Vector3(.04,0,.54))
	_piece(row, "mine_spoil", Vector3(.19,0,2.53))

static func _pen(row: Dictionary, name_: String) -> void:
	# Continue the north kerb through both wings and the threshold. The
	# door faces the guard across the existing cover tile on the approach.
	row.target += Vector3(0,KERB_HEIGHT,-Kinds.TILE*.5-PEN_INSET)
	if row.hint.family == "iron_door":
		row.title = "Iron door"
		row.span = 5.4
		_piece(row, "iron_door")
	else:
		row.title = "Chain wall"
		var side := -1 if name_ == "west_wall" else 1
		row.target.x += side*(JAMB-Kinds.TILE)
		_piece(row, "chain_wall")

static func _bay(row: Dictionary, name_: String) -> void:
	# Two empty three-level racks, one with a coffer, one with two biers.
	var side := -.57 if name_ == "biers" else .75
	row.target += Vector3(side,KERB_HEIGHT,-.845).rotated(Vector3.UP,row.yaw)
	row.span = 6.1
	_piece(row, "vault_bay", -Vector3.BACK.rotated(Vector3.UP,row.yaw)*.16)
	match name_:
		"biers":
			row.title = "Shrouded biers"
			_piece(row, "shrouded_shelves")
		"coffer":
			row.title = "Lead coffer"
			_piece(row, "reliquary_box")
		_:
			row.title = "Empty shelves"
			_piece(row, "empty_crypt_shelves")

static func _piece(row: Dictionary, key: String, offset := Vector3.ZERO) -> void:
	var card: Dictionary = Kinds.models.get(key,{})
	if not card.has("fit") or not Kinds.shown_in_3d(key) or not ResourceLoader.exists("res://models/%s/%s.glb" % [key,key]):
		row.reason = "Missing " + key
		return
	var id := "%s/%d" % [row.hint.feature_id,row.parts.size()]
	row.model = key
	row.height = maxf(row.height,card.height_m)
	row.parts.append({key = key, id = id, origin = row.target+offset, ground = card.fit.ground})

static func add_support(actor: Actor) -> void:
	# Created once per model. The plinth follows its parent through map
	# changes, fog, and the viewer's art toggle.
	match actor.kind:
		"vault_bay": _sill(actor,3.,1.18,.07)
		"chain_wall": _sill(actor,3.,.90,0.)
		"iron_door":
			_sill(actor,JAMB*2,.90,0.)
			_stone(actor,Vector3(1.38,.17,.30),Vector3(0,-.255,.60))

static func _sill(actor: Actor,width: float,depth: float,front: float) -> void:
	_stone(actor,Vector3(width,KERB_HEIGHT,depth),Vector3(0,-KERB_HEIGHT*.5,front))

static func _stone(actor: Actor,size: Vector3,offset: Vector3) -> void:
	var sill := MeshInstance3D.new()
	var box := BoxMesh.new()
	box.size = size
	sill.mesh = box
	sill.material_override = Land._look("wall")
	sill.position = offset
	actor.add_child(sill)
