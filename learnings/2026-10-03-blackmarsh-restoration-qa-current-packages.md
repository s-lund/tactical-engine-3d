# New diagnostic campaigns require the current registered package set

The initial Sorcerous Restoration QA fixture passed `readable_districts()` to
`PlayerCampaignSession.create`. That list includes the retired undercastle
version so stored campaigns can resume and migrate. Combining it with the
current version makes two packages declare the same defeat concession, and
the actual composer correctly rejected the new campaign.

The QA-only factory now passes `registered_districts()`. It retains the actual
composer, campaign store and player projection; no production check was
weakened. Ordinary travel, completed Short Rest, optional restoration and free
Finish then operated through the real UI. The fixture is explicitly synthetic
L5 evidence, not an earned player journey.

The harness also declares its exact `127.0.0.1` frontend origin. Opening
`localhost` triggered its expected CORS rejection. Use the returned frontend
URL and actual session/request/incarnation/revision headers when seeding a
diagnostic, then use the ordinary frontend transport for player actions.
