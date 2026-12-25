extends SceneTree
## Second half of tests/same_sounds.mjs, and after it a measurement: is something really to be heard, from the right side, and is it silent when it should be?
func _initialize() -> void:
	await process_frame
	var sounds: GDScript = load("res://scripts/sounds.gd")      # not by name: the list of kinds has to be there first
	var land: GDScript = load("res://scripts/land.gd")
	var cases: Array = JSON.parse_string(FileAccess.get_file_as_string(OS.get_cmdline_user_args()[-1]))
	var bad := 0
	var sorts := {}
	for c: Dictionary in cases:
		var pb := {delivery = c.delivery, damage_type = c.get("damage"), ability_id = c.ability, attack_name = c.attack, heal = c.heal, critical = c.crit and c.hit, d20_total = c.d20, target_ac = c.ac}
		var got := {}
		for i in 50:
			var plan: Array = sounds.plan_swing(pb, {}) if c.what == "swing" else sounds.plan_shot(pb, {}, c.style) if c.what == "shot" else sounds.plan_step({wet_mud = land.MUD, flagstone = land.STONE}.get(c.surface, land.GRASS), c.unit) if c.what == "step" else sounds.plan_blow(pb, {}, c.unit, c.hit, c.downed and c.hit, c.big)
			got[" + ".join(plan.map(func(l: Array) -> String: return "%s %.3f %.3f" % [l[0], l[1], l[3] if l.size() > 3 else 0.0]))] = true
			for l: Array in plan: sorts[l[0]] = true
		var a := got.keys()
		a.sort()
		if a != c.want:
			bad += 1
			if bad <= 8: print("FAULT %s\n      browser %s\n      godot   %s" % [JSON.stringify(c), c.want, a])
	print("same sounds: %d cases, %d differ, %d different recordings used" % [cases.size(), bad, sorts.size()])
	for f: String in sorts: if not ResourceLoader.exists("res://art/sfx/%s.wav" % f): bad += _fault("missing: " + f)

	# what comes out at the end of all buses
	var battle: Node3D = (load("res://scripts/battle.gd") as GDScript).new()
	root.add_child(battle)
	battle.set_process(false)
	battle.land.w = 15
	battle.land.h = 15
	var ear := AudioEffectCapture.new()
	ear.buffer_length = 3
	AudioServer.add_bus_effect(0, ear)
	var right: Vector3 = Vector3(cos(battle.stage.yaw), 0, -sin(battle.stage.yaw)) * 11
	for t: Array in [["silence", ""], ["a blow in the middle", "hit_blunt_heavy", Vector3.ZERO], ["a blow on the left", "hit_blunt_heavy", -right], ["a blow on the right", "hit_blunt_heavy", right], ["wind", "bed"], ["muted", "hit_blunt_heavy", Vector3.ZERO]]:
		battle.sounds.muted = t[0] == "muted"
		battle.sounds._beds.wind.to = .085 if t[1] == "bed" else 0.0
		ear.clear_buffer()
		if t[1] and t[1] != "bed": battle.sounds._sound(t[1], .84, 1.0, t[2])
		var until := Time.get_ticks_msec() + 1600
		var l := 0.0
		var r := 0.0
		while Time.get_ticks_msec() < until:
			battle.sounds.step(1 / 60.0)
			battle.sounds._drip = 9.0
			await process_frame
			for v in ear.get_buffer(ear.get_frames_available()):
				l = maxf(l, absf(v.x) * AudioServer.get_bus_volume_linear(0))      # it listens before the last control
				r = maxf(r, absf(v.y) * AudioServer.get_bus_volume_linear(0))
		var good: bool = {"silence": l + r < .001, "muted": l + r < .001, "a blow in the middle": minf(l, r) > .1 and absf(l - r) < .1 * l, "a blow on the left": l > r * 1.8 and l > .1, "a blow on the right": r > l * 1.8 and r > .1, "wind": minf(l, r) > .002 and maxf(l, r) < .1}[t[0]]
		print("%s %s: left %.4f, right %.4f" % ["ok   " if good else "FAULT", t[0], l, r])
		if not good: bad += 1
	quit(1 if bad else 0)

func _fault(text: String) -> int:
	print("FAULT ", text)
	return 1
