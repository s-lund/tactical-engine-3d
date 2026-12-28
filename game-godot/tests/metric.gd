extends SceneTree
## Are all distances, weights and volumes shown in metric?   G --headless --path game-godot --script res://tests/metric.gd [-- texts.json]
## With a list of texts (tests/metric.py makes it from everything the server and the stories can say) it also prints what is left in feet, pounds and so on.
const WANT := {
	"Range 30 ft": "Range 9 m", "80/320 ft": "24/96 m", "5 ft": "1.5 m", "−5 ft": "−1.5 m", "Aim 5 feet lower": "Aim 1.5 meters lower", "Flying at 15 ft": "Flying at 4.5 m",
	"within 5 feet of you": "within 1.5 meters of you", "a 60-foot Cone": "an 18-meter Cone", "an 8-foot wall": "a 2.4-meter wall", "A 30-ft Cone": "A 9-m Cone", "a 20-foot-radius Sphere": "a 6-meter-radius Sphere",
	"a 15 ft. Cube": "a 4.5 m Cube", "within 30 ft. Each": "within 9 m. Each", "within 30 ft.": "within 9 m.", "(+10 ft Speed, 1 hr)": "(+3 m Speed, 1 hr)", "≤1 ft break": "≤0.3 m break",
	"within 1,000 feet": "within 300 meters", "10,000 feet": "3,000 meters", "10x10x10 ft": "3x3x3 m", "3-by-5-ft portal": "0.9-by-1.5-m portal", "5–100 ft Cube": "1.5–30 m Cube", "10 to 30 feet": "3 to 9 meters",
	"5-foot": "1.5-meter", "1 foot": "0.3 meters", "a 5 foot square": "a 1.5 meter square", "10 lb": "5 kg", "12.5 / 150 lb": "6.25 / 75 kg", "2 pounds": "1 kilogram", "a 10-pound limit": "a 5-kilogram limit",
	"1 mile": "1.5 kilometers", "5-mile range": "7.5-kilometer range", "1/2-mile radius": "750-meter radius", "half a mile wide": "750 meters wide", "a half mile": "750 meters", "A quarter mile north": "375 meters north",
	"300 yards west": "270 meters west", "10 gallons of water": "40 liters of water", "12/12 cu ft": "0.32/0.32 m³", "40,000 sq ft": "3,600 m²", "ten feet": "3 meters", "A twenty-foot tower": "A 6-meter tower",
	"forty-five feet": "13.5 meters", "two hundred feet": "60 meters", "a hundred feet": "30 meters", "one hundred and twenty feet": "36 meters", "two or three miles": "3 or 4.5 kilometers", "two-mile": "3-kilometer",
	"one five-foot step": "one 1.5-meter step", "a few yards in": "a few meters in", "Yard-wide grooves": "Meter-wide grooves", "1d6/20 ft": "1d6/6 m",
	"10 gal of water": "40 L of water", "(+10 gal or +5 ft Cube)": "(+40 L or +1.5 m Cube)", "1 in of metal": "2.5 cm of metal", "300 yd East": "270 m East", "15 mi": "22.5 km",
	"Queen's Chamber · Buried 10'×10'×10' Cube": "Queen's Chamber · Buried 3×3×3 m Cube", "Queen's Chamber & Buried 10' Cube": "Queen's Chamber & Buried 3 m Cube", "a buried 10'×10'×10' black cubical artifact": "a buried 3×3×3 m black cubical artifact", "Half-Mile River-Valley Ant Warrens": "750-meter River-Valley Ant Warrens", "a half-mile river valley": "a 750-meter river valley", "For half a mile along the valley": "For 750 meters along the valley",
	# these stay
	"1 in 6": "1 in 6", "3 in the room": "3 in the room", "2 in of course": "2 in of course", "'10'": "'10'", "Queen's": "Queen's", "utf-8'": "utf-8'",
	"at your feet": "at your feet", "2 left": "2 left", "10 often": "10 often", "Speed is 0": "Speed is 0", "on foot": "on foot", "5 GP": "5 GP", "6 tiles": "6 tiles", "Level 5 footman": "Level 5 footman", "pounds the door": "pounds the door"}

func _init() -> void:
	var bad := 0
	for k: String in WANT: for t: String in [k, Metric.of(k)]:      # said twice nothing changes any more
		if Metric.of(t) != WANT[k]:
			bad += 1
			print("  FAULT: '%s' becomes '%s' and not '%s'" % [t, Metric.of(t), WANT[k]])
	Metric.begin()
	if root.atr("30 ft") != "9 m" or root.atr("Bless") != "Bless":
		bad += 1
		print("  FAULT: Godot does not ask for the text")
	var log_line := "Red Dragon unleashes a 30-ft Fire Breath cone (DC 17 DEX failed) — Fighter takes 53 Fire damage!"
	if Metric.of(log_line) != "Red Dragon unleashes a 9-m Fire Breath cone (DC 17 DEX failed) — Fighter takes 53 Fire damage!":
		bad += 1
		print("  FAULT: combat log metric conversion failed: " + Metric.of(log_line))
	Metric.end()
	var args := OS.get_cmdline_user_args()
	if args:
		var rest := RegEx.create_from_string("(?i)\\b(ft|feet|foot|inch|inches|miles?|lbs?|pounds?|ounces?|oz|gallons?|gal|pints?|quarts?|yards?|yd|mi|in of (?:metal|stone|dirt|wood)|acres?|leagues?|fathoms?|fahrenheit)\\b|(?<![\\w.,'-])\\d+(?:\\.\\d+)?'(?:[x×]\\d+(?:\\.\\d+)?')+")
		var changed := []
		var left := {}
		for t: String in JSON.parse_string(FileAccess.get_file_as_string(args[0])):
			var now := Metric.of(t)
			if now != t: changed.append([t, now])
			for m: RegExMatch in rest.search_all(now): left[now.substr(maxi(0, m.get_start() - 40), 80).replace("\n", " ")] = true
		print("changed %d, left as they are: %d" % [changed.size(), left.size()])
		for l: String in left: print("  left: ", l)
		if args.size() > 1:
			var f := FileAccess.open(args[1], FileAccess.WRITE)
			for c: Array in changed: f.store_string("- %s\n+ %s\n" % [c[0].replace("\n", " "), c[1].replace("\n", " ")])
	print("metric: %d wordings, %d faults" % [WANT.size(), bad])
	quit(1 if bad else 0)
