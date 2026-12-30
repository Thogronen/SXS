"""Every system inside the calculator, in dependency order (one that names another's ladder comes after it)."""
from . import rank, level, region, gear, skill, relic, cart, stamina, tools, daily, economy, season, power_systems, events_modes, chaos, achievements, boxes

INSIDE = [
    rank, level, region, gear, skill, relic, cart, stamina, tools, daily,
    economy, season, power_systems, events_modes, chaos, achievements,      # achievements count what all the others do
    boxes,                                                                  # opens what all the others gave
]

# Remaining items not yet modeled inside the LP (server-only or explicitly out of scope).
OUTSIDE = [
    "Paid-only gift packs and top-up bundles (except Monthly Pass flag)",
    "CN pioneer beta timed mail (MailClassId=1111) and community/survey/firework one-offs",
    "Un-tabled daily counts unless passed via CLI (--bounties-per-day, --plot-helps-per-day)",
    "Competitive ranking rewards beyond configured --rank-bracket (default 100)",
    "Cosmetic-only Astrological Season Honor Titles (TbAstrologicalSeasonTopAwardInfo)",
    "Minigame manual execution scores (assumed cleared when in events table)",
]
