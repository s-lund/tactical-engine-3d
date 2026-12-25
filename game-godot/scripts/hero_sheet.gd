class_name HeroSheet
## Everything about a hero in words and numbers (CharacterSummary.tsx).  A stored request for custom art is not shown in this version and stays as it is.

static func many(all: Variant) -> String: return ", ".join(all.map(HeroDraft.words)) if all is Array and all else "None"
static func signed(n: int) -> String: return "%+d" % n
static func modifier(score: float) -> int: return floori((score - 10) / 2.0)
static func kind(h: Dictionary) -> String: return "%s %s" % [HeroDraft.words(h.species_id), HeroDraft.words(h.class_id)]
static func has(h: Dictionary, k: String) -> bool: return h.get(k) is Array and h[k].size() > 0

## Lines in the order of the browser version: [text] or [text, "strong"], and "abilities" where the six scores stand.
static func lines(h: Dictionary, armour: Variant, coins: bool) -> Array:
	var r := [["%s — %s%s" % [h.name, kind(h), " (%s)" % HeroDraft.words(h.lineage) if h.get("lineage") else ""], "strong"],
		["%s · %d/%d HP%s" % [HeroDraft.words(h.get("background_id")), h.hp, h.hp_max, " · AC %d" % armour if armour != null else ""]], "abilities",
		["Skills: " + many(h.get("skills"))], ["Expertise: " + many(h.get("expertise_skills"))], ["Tools: %s · Languages: %s" % [many(h.get("tools")), many(h.get("languages"))]]]
	if h.get("origin_feat"): r.append(["Origin feat: " + HeroDraft.words(h.origin_feat)])
	var feats: Dictionary = h.advancement_feats if h.get("advancement_feats") is Dictionary else {}
	if feats:
		var at := feats.keys()
		at.sort_custom(func(a: String, b: String) -> bool: return int(a) < int(b))
		r.append(["Feats: " + ", ".join(at.map(func(l: String) -> String: return "L%s %s" % [l, HeroDraft.words(feats[l])]))])
	elif h.get("level_four_feat"): r.append(["Level 4 feat: " + HeroDraft.words(h.level_four_feat)])
	var own := ["subclass", "fighting_style", "divine_order", "primal_order", "hunters_prey"].map(func(k: String) -> Variant: return h.get(k)).filter(func(x: Variant) -> bool: return x is String and x != "")
	if own: r.append(["Class choices: " + many(own)])
	var chosen := []
	if h.get("level_choices") is Dictionary: for k: String in h.level_choices: if not k in ["species_id", "species_lineage"]: chosen.append("%s: %s" % [HeroDraft.words(k), ", ".join(Array((h.level_choices[k] as String).split(",")).map(func(p: String) -> String: return HeroDraft.words(p.strip_edges())))])
	if chosen: r.append(["Advancement choices: " + " · ".join(chosen)])
	for k: Array in [["magical_discoveries", "Magical Discoveries"], ["mastery_weapons", "Weapon Mastery"], ["metamagic_choices", "Metamagic"]]: if has(h, k[0]): r.append(["%s: %s" % [k[1], many(h[k[0]])]])
	if h.get("equipped") is Dictionary:
		var e: Dictionary = h.equipped
		r.append(["Equipped: " + many([e.armor if e.get("armor") else "unarmored", e.weapon if e.get("weapon") else "unarmed"] + (["shield"] if e.get("shield") else []))])
	r.append(["Inventory: " + (", ".join(h.carried.map(func(i: Dictionary) -> String: return i.name + (" ×%d" % i.qty if i.qty > 1 else ""))) if has(h, "carried") else "Empty")])
	if coins: r.append(["Starting gold: %s gp" % Dock._n(h.gold_gp if h.get("gold_gp") != null else 0.0)])
	if has(h, "stash"): r.append(["Personal stash: " + ", ".join(h.stash.map(func(i: Dictionary) -> String: return i.name))])
	if h.get("spell_selection") is Dictionary:
		for k: Array in [["cantrips", "Cantrips"], ["spellbook", "Spellbook"], ["savant", "Evocation Savant"], ["land", "Circle of the Land"], ["warrior_cantrips", "Fighting Style cantrips"], ["prepared", "Prepared spells"]]: if has(h.spell_selection, k[0]): r.append(["%s: %s" % [k[1], many(h.spell_selection[k[0]])]])
	if has(h, "magic_initiate"): for g: Dictionary in h.magic_initiate: r.append(["Magic Initiate (%s, %s): %s; %s (1 free/Long Rest)" % [HeroDraft.words(g.spell_list), HeroDraft.words(g.ability), many(g.cantrips), HeroDraft.words(g.level_1_spell)]])
	return r

static func build(h: Dictionary, wide: float, armour: Variant = null, coins := true) -> VBoxContainer:
	var v := Ui.column(7)
	v.name = "HeroSheet"
	for l: Variant in lines(h, armour, coins):
		if l is Array:
			var t := Ui.words(l[0], wide, 19 if l.size() > 1 else 17, Ui.TEXT if l.size() > 1 else Color("#D9CDB1"))
			if l.size() > 1: t.add_theme_font_override("font", Ui.strong())
			v.add_child(t)
			continue
		var six := GridContainer.new()
		six.columns = 6 if wide > 640 else 3
		for k: String in ["h_separation", "v_separation"]: six.add_theme_constant_override(k, 6)
		for a: String in HeroDraft.SHORT:
			var p := PanelContainer.new()
			p.add_theme_stylebox_override("panel", Ui.box(Color("#181410"), Color("#4A3D2F"), 9))
			p.custom_minimum_size.x = (wide - 6 * (six.columns - 1)) / six.columns
			var c := Ui.column(-2)
			c.add_child(Ui.label(HeroDraft.words(a), 15, Ui.SOFT))
			c.add_child(Ui.label("%d (%s)" % [h[a], signed(modifier(h[a]))], 18, Ui.TEXT, Ui.strong()))
			p.add_child(c)
			six.add_child(p)
		v.add_child(six)
	return v
