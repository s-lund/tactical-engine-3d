class_name Actor extends Node3D
## Something that stands on the map.  Model and Drawing understand the same orders, so that the map does not have to know which of the two it moves.
## Orders that take time return {blow, end}: seconds until the blow lands, and until all is over.

var kind := ""
var tall := 1.7      ## metres
var wide := .8
var heading := 0.0      ## where it looks: 0 = south (+z), a quarter turn = east (+x)
var walking := false
var seen := 1.0      ## 1 = solid, less = thin, because it stands in front of somebody
var speed := 1.5      ## metres in a second while walking
var state := "stand"
var time := 0.0
var until := 0.0

func stand() -> void: state = "stand"
func walk(on: bool) -> void: walking = on
func attack(_which := 0) -> Dictionary: return {blow = 0.0, end = 0.0}
func cast() -> Dictionary: return attack()
func hit() -> Dictionary: return {blow = 0.0, end = 0.0}
func block() -> Dictionary: return {blow = 0.0, end = 0.0}
func fall() -> Dictionary: return {blow = 0.0, end = 0.0}
func rise() -> Dictionary: return {blow = 0.0, end = 0.0}
func lie() -> void: pass      ## has been lying there all the time
## Stands still in the middle of a pose, for pictures: idle, attack, defend, hit, downed.
func hold_pose(_pose: String) -> void: pass
func flash(_strength: float) -> void: pass
func rim(_colour: Color) -> void: pass
func see(_part: float) -> void: pass
func shade(_part: float) -> void: pass
func update(_dt: float) -> void: pass
## Where an arrow, a spell or a flame begins, in the world.
func muzzle(_what := "shoot") -> Vector3: return global_position + Vector3(0, tall * .75, 0)
