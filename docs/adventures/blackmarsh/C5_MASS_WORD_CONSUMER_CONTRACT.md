# Mass Healing Word consumer contract

Coordinator `/root`, 3 October 2026. This extends the reviewed G0-L helper with
ordinary owned casts. It does not certify earned advancement or a player route.
Canonical authority: Mass Healing Word p148, Disciple of Life p40, Regaining Hit
Points and Death Saving Throws, `rules/SRD_CC_v5.2.pdf`; root `NOTICE`.

| Field | Contract | Source |
| --- | --- | --- |
| SRD name, English label | Mass Healing Word | pdf |
| Section, filename | Mass Healing Word p148; rules/SRD_CC_v5.2.pdf | pdf |
| Machine id, reuse key | mass_healing_word; existing generic healing impact | common-sense |
| Kind, source, level | spell; Bard/Cleric list; level3 | pdf |
| Access | Life Domain5 always prepared; existing prepared/granted access owns admission | pdf |
| Cost, slot payment | Bonus Action; one actual represented level3 slot on legal confirmation | pdf |
| Concentration, duration, uses | no; instantaneous; limited by personal slots | pdf |
| Ritual | n/a; no ritual casting for this spell | pdf |
| Components | V; existing represented component policy, no invented material | pdf/user |
| Shape, origin | individually selected creatures; caster | pdf |
| Range, radius/length | 60ft; no radius/length | pdf |
| Sight, line of effect | creatures the caster can see; existing backend sight/path admission | pdf |
| Targets, friendly fire | living creatures including self, allies and enemies; no harm | pdf |
| Maximum | six distinct selected recipients; higher slots add healing, not recipients | pdf |
| Preview, cancel | backend target lists; existing multi-confirm and free cancel | common-sense |
| Resolution, DC, save, success, critical | automatic healing; all save/critical fields n/a | pdf |
| Dice, upcast, type | one common 2d4+spell modifier; +1d4 per effective rank above3; healing | pdf |
| Disciple | Life caster adds2+effective rank once to the common healing amount | pdf |
| Heal cap, temporary HP | each current missing-HP cap; temporary HP unchanged | pdf |
| Forced movement, conditions, terrain | none; actual zero-HP recovery only | pdf |
| Defenses, cover, ranged in melee | no damage defenses or attack Disadvantage; path/sight still applies | pdf |
| Full, blocked, partial | selected whole no-op refuses before RNG/spend; partial legal recipients receive zero | user |
| Wrong condition | n/a; no cure or condition removal beyond zero-HP recovery | pdf |
| Downed, dead | living zero-HP targets can recover; dead creatures excluded | pdf |
| Scenery, empty point | invalid; no spend | pdf |
| Multi-tile footprint | existing backend complete-target admission; no frontend range | common-sense |
| Own area, overlap, prior Concentration | no area/persist overlap; existing Concentration retained | pdf |
| Adventure tags | no reinterpretation as SRD conditions | common-sense |
| AI | existing AI does not choose this new heal; player casts only in this release | common-sense |
| Icon | reviewed dedicated source/public mass_healing_word icon | common-sense |
| Travel, impact, persist, caster pose | no travel; existing healing impact per recipient; no persist; attack pose reuse | common-sense |
| Diagnostic access | real diagnostic granted Units; does not bypass ordinary saved spell ownership | common-sense |

Current audit: slot3, strict paid/effective context, personal access, multi-confirm,
observer sight, HP recovery and queued healing playback already exist. The pure
G0-L helper owns printed healing arithmetic. Missing live catalog/dispatch,
selected-set no-op refusal and common multi-recipient resolution belong here.
Backend verification, real HUD/map inspection, persistence and earned-player
checks remain required. Authored measured gallery sight is separately pending;
legacy sight does not certify that acceptance gate.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
