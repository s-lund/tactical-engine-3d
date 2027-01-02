class_name Sounds extends Node
## What one hears (audioEngine.ts, combatAudioProfile.ts): swings, shots, blows by weapon, spell and armour, steps by ground, wind, rain and the hush of rooms.  Nobody who is hidden makes a sound.
const SIDES := 5      ## places from left to right
const HEAVY := ["fighter", "paladin"]
const MAIL := ["cleric", "ranger", "bandit_captain"]
const LIGHT := ["elf_rogue", "rogue", "bard", "goblin_spear", "goblin_club_shield", "goblin_shaman", "goblin_archer", "goblin_boss", "bandit", "bandit_short_sword", "bandit_crossbow", "river_bandit", "kessel"]
const KINDS := [      # the first that fits decides: [kind, words of the damage, words of the spell, words of the attack]
	["radiant", ["radiant"], ["sacred", "guiding", "spirit_guardians", "sunbeam", "sunburst", "holy_nimbus", "guardian_of_faith", "abjure_foes"], ["starry wisp"]],
	["fire", ["fire"], ["fire", "flame", "burning", "hellish_rebuke"], ["fire", "torch"]],
	["cold", ["cold"], ["frost", "sleet", "ice", "cone_of_cold", "freezing_sphere"], ["frost"]],
	["lightning", ["lightning", "thunder"], ["shock", "thunder", "shatter", "lightning", "storms_thunder"], []],
	["necrotic", ["necrotic"], ["chill_touch", "toll", "vampiric", "blight", "circle_of_death", "finger_of_death", "power_word_kill", "harm", "hex"], []],
	["acid", ["acid", "poison"], ["acid", "poison", "vitriolic", "cloudkill"], []],
	["force", ["force", "psychic"], ["magic_missile", "eldritch", "disintegrate", "blade_barrier", "phantasmal", "geas", "eyebite", "forcecage", "befuddlement", "weird", "power_word_stun", "dominate_monster", "hurl_through_hell", "quivering_palm", "overchannel", "wish"], []],
	["buff", [], [], []],
	["bite", [], [], ["bite", "fang", "jaws"]],
	["blunt", ["bludgeon"], ["flurry_of_blows", "martial_arts"], ["mace", "hammer", "maul", "club", "flail", "staff", "slam", "unarmed", "flurry", "martial arts"]],
	["pierce", ["pierc"], [], ["spear", "dagger", "rapier", "arrow", "bow", "javelin", "pike", "sting"]],
	["slash", ["slash"], [], ["sword", "axe", "scimitar", "glaive", "halberd", "sickle", "claw", "hatchet"]]]
const BUFFS := ["bless", "shield_of_faith", "mage_armor", "heroism", "aid", "large_form", "draconic_flight", "dragon_wings", "stonecunning", "adrenaline_rush", "patient_defense", "step_of_the_wind", "magical_cunning", "pact_of_the_blade", "fiendish_resilience", "foresight", "etherealness", "superior_defense", "natures_veil", "natures_sanctuary", "nature_magician", "merge_with_shadows", "stroke_of_luck", "blink_steps"]
const WEAPONS := ["bite", "blunt", "pierce", "slash"]
var battle: Battle
var muted := false
var heard: Array[String] = []      ## for tests: what was played
var _free: Array[AudioStreamPlayer] = []
var _later: Array[Dictionary] = []
var _beds := {}      ## name -> {player, now, to}
var _drip := 4.2
var _asked: Variant = null
var _saved: Variant = null
static var _streams := {}

func _init(battle_: Battle) -> void:
	battle = battle_
	if AudioServer.get_bus_index("Around") < 0:
		_bus("Around", "Master", Settings.around)
		_bus("Effects", "Master", Settings.effects)
		for i in SIDES:
			var p := AudioEffectPanner.new()
			p.pan = lerpf(-.65, .65, i / (SIDES - 1.0))
			AudioServer.add_bus_effect(_bus("Side%d" % i, "Effects", 1), p)
	for i in 28:
		var p := AudioStreamPlayer.new()
		add_child(p)
		_free.append(p)
	for n: String in ["wind", "room", "fire", "rain"]:
		var p := AudioStreamPlayer.new()
		var s: AudioStreamWAV = _stream("bed_" + n).duplicate()
		s.loop_mode = AudioStreamWAV.LOOP_FORWARD
		s.loop_end = int(s.get_length() * s.mix_rate)
		p.stream = s
		p.bus = "Around"
		p.volume_linear = 0
		add_child(p)
		_beds[n] = {player = p, now = 0.0, to = 0.0}

static func _bus(name_: String, into: String, loud: float) -> int:
	var i := AudioServer.bus_count
	AudioServer.add_bus(i)
	AudioServer.set_bus_name(i, name_)
	AudioServer.set_bus_send(i, into)
	AudioServer.set_bus_volume_linear(i, loud)
	return i

static func _stream(n: String) -> AudioStream:
	if not _streams.has(n): _streams[n] = load("res://art/sfx/%s.wav" % n)
	return _streams[n]

func forget() -> void:
	_later.clear()
	_asked = null
	_saved = null

# ---------------------------------------------------------------- playing
func _put(n: String, loud: float, rate := 1.0, at: Variant = null, after := 0.0) -> void:
	if after >= .02: _later.append({left = after, name = n, loud = loud, rate = rate, at = at})
	else: _sound(n, loud, rate, at)

func _sound(n: String, loud: float, rate: float, at: Variant) -> void:
	heard.append(n)
	if heard.size() > 400: heard = heard.slice(200)
	if muted or Settings.muted: return
	for p in _free:
		if p.playing: continue
		p.stream = _stream(n)
		p.volume_linear = loud
		p.pitch_scale = clampf(rate, .5, 2)
		p.bus = "Side%d" % _side(at) if at is Vector3 else "Effects"
		p.play()
		return

func _side(at: Vector3) -> int:
	var s := battle.stage
	var right := (cos(s.yaw) * at.x - sin(s.yaw) * at.z) / maxf(1, maxf(battle.land.w, battle.land.h) * Kinds.TILE / 2)
	return clampi(roundi((clampf(right, -1, 1) + 1) / 2 * (SIDES - 1)), 0, SIDES - 1)

func _sees(at: Vector3) -> bool: return battle.marks.sees(battle.land.tile_at(at.x, at.z))

func step(dt: float) -> void:
	for i in range(_later.size() - 1, -1, -1):
		_later[i].left -= dt
		if _later[i].left <= 0:
			var l := _later[i]
			_later.remove_at(i)
			_sound(l.name, l.loud, l.rate, l.at)
	var quiet := muted or Settings.muted or not battle.visible or (is_inside_tree() and DisplayServer.get_name() != "headless" and get_window().mode == Window.MODE_MINIMIZED)
	AudioServer.set_bus_volume_linear(0, 0.0 if quiet else Settings.all)
	AudioServer.set_bus_volume_linear(AudioServer.get_bus_index("Effects"), Settings.effects)
	AudioServer.set_bus_volume_linear(AudioServer.get_bus_index("Around"), Settings.around)
	for b: Dictionary in _beds.values():
		b.now = lerpf(b.now, b.to, 1 - exp(-dt / .35))
		var p: AudioStreamPlayer = b.player
		p.volume_linear = b.now
		if b.now > .0005 and not p.playing and p.is_inside_tree() and not quiet: p.play(randf() * 10)
		elif p.playing and (b.now <= .0005 or quiet): p.stop()
	_drip -= dt
	if _drip <= 0:
		_drip = 4.2
		if battle.land.time == "room" and randf() > .45 and not quiet:
			_free[-1].stream = _stream("drip")
			_free[-1].bus = "Around"
			_free[-1].volume_linear = .064
			_free[-1].pitch_scale = randf_range(1.0, 1.47)
			_free[-1].play()

func show_state(s: Dictionary) -> void:
	var time := battle.land.time
	var room := time == "room"
	_beds.wind.to = 0.0 if time == "sea" else .015 if room else .095 if time == "rain" else .085
	_beds.room.to = .095 if room or time == "sea" else .02
	_beds.rain.to = .065 if time == "rain" else 0.0
	_beds.fire.to = .045 if battle.lights.fire else 0.0
	var ask: Variant = s.pending_decision.id if s.get("pending_decision") is Dictionary else null
	if ask != null and ask != _asked: _put("ui_reaction", 1)
	_asked = ask

func press(what: String) -> void:
	match what:
		"arm": _put("weapon_unsheathe", .22, 1.06)
		"arm_spell": _put("spell_arcane_cast", .16, 1.28)
		_: _put("ui_" + what, 1)

## The sound that belongs to a choice of the player.
func chosen(a: Dictionary, s: Dictionary) -> void:
	match a.get("type"):
		"end_turn", "confirm_deployment": press("end_turn" if a.type == "end_turn" else "confirm")
		"arm":
			if a.get("action_id") == null:
				press("click")
				return
			var u: Dictionary = {}
			for x: Dictionary in s.units: if x.id == a.get("unit_id"): u = x
			var b: Dictionary = {}
			for x: Dictionary in s.get("combat_actions", []) if s.get("combat_actions") is Array else []: if x.id == a.action_id: b = x
			var words := ("%s %s %s" % [b.get("label", ""), Look.text(u.get("attack_name")), Look.text(u.get("damage_type"))]).to_lower()
			var damage := Look.text(u.get("damage_type"))
			if b.get("group") == "spell" or _any(words, ["fire bolt", "starry wisp", "flame", "frost", "spell"]) or damage in ["fire", "cold", "radiant", "necrotic", "lightning", "thunder", "force", "psychic", "acid"]: press("arm_spell")
			else: press("click" if "bludgeon" in damage else "arm")

# ---------------------------------------------------------------- blows
static func _any(where: String, words: Array) -> bool: return words.any(func(x: String) -> bool: return x in where)

static func kind_of(pb: Dictionary, attacker: Dictionary, big := false) -> String:
	if pb.get("heal", 0) > 0 or pb.get("delivery") == "heal": return "heal"
	var d := Look.text(pb.get("damage_type") if pb.get("damage_type") else attacker.get("damage_type"))
	var id := Look.text(pb.get("ability_id"))
	var name_ := Look.text(pb.get("attack_name") if pb.get("attack_name") else attacker.get("attack_name"))
	for k: Array in KINDS:
		if k[0] == "buff" and (pb.get("delivery") == "buff" or id in BUFFS): return "buff"
		if k[0] == "fire" and (id in ["fireball", "flame_strike", "wall_of_fire", "fire_storm", "meteor_swarm"] or (big and _any("%s %s %s" % [d, id, name_], ["fire"]))): return "fireball"
		if _any(d, k[1]) or _any(id, k[2]) or _any(name_, k[3]): return k[0]
	return "force" if pb.get("delivery") in ["projectile", "column"] else "slash"

static func armour(u: Dictionary) -> String:
	var a := Look.text(u.get("armor_category"))
	if a in ["heavy", "medium", "light", "none"]: return a
	var kit := Look.text(u.get("class_kit"))
	if u.get("kind") in HEAVY or kit in ["fighter", "paladin"]: return "heavy"
	if u.get("kind") in MAIL or kit == "cleric": return "medium"
	return "light" if u.get("kind") in LIGHT or kit in ["rogue", "bard", "druid"] else "none"

static func shield(u: Dictionary) -> String:
	var c: Array = u.get("conditions") if u.get("conditions") is Array else []
	var kind := Look.text(u.get("kind"))
	var kit := Look.text(u.get("class_kit"))
	if "shield" in c: return "arcane"
	if kind in ["cleric", "paladin"] or kit in ["cleric", "paladin"]: return "metal"
	if kind in ["druid", "goblin_boss"] or "shield" in kind or kit == "druid": return "wood"
	return "arcane" if "shield_of_faith" in c else "none"

static func _vary(much := .14) -> float: return 1 - much / 2 + randf() * much

## Everything below says what is to be heard, as a list of [sound, how loud, how fast, seconds later].
static func plan_swing(pb: Dictionary, attacker: Dictionary) -> Array:
	var k := kind_of(pb.merged({delivery = "melee", heal = 0}, true), attacker)
	if not k in WEAPONS or k == "bite": return []
	var hard := k == "blunt" or _any(Look.text(pb.get("attack_name")), ["great", "maul", "halberd", "hammer", "mace"])
	return [["miss_whoosh", .25 if hard else .19, (.78 if hard else 1.18) * _vary(.12)]]

static func plan_shot(pb: Dictionary, attacker: Dictionary, style: String) -> Array:
	var how: Array = ["bow_release", .62, 1.0]
	if style != "missile": how = {fire = ["spell_fire_cast", .72, 1.0], fireball = ["spell_fire_cast", .72, 1.0], cold = ["spell_cold_shard", .6, 1.06], radiant = ["spell_arcane_cast", .56, 1.14], necrotic = ["spell_necrotic", .42, 1.16]}.get(kind_of(pb.merged({delivery = "projectile", heal = 0}, true), attacker), ["spell_arcane_cast", .6, 1.0])
	return [[how[0], how[1], how[2] * _vary(.12)]]

static func plan_blow(pb: Dictionary, attacker: Dictionary, u: Dictionary, hit: bool, downed: bool, big: bool) -> Array:
	var k := kind_of(pb, attacker, big)
	var weapon := k in WEAPONS
	var name_ := Look.text(pb.get("attack_name") if pb.get("attack_name") else attacker.get("attack_name"))
	var j := _vary()
	var mail := armour(u) in ["heavy", "medium"]
	if k in ["heal", "buff"]: return [["spell_" + k, .68 if k == "heal" else .62, _vary(.06)]]
	if not hit:
		var s := shield(u)
		var wild: bool = pb.get("d20_total") != null and pb.get("target_ac") != null and pb.d20_total <= minf(9, pb.target_ac - 5)
		if s == "arcane": return [["shield_arcane", .68, j], ["spell_arcane_cast", .28, j * 1.18, .015]]
		if not weapon:
			var how: Array = {fire = ["spell_fire_cast", .44, .82], fireball = ["spell_fire_cast", .44, .82], cold = ["spell_cold_shard", .42, .86], radiant = ["spell_radiant", .34, .88], necrotic = ["spell_necrotic", .38, .86]}.get(k, ["spell_arcane_cast", .38, .82])
			return [[how[0], how[1], how[2] * j]]
		if not wild and s != "none":
			var r := [[["shield_block_1", "shield_block_2"].pick_random(), .8, (.88 if k == "blunt" else 1.0) * j]]
			if s == "metal": r.append(["shield_metal", .4, (1.08 if k == "pierce" else .96) * j, .012])
			return r
		if not wild and mail: return [[["armor_deflect", "miss", "miss_2"].pick_random(), .62, j]]
		return [["miss_whoosh", .52, (.82 if k == "blunt" or "great" in name_ else 1.08) * j]]
	var crit: bool = pb.get("critical", false)
	var r := []
	match k:
		"fireball": r = [["spell_fireball_boom", .88, _vary(.08)]]
		"fire": r = [["spell_fire_hit", .82, j]]
		"lightning": r = [["spell_lightning", .82, _vary(.08)]]
		"cold": r = [["spell_cold", .76, j]]
		"radiant", "necrotic", "acid": r = [["spell_" + k, .72, j]]
		"force": r = [["spell_arcane_cast", .66, .92 * j], ["hit_blunt_2", .34, .88 * j, .015]]
		"bite": r = [["hit_bite", .78, j]]
		"blunt":
			r = [["hit_blunt_heavy", .84, .96 * j]] if crit or _any(name_, ["maul", "warhammer", "slam"]) else [[["hit_blunt_1", "hit_blunt_2"].pick_random(), .82, j]]
			if mail: r.append(["shield_metal", .3, .86 * j, .01])
		"pierce": r = [["hit_pierce_armor", .74, j], ["hit_pierce_1", .44, .95 * j, .015]] if mail else [["hit_pierce_1", .8, j]]
		_: r = [["hit_slash_armor", .74, j], ["hit_slash_1", .4, .96 * j, .018]] if mail else [[["hit_slash_1", "hit_slash_2"].pick_random(), .8, j]]
	var kind := Look.text(u.get("kind"))
	var bones: bool = Look.text(u.get("creature_type")) == "undead" and ("skeleton" in kind or kind == "")
	if bones and weapon: r.append(["hit_bone", .56, j, .02])
	if crit:
		r.append(["hit_blunt_heavy", .48 if weapon else .34, .84 if weapon else .78, .01])
		if weapon and not bones: r.append(["hit_bone", .32, .94, .025])
	if downed: r.append_array([["hit_bone", .66, 1.05, .13], ["hit_bone", .5, .82, .24]] if bones else [["collapse_body", .62, _vary(.12), .14]])
	return r

static func plan_step(ground: int, u: Dictionary) -> Array:
	var n := "mud" if ground in [Land.MUD, Land.WET] else "stone" if ground == Land.STONE else "earth"
	var r := [["step_%s_%d" % [n, randi_range(1, 2)], {mud = .34, stone = .3, earth = .26}[n], _vary(.2)]]
	if armour({armor_category = u.get("armor_category"), kind = u.get("kind")}) in ["heavy", "medium"] and randf() > .45: r.append(["chainmail_step", .075, _vary(.12), .03])
	return r

func _all(plan: Array, at: Vector3) -> void: for l: Array in plan: _put(l[0], l[1], l[2], at, l[3] if l.size() > 3 else 0.0)

func swing(pb: Dictionary, a: Figure) -> void: if a and pb.get("delivery", "melee") == "melee" and _sees(a.position): _all(plan_swing(pb, a.unit), a.position)
func shot(pb: Dictionary, a: Figure) -> void: if a and _sees(a.position): _all(plan_shot(pb, a.unit, pb.projectile.get("style", "orb")), a.position)
func blow(pb: Dictionary, hits: Array, a: Figure, big: bool) -> void:
	var t: Figure = battle.figures.get(pb.get("defender_id"))
	for h: Dictionary in hits: if t == null: t = battle.figures.get(h.unit_id)
	var at: Vector3 = t.position if t else battle.land.on(pb.projectile.target.x, pb.projectile.target.y) if pb.get("projectile") is Dictionary else a.position if a else Vector3.ZERO
	if _sees(at): _all(plan_blow(pb, a.unit if a else {}, t.unit if t else {}, pb.get("outcome") != "miss" or hits.any(func(h: Dictionary) -> bool: return h.get("damage", 0) > 0), hits.any(func(h: Dictionary) -> bool: return h.get("downed", false)), big), at)
func foot(f: Figure) -> void:
	var t := battle.land.tile_at(f.position.x, f.position.z)
	if battle.marks.sees(t) and (f.actor.position.y <= .4 or battle.land.water.has(t)): _all(plan_step(battle.land.surface(t), f.unit), f.position)      # whoever flies is not heard
