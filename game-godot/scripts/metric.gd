class_name Metric extends Translation
## Players read meters, kilometers, kilograms and liters.  The rules, the server and the stored games count in feet and pounds, and so do the texts that come from there;
## they are put into metric at the moment they are shown and nowhere else.  5 feet are 1.5 m, as on the map, a mile 1.5 km, a pound half a kilogram.
## Godot asks a Translation for every text of a label, a button or a hint, so none can be forgotten.  What draws its letters itself calls Metric.of().

const NUMBER := "\\d{1,3}(?:,\\d{3})+|\\d+(?:\\.\\d+)?"
const ONES := {one = 1, two = 2, three = 3, four = 4, five = 5, six = 6, seven = 7, eight = 8, nine = 9}
const TEENS := {ten = 10, eleven = 11, twelve = 12, thirteen = 13, fourteen = 14, fifteen = 15, sixteen = 16, seventeen = 17, eighteen = 18, nineteen = 19}
const TENS := {twenty = 20, thirty = 30, forty = 40, fifty = 50, sixty = 60, seventy = 70, eighty = 80, ninety = 90}
## Unit: how much it is, one, many.
const UNITS := {"cu ft": [.027, "m³", "m³"], "cubic foot": [.027, "cubic meter", "cubic meters"], "sq ft": [.09, "m²", "m²"], "square foot": [.09, "square meter", "square meters"],
	"ft": [.3, "m", "m"], "foot": [.3, "meter", "meters"], "yard": [.9, "meter", "meters"], "yd": [.9, "m", "m"], "mile": [1.5, "kilometer", "kilometers"], "mi": [1.5, "km", "km"], "inch": [2.5, "centimeter", "centimeters"],
	"lb": [.5, "kg", "kg"], "pound": [.5, "kilogram", "kilograms"], "oz": [30, "g", "g"], "ounce": [30, "gram", "grams"],
	"gallon": [4, "liter", "liters"], "gal": [4, "L", "L"], "quart": [1, "liter", "liters"], "pint": [.5, "liter", "liters"]}
const MANY := {"cubic feet": "cubic foot", "square feet": "square foot", "feet": "foot", "yards": "yard", "miles": "mile", "inches": "inch", "lbs": "lb", "pounds": "pound", "ounces": "ounce",
	"gallons": "gallon", "quarts": "quart", "pints": "pint"}
## "in" is a unit only before what is so thick.
const INCH := {"in": [2.5, "cm", "cm"]}
const THICK := "in(?= of (?:metal|stone|dirt|wood|iron|lead)\\b)"
## After these "ft." is an abbreviation; before anything else its dot ends the sentence.
const GOES_ON := "(?=\\s+(?-i:[a-z]|Cube|Cone|Sphere|Line|Cylinder|Emanation|Square)|[,;:)/])"

## Without a number.
const LOOSE := {"few yards": "few meters", "few miles": "few kilometers", "ard-wide": "eter-wide"}

static var _find: RegEx
static var _digits: RegEx
static var _prime_multi: RegEx
static var _prime_one: RegEx
static var _known := {}
static var _mine: Metric

static func begin() -> void:
	if _mine: return
	_mine = Metric.new()
	_mine.locale = "en"
	TranslationServer.set_locale("en")
	TranslationServer.add_translation(_mine)

## Godot takes the scripts away before it lets go of its translations, and would crash on closing.
static func end() -> void:
	if _mine: TranslationServer.remove_translation(_mine)
	_mine = null

func _get_message(text: StringName, _context: StringName) -> StringName: return of(text)

static func of(text: String) -> String:
	if text.length() < 4: return text
	if not _known.has(text):
		if _known.size() > 5000: _known.clear()      # the log of a long game
		_known[text] = _put(text)
	return _known[text]

static func _any(d: Dictionary) -> String: return "|".join(d.keys())

static func _put(text: String) -> String:
	if not _find:
		var small := "(?:(?:%s)(?:-(?:%s))?|%s|%s)" % [_any(TENS), _any(ONES), _any(TEENS), _any(ONES)]
		var words := "(?:half an?|half|a quarter(?: of a)?|(?:%s )?(?:hundred|thousand)(?: and %s)?|%s)" % [small, small, small]
		var number := "(?:(?<![\\w.,])(?:%s)|(?<![\\w-])%s)" % [NUMBER, words]
		var next := "(?:%s|%s)" % [NUMBER, words]
		_digits = RegEx.create_from_string("(?i)" + next)
		_find = RegEx.create_from_string("(?i)(?<article>\\ban?\\s+)?(?<number>%s(?:(?:x|×|/|–|-|-by-|-to-| by | to | or | / (?=[\\d.,]+ (?:lb|cu)))%s)*)(?<gap>[ -]?)(?<unit>%s|%s|%s)\\b(?<dot>\\.%s)?" % [number, next, _any(MANY), _any(UNITS), THICK, GOES_ON])
		_prime_multi = RegEx.create_from_string("(?<![\\w.,'-])(%s)(?:'|′)((?:(?:x|×)(?:%s)(?:'|′))+)(?![A-Za-z0-9'])" % [NUMBER, NUMBER])
		_prime_one = RegEx.create_from_string("(?i)(?<![\\w.,'-])(%s)(?:'|′)(?=\\s+(?:cube|cone|sphere|line|cylinder|square|wall|door|chamber|tower|gorge|falls|wide|deep|tall|high|long|radius|diameter|by)\\b)" % NUMBER)
	if "'" in text or "′" in text:
		var p := ""
		var at0 := 0
		for pm: RegExMatch in _prime_multi.search_all(text):
			p += text.substr(at0, pm.get_start() - at0) + pm.get_string(0).replace("'", "").replace("′", "") + " ft"
			at0 = pm.get_end()
		if at0 > 0: text = p + text.substr(at0)
		text = _prime_one.sub(text, "$1 ft", true)
	var r := ""
	var from := 0
	for m: RegExMatch in _find.search_all(text):
		var unit := m.get_string("unit").to_lower()
		var many := MANY.has(unit)
		unit = MANY.get(unit, unit)
		var is_: Array = INCH[unit] if INCH.has(unit) else UNITS[unit]
		var by: float = is_[0]
		var names: Array = is_.slice(1)
		var number := m.get_string("number")
		if unit == "mile" and number.count("/") == 1: number = str(float(number.get_slice("/", 0)) / float(number.get_slice("/", 1)))
		var found := _digits.search_all(number)
		if unit == "mile" and found.all(func(d: RegExMatch) -> bool: return value(d.get_string()) < 1):
			by = 1500
			names = UNITS.foot.slice(1)
		var last := 0.0
		var said := ""
		var at := 0
		for d: RegExMatch in found:
			last = value(d.get_string()) * by
			said += number.substr(at, d.get_start() - at) + write(last)
			at = d.get_end()
		var gap := m.get_string("gap")
		var spelled: bool = not number[0].is_valid_int()
		var one: bool = gap == "-" or is_equal_approx(last, 1) or not many and not spelled and not is_equal_approx(last, by)
		var article := m.get_string("article")
		if article and spelled and not one: article = ""      # "a hundred feet" are "30 meters"
		elif article: article = article[0] + ("n" if said.begins_with("8") or said.get_slice(".", 0) in ["11", "18"] else "") + article.lstrip("AaNn")
		r += text.substr(from, m.get_start() - from) + article + said + gap + names[0 if one else 1]
		from = m.get_end()
	r += text.substr(from)
	for k: String in LOOSE: r = r.replace(k, LOOSE[k])
	return r.replace("Yeter-wide", "Meter-wide").replace("yeter-wide", "meter-wide")

## "1,000", "2.5", "forty-five", "two hundred", "half a", "a quarter".
static func value(number: String) -> float:
	if number[0].is_valid_int(): return float(number.replace(",", ""))
	var x := 0.0
	for w: String in number.to_lower().replace("-", " ").split(" "):
		if w == "half": return .5
		if w == "quarter": return .25
		if w in ["hundred", "thousand"]: x = maxf(x, 1) * (100 if w == "hundred" else 1000)
		else: x += ONES.get(w, TEENS.get(w, TENS.get(w, 0)))
	return x

## At most two places after the point, and a comma in thousands.
static func write(x: float) -> String:
	var s := String.num(snappedf(x, .01), 2)
	if "." in s: s = s.rstrip("0").trim_suffix(".")
	var whole := s.get_slice(".", 0)
	for i: int in range(whole.length() - 3, 0, -3): whole = whole.insert(i, ",")
	return whole + ("." + s.get_slice(".", 1) if "." in s else "")
