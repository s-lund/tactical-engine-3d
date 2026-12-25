"""Run-01 authoring/serialization only; no validator or repository imports."""
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent

def text(value):
    return {"text_id": value if value.startswith(("bmu.", "bm.")) else "bmu." + value}

def evidence(anchor, source="source.bmu.contracts", derivation="authored"):
    return [{"source": source, "anchor": anchor, "derivation": derivation}]

def entity(identity, anchor, **fields):
    return {"id": identity, "evidence": evidence(anchor), **fields}

def always():
    return {"op": "always"}

def all_of(*conditions):
    return {"op": "all", "conditions": list(conditions)}

def any_of(*conditions):
    return {"op": "any", "conditions": list(conditions)}

def quest(which, *states):
    return {"op": "quest_status", "quest": "quest.bmu." + which, "states": list(states)}

def campaign(which, value=True):
    return {"op": "campaign_fact", "fact": which, "value": value}

def flag(which, value):
    return {"op": "flag", "flag": "flag.bmu." + which, "value": value}

def light(rounds=0):
    return {"op": "carried_light", "minimum_rounds": rounds, "active": True}

def encounter(which, state="unresolved"):
    return {"op": "encounter_status", "encounter": "encounter.bmu." + which, "state": state}

def found(which, tier, value=True):
    return {"op": "trap_found", "trap": "trap.bmu." + which, "tier": tier, "value": value}

def armed(which, value=True):
    return {"op": "trap_armed", "trap": "trap.bmu." + which, "value": value}

def box_open(value):
    return {"op": "container_open", "container": "container.bmu.strongbox", "value": value}

def source_state(state):
    return {"op": "source_state", "source": "source.bmu.papers", "state": state}

rooms = ["stair", "ossuary", "gallery", "study", "pens", "chapel"]
observations = ["observation.bmu." + room for room in rooms]

def fact_count(minimum, maximum, selected=None):
    return {"op": "facts", "facts": observations if selected is None else selected,
            "minimum": minimum, "maximum": maximum}

def observed(room, value=True):
    return fact_count(int(value), int(value), ["observation.bmu." + room])

def transition(which, previous, state):
    return {"op": "transition_quest", "quest": "quest.bmu." + which,
            "from_states": previous, "to_state": state}

def message(value, when=None):
    return {"when": always() if when is None else when, "text": text(value)}

def effect(op, **kwargs):
    return {"op": op, **kwargs}

candidate = {
    "format": "adventure-candidate", "schema_version": 2,
    "profile": "authored-district-v2", "id": "blackmarsh_undercastle",
    "campaign": "blackmarsh", "package_version": 1,
    "title": text("name.undercastle_site"), "text_catalog": "blackmarsh_undercastle",
    "rules_pdf": "rules/SRD_CC_v5.2.pdf",
    "sources": [
        {"id": "source.bmu.manuscript", "path": "docs/adventures/blackmarsh/UNDERCASTLE.md",
         "sha256_lf": "6f8edcb4d74b42f5671ab2e671f6fb7d3859f3a8d784fd3e02969e50637db241"},
        {"id": "source.bmu.contracts", "path": "docs/adventures/blackmarsh/UNDERCASTLE_CONTRACTS.md",
         "sha256_lf": "d888762ca8fef0a62c95fa94fea664501241129f437d8ca0bc3d219d012189d9"},
        {"id": "source.bmu.text", "path": "content/text/blackmarsh_undercastle.yaml",
         "sha256_lf": "95a07b4a100baf7e84106c8b8b1ab0f0324478510e6f6015df47ac92f57cb404"},
    ],
    "extends": [{
        "package": "blackmarsh_opening", "package_version": 1,
        "sites": ["site.bm.castle"],
        "locations": [
            {"id": "loc.bm.harbor", "site": "site.bm.castle", "name": text("bm.name.harbor")},
            {"id": "loc.bm.temple", "site": "site.bm.castle", "name": text("bm.name.temple")},
        ],
        "actors": [{"id": "actor.bm.mara", "location": "loc.bm.temple"}],
        "quests": [{"id": "quest.bm.survey", "states": ["full", "partial", "refused", "abandoned"]}],
        "campaign_facts": [],
    }],
    "entry": "loc.bmu.gate", "party_size": 4, "entry_level": 2,
    "reward_review": (
        "UNDERCASTLE_CONTRACTS.md, Reward and progression review: full chart with papers and "
        "all encounters neutralized grants 2700 shared party XP; departure grants the same "
        "500 loyalist XP as combat. Starting at 350 XP each, the quartet gains 675 each and "
        "reaches 1025; from 325 reaches 1000. Full chart without papers grants 2400 party XP. "
        "Stair/ossuary partial grants 700 party XP and 20 gp. Abandoning with no observations "
        "grants nothing. Full-route gp is 60 chart + 25 papers + 40 strongbox = 125, before "
        "sales. Traps award no XP; no additional per-kill event is authored. Level advancement "
        "remains normal; entry_level records the intended party and is not an admission gate. "
        "Arena darkness is the declared abstraction that fights are lit by carried light. "
        "Dax quality is the declared non-magical, non-stacking +1 for weapon attack/tool checks, "
        "not damage, armor, gear or resistance bypass. Torches use the declared five-torch pack."
    ),
    "accept_defeat": {"label": text("choice.accept_defeat"), "confirmation": text("warning.accept_defeat")},
    "campaign_facts": [entity("fact.bm.temple_recommendation", "Quest and fact transitions / request recommendation", type="boolean"),
                       entity("fact.bmu.admitted", "Quest and fact transitions / accept commission", type="boolean")],
    "sites": [entity("site.bm.undercastle", "Identity and ownership / sites; Location graph", name=text("name.undercastle_site"),
                     source_key="blackmarsh.town.01", map_asset="asset.bmu.undercastle_map")],
    "assets": [entity("asset.bmu.undercastle_map", "Location graph / public undercastle map shows entrance stair only", role="site_map",
                      status="pending_visual_review", subjects=["site.bm.undercastle", "loc.bmu.stair"], visibility="revealed_interior")],
    "locations": [], "routes": [], "actors": [], "quests": [], "facts": [], "flags": [],
    "items": [], "item_sources": [], "documents": [], "caches": [], "encounters": [],
    "rewards": [], "traps": [], "containers": [], "shops": [], "services": [], "actions": [], "scenes": [],
}

def location(which, lighting, fallback, variants=None):
    description = {"fallback": text(fallback)}
    if variants:
        description["variants"] = [{"when": cond, "text": text(ref)} for cond, ref in variants]
    loc = entity("loc.bmu." + which, "Location graph; Scene and text selection / " + which,
                 site="site.bm.castle" if which in ("gate", "dax") else "site.bm.undercastle",
                 name=text("name." + which), description=description, lighting=lighting,
                 map_layer="exterior" if which in ("gate", "dax") else "interior",
                 initially_known=which in ("gate", "dax"), map_reveal="on_visit")
    if which == "stair":
        loc["rest"] = {"profile": "existing_srd52_hub_rest", "short_rest": True, "long_rest_gp": None}
    candidate["locations"].append(loc)

location("gate", "bright", "gate.description")
location("dax", "bright", "dax.description")
location("stair", "dim", "stair.description")
location("ossuary", "dark", "ossuary.guarded", [(encounter("ossuary", "combat"), "ossuary.cleared")])
location("gallery", "dark", "gallery.dark", [(light(), "gallery.lit")])
location("study", "dark", "study.dark", [(light(), "study.lit")])
location("pens", "dark", "pens.guarded", [(encounter("pens", "combat"), "pens.cleared")])
location("chapel", "dim", "chapel.occupied", [(encounter("loyalists", "departed"), "chapel.after_departed"),
                                               (encounter("loyalists", "combat"), "chapel.after_combat")])

def route(identity, start, end, condition=None, kind="local", outbound=None, returning=None):
    candidate["routes"].append(entity("route.bmu." + identity, "Location graph / " + start + " <-> " + end,
        start=start, end=end, kind=kind, duration_rounds=10, bidirectional=True,
        outbound_label=text(outbound or "name." + end.split(".")[-1]),
        return_label=text(returning or "name." + start.split(".")[-1]),
        requires=condition or always()))

route("harbor_gate", "loc.bm.harbor", "loc.bmu.gate", returning="bm.name.harbor")
route("harbor_dax", "loc.bm.harbor", "loc.bmu.dax", returning="bm.name.harbor")
route("gate_stair", "loc.bmu.gate", "loc.bmu.stair", campaign("fact.bmu.admitted"), "passage", outbound="choice.descend")
route("stair_ossuary", "loc.bmu.stair", "loc.bmu.ossuary")
for destination in ["gallery", "pens", "chapel"]:
    route("ossuary_" + destination, "loc.bmu.ossuary", "loc.bmu." + destination, encounter("ossuary", "combat"))
route("gallery_study", "loc.bmu.gallery", "loc.bmu.study")

for actor, loc, label in [("ilvaren", "gate", "ilvaren"), ("wenna", "dax", "wenna"),
                          ("sefton", "chapel", "sefton"), ("loyalist_1", "chapel", "loyalist"),
                          ("loyalist_2", "chapel", "loyalist")]:
    candidate["actors"].append(entity("actor.bmu." + actor, "Identity and ownership / actors; Encounters and exact rules",
                                      location="loc.bmu." + loc, name=text("name." + label)))
for species, count, loc in [("skeleton", 4, "ossuary"), ("zombie", 2, "ossuary"), ("ghoul", 2, "pens")]:
    for number in range(1, count + 1):
        candidate["actors"].append(entity(f"actor.bmu.{species}_{number}", "Encounters and exact rules / actors and positions",
                                          location="loc.bmu." + loc))

for which, states, terminal, success in [
    ("chart", ["unavailable", "offered", "active", "full", "partial", "abandoned"], ["full", "partial", "abandoned"], ["full"]),
    ("papers", ["unavailable", "active", "delivered"], ["delivered"], ["delivered"]),
]:
    candidate["quests"].append(entity("quest.bmu." + which, "Quest and fact transitions / " + which,
        title=text("quest." + which), objective=text("objective." + which), giver="actor.bmu.ilvaren",
        states=states, initial="unavailable", terminal=terminal, required_success=success))
for room in rooms:
    candidate["facts"].append(entity("observation.bmu." + room, "Quest and fact transitions / observations and room chart rules",
                                     text=text("observation." + room)))
candidate["flags"].append(entity("flag.bmu.potions_purchased", "Scene and text selection / Temple admitted first-time potion line", initial=False))
candidate["items"].append(entity("item.bmu.papers", "Traps and the strongbox / item.bmu.papers", name=text("name.papers"),
                                 weight_lb=2, kind="quest_bundle", sale_value_gp=0))
candidate["item_sources"].append(entity("source.bmu.papers", "Traps and the strongbox / papers visible on lit desk from first visit",
    location="loc.bmu.study", item="item.bmu.papers", initially_revealed=True, quantity=1, transferable=True, leave_policy="return_to_source"))
candidate["documents"].append(entity("document.bmu.recommendation", "Quest and fact transitions / recommendation; UNDERCASTLE.md section 1",
                                     location="loc.bmu.gate", text=text("document.recommendation")))
candidate["caches"].append(entity("cache.bmu.pens", "Traps and the strongbox / cache.bmu.pens", location="loc.bmu.pens",
    perception_dc=12, policy="first_lit_inspection_each_living_member_no_retry", gear_pool=["chain_shirt", "shield", "healers_kit"],
    selection="one_missing_usable_or_none_frozen_on_discovery", reward_note="First lit charting after the pens encounter resolves; one useful missing item or none, no retry, unlocked and untrapped."))

for which, xp in [("ossuary", 300), ("pens", 400), ("loyalists", 500)]:
    candidate["rewards"].append(entity("reward.bmu." + which, "Encounters and exact rules / one reward event on neutralization",
        policy="once_per_campaign_instance", variants=[{"id": "resolved", "gp": 0, "party_xp": xp}]))
candidate["rewards"].append(entity("reward.bmu.chart", "Quest and fact transitions / full and partial report",
    policy="once_per_campaign_instance", quest="quest.bmu.chart",
    variants=[{"id": "full", "gp": 60, "party_xp": 1200, "quest_status": "full"},
              {"id": "partial", "gp": 20, "party_xp": 400, "quest_status": "partial"}]))
candidate["rewards"].append(entity("reward.bmu.papers", "Quest and fact transitions / deliver papers",
    policy="once_per_campaign_instance", quest="quest.bmu.papers", consumes_source="source.bmu.papers",
    variants=[{"id": "delivered", "gp": 25, "party_xp": 300, "quest_status": "delivered"}]))

def combatant(actor, srd, x, y, gear):
    return {"actor": "actor.bmu." + actor, "creature": {"kind": "srd", "srd_ref": srd},
            "x": x, "y": y, "facing": "S", "recoverable_gear": gear}

rosters = {
    "ossuary": [combatant(f"skeleton_{i}", "Skeleton", x, 3, ["shortbow", "shortsword"]) for i, x in enumerate([4, 6, 8, 10], 1)]
                + [combatant(f"zombie_{i}", "Zombie", x, 6, []) for i, x in enumerate([5, 9], 1)],
    "pens": [combatant(f"ghoul_{i}", "Ghoul", x, 4, []) for i, x in enumerate([5, 9], 1)],
    "loyalists": [combatant("sefton", "Cultist Fanatic", 7, 2, ["leather", "holy_symbol"]),
                  combatant("loyalist_1", "Cultist", 5, 4, ["leather", "sickle"]),
                  combatant("loyalist_2", "Cultist", 9, 4, ["leather", "sickle"])],
}
for which, roster in rosters.items():
    candidate["encounters"].append(entity("encounter.bmu." + which, "Encounters and exact rules / " + which + "; Recovery and acceptance",
        location="loc.bmu." + ("chapel" if which == "loyalists" else which), width=15, height=15,
        deployment="attacking", approach="S", combatants=roster, trigger="explicit_confirmed_action",
        salvage="dead_actors_declared_gear_only", reward_event="reward.bmu." + which, reward_variant="resolved",
        recovery="explicit_precombat_campaign_and_party_checkpoint", noise_locations=["loc.bmu.study"] if which == "pens" else []))

candidate["traps"] = [
    entity("trap.bmu.statue", "Traps and the strongbox / Fire-Casting Statue; rules/SRD_CC_v5.2.pdf Gameplay Toolbox > Traps",
        name=text("name.statue"), srd_trap="Fire-Casting Statue", location="loc.bmu.gallery",
        trigger={"kind": "route", "route": "route.bmu.gallery_study"}, targets="all_living_heroes",
        save={"ability": "dexterity", "dc": 15}, damage={"dice": 2, "die": 10, "damage_type": "fire"},
        on_success="half_damage", reset="rearm",
        discovery={"skill": "perception", "policy": "each_eligible_living_hero_best_total_repeatable", "requires_light": True,
                   "tiers": [{"id": "glyph", "minimum_total": 10}, {"id": "plate", "minimum_total": 15}]},
        disarm=[{"id": "deface", "method": "carried_item_class", "requires_tier": "glyph", "classes": ["slashing_weapon", "piercing_weapon", "thieves_tools"]},
                {"id": "wedge", "method": "consume_item", "requires_tier": "plate", "item": "iron_spikes", "quantity": 1}],
        warning={"tier": "plate", "text": text("warning.statue_cross")}, trigger_message=text("statue.fires"),
        adaptation="The whole living party crosses together inside the 15-foot Cone. The statue resets after each gallery-study crossing in either direction rather than each tactical turn. Detect Magic and Arcana study are outside this exploration slice."),
    entity("trap.bmu.needle", "Traps and the strongbox / Poisoned Needle; rules/SRD_CC_v5.2.pdf Gameplay Toolbox > Traps",
        srd_trap="Poisoned Needle", location="loc.bmu.study", trigger={"kind": "lock", "container": "container.bmu.strongbox"},
        targets="triggering_hero", save={"ability": "constitution", "dc": 11}, damage={"dice": 1, "die": 10, "damage_type": "poison"},
        on_success="half_damage", condition={"condition": "poisoned", "duration_rounds": 600}, reset="inert_after_trigger",
        discovery={"skill": "perception", "policy": "each_eligible_living_hero_best_total_repeatable", "requires_light": True,
                   "tiers": [{"id": "needle", "minimum_total": 15}]},
        disarm=[{"id": "tools", "method": "tool_check", "requires_tier": "needle", "tool": "thieves_tools", "ability": "dexterity", "skill": "sleight_of_hand", "dc": 15, "failure": "trigger_on_hero"}],
        trigger_message=text("box.needle_triggered"),
        adaptation="The optional strongbox uses a one-minute party Perception search and one selected living hero's one-minute tool interaction. Armed picking triggers the needle on the picker before the lock check outcome; a failed disarm triggers it on that hero; forcing avoids it. One trigger makes it inert."),
]
candidate["containers"].append(entity("container.bmu.strongbox", "Traps and the strongbox / container.bmu.strongbox",
    location="loc.bmu.study", name=text("name.strongbox"), lock={"tool": "thieves_tools", "ability": "dexterity", "skill": "sleight_of_hand", "dc": 15},
    trap="trap.bmu.needle", requires_light=True,
    force={"method": "no_roll", "adaptation": "Ten minutes of forcing abstracts SRD Breaking Objects (iron AC 19, Small resilient 10 HP); no weapon attacks or needle trigger are simulated.",
           "noise": {"encounter": "encounter.bmu.pens", "warning": text("warning.force_box")}},
    contents={"gp": 40, "items": ["potion_of_healing"]}, contents_policy="granted_on_open"))
stock = ["dagger", "mace", "spear", "shortsword", "scimitar", "longsword", "greatsword", "shortbow", "longbow", "leather", "studded_leather", "chain_shirt", "chain_mail", "shield", "thieves_tools", "healers_kit"]
candidate["shops"].append(entity("shop.bmu.dax", "Services / Dax Brothers stock, quality and selling",
    location="loc.bmu.dax", keeper="actor.bmu.wenna", markup_percent=120, rounding="ceil_whole_gp", quality="dax",
    stock=[{"item": item} for item in stock] + [{"item": "iron_spikes_10", "name": text("name.iron_spikes")}, {"item": "torches_5", "name": text("name.torch_pack")}],
    stock_policy="unlimited", buys="srd_half_cost_floor_whole_gp"))
candidate["services"].append(entity("service.bmu.potions", "Services / Temple potions", location="loc.bm.temple",
                                    item="potion_of_healing", price_gp=40, stock_policy="unlimited"))

def action(which, loc, label, requires=None, rounds=0, effects=None, messages=None,
           speaker=None, confirmation=None, once=False, trigger="player", callback=None, anchor="Scene and text selection"):
    record = entity("action.bmu." + which, anchor, location=loc, label=text(label), requires=requires or always(),
                    duration_rounds=rounds, once=once, trigger=trigger,
                    resolution={"kind": "fixed", "result": {"effects": effects or [], "messages": messages or []}})
    if speaker:
        record["speaker"] = speaker
    if confirmation:
        record["confirmation"] = text(confirmation)
    if callback:
        record["encounter"] = "encounter.bmu." + callback
    candidate["actions"].append(record)
    return record["id"]

def scene(which, loc, requires=None, paragraphs=None, actions=None, speaker=None, on_talk=None, anchor="Scene and text selection"):
    record = entity("scene.bmu." + which, anchor, location=loc, requires=requires or always(),
                    paragraphs=[text(p) for p in (paragraphs or [])], actions=["action.bmu." + a for a in (actions or [])])
    if speaker:
        record["speaker"] = speaker
    if on_talk:
        record["on_talk"] = on_talk
    candidate["scenes"].append(record)

recommendation = all_of({"op": "quest_status", "quest": "quest.bm.survey", "states": ["full", "partial"]}, campaign("fact.bm.temple_recommendation", False))
refusal = {"op": "quest_status", "quest": "quest.bm.survey", "states": ["refused", "abandoned"]}
action("request_recommendation", "loc.bm.temple", "choice.request_recommendation", recommendation,
       effects=[effect("set_campaign_fact", fact="fact.bm.temple_recommendation")],
       messages=[message("mara.recommendation"), message("document.recommendation")], speaker="actor.bm.mara", once=True,
       anchor="Quest and fact transitions / request recommendation; Scene and text selection / Temple full or partial")
action("ask_further_work", "loc.bm.temple", "choice.ask_further_work", refusal, messages=[message("mara.no_recommendation")], speaker="actor.bm.mara")
action("buy_potion", "loc.bm.temple", "choice.buy_potion", campaign("fact.bmu.admitted"),
       effects=[effect("use_service", service="service.bmu.potions"), effect("set_flag", flag="flag.bmu.potions_purchased", value=True)],
       speaker="actor.bm.mara", anchor="Services / Temple potions; Scene and text selection / first potion line")
scene("temple_recommendation", "loc.bm.temple", recommendation, actions=["request_recommendation"], speaker="actor.bm.mara")
scene("temple_refusal", "loc.bm.temple", refusal, actions=["ask_further_work"], speaker="actor.bm.mara")
scene("temple_potions_first", "loc.bm.temple", all_of(campaign("fact.bmu.admitted"), flag("potions_purchased", False)),
      paragraphs=["mara.potions"], actions=["buy_potion"], speaker="actor.bm.mara")
scene("temple_potions_repeat", "loc.bm.temple", all_of(campaign("fact.bmu.admitted"), flag("potions_purchased", True)),
      actions=["buy_potion"], speaker="actor.bm.mara")

for loc in ["loc.bm.temple", "loc.bmu.gate"]:
    suffix = loc.split(".")[-1]
    action("read_recommendation_" + suffix, loc, "choice.read_recommendation", campaign("fact.bm.temple_recommendation"),
           messages=[message("document.recommendation")], anchor="UNDERCASTLE.md section 1 / letter is readable knowledge; Scene and text selection")
    scene("read_recommendation_" + suffix, loc, campaign("fact.bm.temple_recommendation"), actions=["read_recommendation_" + suffix])

for who, loc in [("ilvaren", "gate"), ("wenna", "dax")]:
    action("leave_" + loc, "loc.bmu." + loc, "choice.leave", speaker="actor.bmu." + who,
           anchor="Quest and fact transitions / Leave never refuses; Scene and text selection")
scene("gate_no_letter", "loc.bmu.gate", campaign("fact.bm.temple_recommendation", False),
      paragraphs=["ilvaren.no_letter"], actions=["leave_gate"], speaker="actor.bmu.ilvaren")
scene("gate_first_offer", "loc.bmu.gate", all_of(campaign("fact.bm.temple_recommendation"), quest("chart", "unavailable")),
      paragraphs=["ilvaren.offer"], actions=["accept_commission", "leave_gate"], speaker="actor.bmu.ilvaren",
      on_talk=[transition("chart", ["unavailable"], "offered")], anchor="Quest and fact transitions / chart offered on first conversation")
scene("gate_offered", "loc.bmu.gate", all_of(campaign("fact.bm.temple_recommendation"), quest("chart", "offered")),
      paragraphs=["ilvaren.offer"], actions=["accept_commission", "leave_gate"], speaker="actor.bmu.ilvaren")
action("accept_commission", "loc.bmu.gate", "choice.accept_commission", all_of(campaign("fact.bm.temple_recommendation"), quest("chart", "offered")),
       effects=[transition("chart", ["offered"], "active"), transition("papers", ["unavailable"], "active"), effect("set_campaign_fact", fact="fact.bmu.admitted")],
       messages=[message("ilvaren.warning_novice", {"op": "party_level_below", "level": 2}), message("ilvaren.accepted")],
       speaker="actor.bmu.ilvaren", once=True, anchor="Quest and fact transitions / accept commission; Scene and text selection / novice warning")

for status, minimum, maximum, label in [("full", 6, 6, "report_full"), ("partial", 1, 5, "report_partial"), ("abandoned", 0, 0, "abandon")]:
    effects = [transition("chart", ["active"], status)]
    if status != "abandoned":
        effects.append(effect("claim_reward", event="reward.bmu.chart", variant=status))
    action("report_" + status, "loc.bmu.gate", "choice." + label,
           all_of(quest("chart", "active"), fact_count(minimum, maximum)), effects=effects,
           messages=[message("ilvaren." + status), message("ilvaren.breach", observed("chapel")), message("ending." + status)],
           speaker="actor.bmu.ilvaren", confirmation="warning.partial" if status == "partial" else "warning.abandon" if status == "abandoned" else None,
           once=True, anchor="Quest and fact transitions / report and abandon; Scene and text selection / Settlement")
action("deliver_papers", "loc.bmu.gate", "choice.deliver_papers", all_of(quest("papers", "active"), source_state("carried")),
       effects=[effect("consume_source", source="source.bmu.papers"), transition("papers", ["active"], "delivered"),
                effect("claim_reward", event="reward.bmu.papers", variant="delivered")],
       messages=[message("ilvaren.papers")], speaker="actor.bmu.ilvaren", once=True,
       anchor="Quest and fact transitions / deliver papers independent of chart status")
scene("gate_active", "loc.bmu.gate", quest("chart", "active"),
      actions=["report_full", "report_partial", "report_abandoned", "leave_gate"], speaker="actor.bmu.ilvaren")
scene("gate_settled", "loc.bmu.gate", quest("chart", "full", "partial", "abandoned"),
      paragraphs=["ilvaren.repeat"], actions=["leave_gate"], speaker="actor.bmu.ilvaren")
scene("gate_papers", "loc.bmu.gate", all_of(quest("papers", "active"), source_state("carried")),
      actions=["deliver_papers"], speaker="actor.bmu.ilvaren")

for which in ["quality", "buyback"]:
    action("ask_" + which, "loc.bmu.dax", "choice.ask_" + which, messages=[message("wenna." + which)], speaker="actor.bmu.wenna")
scene("dax", "loc.bmu.dax", paragraphs=["wenna.welcome"], actions=["ask_quality", "ask_buyback", "leave_dax"], speaker="actor.bmu.wenna")

for room in rooms:
    prerequisites = [observed(room, False)]
    if room in ["ossuary", "gallery", "study", "pens"]:
        prerequisites.append(light(10))
    if room in ["ossuary", "pens"]:
        prerequisites.append(encounter(room, "combat"))
    if room == "chapel":
        prerequisites.append(any_of(encounter("loyalists", "combat"), encounter("loyalists", "departed")))
    effects = [effect("learn", fact="observation.bmu." + room)]
    messages = [message("observation." + room)]
    if room == "pens":
        effects.append(effect("inspect_cache", cache="cache.bmu.pens"))
        messages.append(message("cache.found", {"op": "cache_revealed", "cache": "cache.bmu.pens", "value": True}))
    action("chart_" + room, "loc.bmu." + room, "choice.chart", all_of(*prerequisites), rounds=10, effects=effects,
           messages=messages, once=True, anchor="Quest and fact transitions / room chart rules; Traps and the strongbox / cache.bmu.pens")
    scene("chart_" + room, "loc.bmu." + room, all_of(*prerequisites), actions=["chart_" + room], anchor="Quest and fact transitions / room chart rules")
    scene("charted_" + room, "loc.bmu." + room, observed(room), paragraphs=["observation." + room],
          anchor="Quest and fact transitions / observations; UNDERCASTLE.md section 10 / revisits persist")

for which in ["ossuary", "pens", "loyalists"]:
    loc = "loc.bmu." + ("chapel" if which == "loyalists" else which)
    action("attack_" + which, loc, "choice.attack_" + which, encounter(which),
           effects=[effect("start_encounter", encounter="encounter.bmu." + which)], confirmation="warning.attack_" + which,
           anchor="Encounters and exact rules / explicit confirmed attacks and precombat withdrawal")
    action("resolve_" + which, loc, "choice.attack_" + which, encounter(which),
           effects=[effect("resolve_encounter", encounter="encounter.bmu." + which, method="combat")],
           trigger="combat_resolved", callback=which, anchor="Encounters and exact rules / combat resolution, reward event and per-actor outcomes")
    action("withdraw_" + which, loc, "choice.withdraw", encounter(which),
           anchor="Encounters and exact rules / precombat withdrawal always available; undead do not pursue")
    if which != "loyalists":
        scene(which + "_guarded", loc, encounter(which), actions=["attack_" + which, "withdraw_" + which])
action("let_leave", "loc.bmu.chapel", "choice.let_leave", encounter("loyalists"),
       effects=[effect("resolve_encounter", encounter="encounter.bmu.loyalists", method="departed")],
       messages=[message("sefton.departing")], speaker="actor.bmu.sefton", once=True,
       anchor="Encounters and exact rules / loyalists depart with gear and same event; Scene and text selection / chapel")
scene("chapel_occupied", "loc.bmu.chapel", encounter("loyalists"), paragraphs=["sefton.first"],
      actions=["let_leave", "attack_loyalists", "withdraw_loyalists"], speaker="actor.bmu.sefton")

action("search_gallery", "loc.bmu.gallery", "choice.search_gallery", light(10), rounds=10,
       effects=[effect("search_trap", trap="trap.bmu.statue")],
       messages=[message("search.nothing", found("statue", "glyph", False)), message("search.glyph", found("statue", "glyph")), message("search.plate", found("statue", "plate"))],
       anchor="Traps and the strongbox / statue repeatable search and discovery thresholds")
for method, tier, result in [("deface", "glyph", "defaced"), ("wedge", "plate", "wedged")]:
    action(method, "loc.bmu.gallery", "choice." + method, all_of(armed("statue"), found("statue", tier)), rounds=10,
           effects=[effect("disarm_trap", trap="trap.bmu.statue", method=method)],
           messages=[message("statue." + result, armed("statue", False))],
           anchor="Traps and the strongbox / statue permanent no-roll disarms and consumed spike")
scene("gallery_actions", "loc.bmu.gallery", actions=["search_gallery", "deface", "wedge"])

action("take_papers", "loc.bmu.study", "choice.take_papers", all_of(light(), quest("papers", "active"), source_state("available")),
       effects=[effect("take_source", source="source.bmu.papers")],
       anchor="Traps and the strongbox / item.bmu.papers visible in light, no roll, transferable source")
scene("papers_present", "loc.bmu.study", all_of(light(), source_state("available")), paragraphs=["papers.found"], actions=["take_papers"],
      anchor="Scene and text selection / Study papers line while uncollected")
action("search_box", "loc.bmu.study", "choice.search_box", all_of(light(10), box_open(False)), rounds=10,
       effects=[effect("search_trap", trap="trap.bmu.needle")],
       messages=[message("box.search_nothing", found("needle", "needle", False)), message("box.needle_found", found("needle", "needle"))],
       anchor="Traps and the strongbox / repeatable box search")
action("disarm_needle", "loc.bmu.study", "choice.disarm_needle", all_of(light(10), box_open(False), armed("needle"), found("needle", "needle")), rounds=10,
       effects=[effect("disarm_trap", trap="trap.bmu.needle", method="tools")],
       anchor="Traps and the strongbox / selected hero tool disarm and failure triggers needle")
action("pick_lock", "loc.bmu.study", "choice.pick_lock", all_of(light(10), box_open(False)), rounds=10,
       effects=[effect("pick_lock", container="container.bmu.strongbox")],
       messages=[message("box.picked", box_open(True)), message("box.pick_failed", box_open(False)), message("box.contents", box_open(True))],
       anchor="Traps and the strongbox / repeatable lock pick triggers armed needle first and opening contents")
action("force_box", "loc.bmu.study", "choice.force_box", all_of(light(100), box_open(False)), rounds=100,
       effects=[effect("force_container", container="container.bmu.strongbox")],
       messages=[message("box.forced", box_open(True)), message("box.contents", box_open(True))],
       anchor="Traps and the strongbox / ten-minute force; Recovery and acceptance / checkpoint before forcing commit")
scene("study_box", "loc.bmu.study", all_of(light(), box_open(False)), actions=["search_box", "disarm_needle", "pick_lock", "force_box"])

# Minimal block-style YAML emitter: quoted JSON strings are YAML strings.
# This performs serialization, not schema/semantic validation or feedback.
def scalar(value):
    return json.dumps(value, ensure_ascii=False)

def emit(value, indent=0):
    pad = " " * indent
    lines = []
    if isinstance(value, dict):
        for key, item in value.items():
            if isinstance(item, (dict, list)) and item:
                lines.append(pad + key + ":")
                lines.extend(emit(item, indent + 2))
            else:
                lines.append(pad + key + ": " + scalar(item))
    elif isinstance(value, list):
        for item in value:
            if isinstance(item, (dict, list)) and item:
                nested = emit(item, indent + 2)
                lines.append(pad + "- " + nested[0][indent + 2:])
                lines.extend(nested[1:])
            else:
                lines.append(pad + "- " + scalar(item))
    return lines

notice = "This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode."
OUT.joinpath("candidate.yaml").write_text("# " + notice + "\n" + "\n".join(emit(candidate)) + "\n", encoding="utf-8", newline="\n")
print("Wrote run-01/candidate.yaml")
