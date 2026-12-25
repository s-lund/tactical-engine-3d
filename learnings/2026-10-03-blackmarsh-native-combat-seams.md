# Exact blocks must reach the real combat seams

Registering botanical blocks did not install them into district construction,
individual-turn recharge or the legacy v5 block lookup. Wire the real caller
to the v6 builder, retain its backend geometry through weapon queries, and use
the v6 lookup's legacy fallback. Reuse the existing typed attack rider so
critical Bite doubles both Piercing and Poison dice without a duplicate save
or damage event. Source: Giant Spider pp350–351, Awakened Tree p257 and Recharge
p254, rules/SRD_CC_v5.2.pdf; NOTICE.

DistrictSession.state returns a defensive copy. A test that changed that copy
and then executed an action still had the live session at its original hub.
Use ordinary accept/travel controls for the transaction test and reserve direct
state construction for explicitly labelled diagnostic helper tests.

This work includes material from the System Reference Document 5.2 (“SRD 5.2”) by Wizards of the Coast LLC, available at https://www.dndbeyond.com/srd. The SRD 5.2 is licensed under the Creative Commons Attribution 4.0 International License, available at https://creativecommons.org/licenses/by/4.0/legalcode.
