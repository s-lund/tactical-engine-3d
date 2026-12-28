extends Node
## What there is to show: the drawing of every kind of figure and scenery, and the 3D models that exist.
## There is no list of models.  Which folders exist in res://models decides: no folder, or "show": "sprite" on its card, means that the drawing is shown.

const TILE := 1.5      ## metres
var drawings := {}      ## kind -> card of its drawing
var models := {}      ## kind -> card of its model
var figures_drawn := false      ## the player wants all figures as drawings
var scenery_drawn := false

func _init() -> void:
	for k in DirAccess.get_directories_at("res://sprites"): _card(drawings, k, "res://sprites/%s/sprite.json" % k)
	for k in DirAccess.get_directories_at("res://models"): _card(models, k, "res://models/%s/%s.json" % [k, k])

## This node is there in the game and in every test, so all texts are metric from the first one on.
func _enter_tree() -> void: Metric.begin()
func _exit_tree() -> void: Metric.end()

func _card(into: Dictionary, kind: String, path: String) -> void:
	if not FileAccess.file_exists(path): return
	var c: Variant = JSON.parse_string(FileAccess.get_file_as_string(path))
	if c is Dictionary: into[kind] = c
	else: push_error("Unreadable card: " + path)

func is_scenery(kind: String) -> bool:
	return drawings.get(kind, models.get(kind, {})).get("scenery", false)

func title(kind: String) -> String:
	return drawings.get(kind, models.get(kind, {})).get("title", kind.capitalize())

func shown_in_3d(kind: String) -> bool:
	if not drawings.has(kind) and is_scenery(kind): return true
	return models.has(kind) and models[kind].get("show", "3d") == "3d" and not (scenery_drawn if is_scenery(kind) else figures_drawn)

## A figure or a thing ready to stand on the map.  form: "3d", "sprite", or "" for what the card and the player's settings say.
func make(kind: String, form := "") -> Actor:
	if kind in ["authored_object", "monster_web"]: return Thing.new(kind)
	if form == "": form = "3d" if shown_in_3d(kind) else "sprite"
	if form == "3d" and models.has(kind): return Model.new(kind, models[kind])
	if drawings.has(kind): return Drawing.new(kind, drawings[kind])
	push_warning("Nothing to show for " + kind)
	return Actor.new()
