extends SceneTree
## Second half of tests/same_choices.mjs: asks Clicks about the same tiles as the browser's code was asked.
func _initialize() -> void:
	var file: String = OS.get_cmdline_user_args()[-1]
	var cases: Array = JSON.parse_string(FileAccess.get_file_as_string(file))
	var asked := 0
	var bad := 0
	var sorts := {}
	for c: Dictionary in cases:
		var s: Dictionary = c.state
		for i: int in c.answers.size():
			var x := i % int(s.width)
			var y := i / int(s.width)
			var want: Dictionary = c.answers[i]
			var got := Clicks.tile(s, x, y)
			var mine := {actions = [], inspect = got.get("inspect"), say = got.get("say")}
			for k: String in ["first", "action"]: if got.get(k): mine.actions.append(got[k])
			var a := _text(want)
			var b := _text(mine)
			asked += 1
			for t: Dictionary in want.actions: sorts[t.type] = sorts.get(t.type, 0) + 1
			if a != b:
				bad += 1
				if bad <= 12: print("FAULT %s, tile %d,%d\n      browser %s\n      godot   %s" % [c.from, x, y, a, b])
	print("same choices: %d tiles asked in %d states, %d differ; choices of the browser: %s" % [asked, cases.size(), bad, sorts])
	quit(1 if bad else 0)

## The same order of keys and whole numbers on both sides.
func _text(v: Variant) -> String: return JSON.stringify(Link.whole(JSON.parse_string(JSON.stringify(v))), "", true)
