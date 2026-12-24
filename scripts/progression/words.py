"""Every line the player reads, in one place. Change the wording here; nothing else needs to change.

Words in {braces} are filled in by the engine; keep the ones you need, drop the ones you don't.
Preview with real days:  python scripts\\progression_preview.py   (writes notes\\plan_lines.md)
"""

W = {
    # ---- Headline: today in a few words (top of the airship card)
    "today.push":            "Push to {region}",
    "today.push.how":        "Start by {first}",
    "today.promote":         "Promote to {rank}",
    "today.promote.how":     "Hand in {items}",
    "today.prepare":         "Get ready for {rank}",
    "today.prepare.items":   "You still need {items}",
    "today.prepare.level":   "Reach level {level} first",
    "today.prepare.wait":    "You have everything. It opens {when}",
    "today.prepare.open":    "You have everything. Promote now",
    "today.nothing":         "Clear your next region",
    "today.nothing.how":     "Open the Map and take the furthest region you can enter",
    "lead.promote":          "promoting",
    "lead.bed":              "claiming the Bed",
    "lead.farm":             "farming",
    "lead.hold":             "leaving the Bed",
    "lead.gather":           "gathering",
    "lead.upgrade":          "upgrading",
    "lead.clear":            "pushing",

    # ---- Steps: what to do. A reason only where something depends on the step
    "step.promote":          "Promote to {rank}",
    "step.promote.how":      "Hand in {items}",
    "step.promote.capped":   "Hand in {items}. You're at the level cap, so you gain no XP until you do",
    "step.bed":              "Claim the Bed",
    "step.bed.how":          "{xp} XP is waiting",
    "step.bed.after":        "Now its {xp} XP isn't lost to the level cap",
    "step.hold":             "Leave the Bed until you promote",
    "step.hold.how":         "You're at the level cap, so XP you claim now is lost",
    "step.gather":           "Gather {what}",
    "step.gather.how":       "Spend your Stamina on it before you upgrade",
    "gather.rolla":          "Rolla",
    "gather.ore":            "ore",
    "gather.essence":        "Battle Essence",
    "step.gear":             "Upgrade all gear to +{plus}",
    "step.slots":            "Level all skill slots to {level}",
    "step.gear_first":       "Upgrade gear to +{plus}, then skills to {level}",
    "step.slots_first":      "Level skills to {level}, then gear to +{plus}",
    "step.upgrade.how":      "Use what you just gathered",
    "step.clear":            "Push up to {region}",
    "step.clear.one":        "1 region to clear",
    "step.clear.many":       "{n} regions to clear on the way",
    "step.farm":             "Farm {items}",
    "step.farm.how":         "About {kills} kills, {stamina} Stamina",
    "step.shortfall":        "Get {amount} more {item}",
    "why.blocked":           "Holds up your next step",

    # ---- Today's list: lost if skipped today
    "daily.vault":           "Claim the free 30 Stamina at the Vault",
    "daily.dungeon":         "Claim your Daily Dungeon rewards",
    "daily.arena":           "Use your 5 free Arena challenges",
    "daily.guild":           "Make your free Guild donation",
    "daily.crucible":        "Claim the Crucible of Hieromon reward",
    "daily.ascent":          "Challenge Fantasia Ascent once",

    # ---- Notices: only what is not on the lists above
    "notice.bed":            "Bed is {pct}% full",
    "notice.bed.how":        "Claim it, or new XP is lost",
    "notice.era":            "{era} opens {when}",
    "notice.era.sell":       "Sell rank-locked shards first",
    "notice.era.tools":      "Save your Mop-up tools until you promote",
    "notice.end":            "{event} ends at {time}",
    "notice.start":          "{event} starts today",
    "notice.start.how":      "Open it and claim what is free",

    # ---- What to do before an event ends
    "event.ScratchCard":     "Use your Scratch Cards tonight",
    "event.BingoActivity":   "Use your Bingo draws tonight",
    "event.BattlePass":      "Claim your rewards tonight",
    "event.Puzzle":          "Finish the open puzzle tonight",
    "event.ActivitySign":    "Sign in and claim the last reward",
    "event.SevenDayTask":    "Claim your rewards tonight",

    # ---- Goals
    "goal.rank":             "Reach {rank}",

    # ---- Used only when there is no day forecast (plain "what can I do now")
    "act.cart":              "Claim the Cart",
    "act.cart.how":          "{hours} h of Rolla, ore, Battle Essence and Chrono Sand",
    "act.dungeon":           "Run the Daily Dungeon",
    "act.dungeon.how":       "{n} reward attempts left",
    "act.stamina":           "Spend your Stamina",
    "act.stamina.how":       "{n} Stamina, on your furthest region",
    "act.tools":             "Use your Mop-up tools",
    "act.tools.how":         "They cost no Stamina and pay more after a promotion",
    "act.vault":             "Claim the free 30 Stamina",
    "act.vault.how":         "Vendor Booth, then Vault",
    "act.gear":              "Upgrade your gear",
    "act.gear.how":          "{refined} Refined Ore and {ore} Raw Ore to spare",
    "act.slots":             "Level your skill slots",
    "act.slots.how":         "{n} Battle Essence to spare",
    "act.relics":            "Level your relics",
    "act.relics.how":        "{n} Chrono Sand to spare",

    # ---- How to get something you are short of
    "get.cart":              "Claim the Cart: {hours} h of free {item}",
    "get.hammer.refined":    "Use {n} Iron Hammers in the Refined Ore realm",
    "get.hammer.ore":        "Use {n} Iron Hammers in the Ore realm",
    "get.pickaxe":           "Use {n} Gold Pickaxes in the Rolla realm",
    "get.shovel":            "Use {n} Sand Shovels in the Chrono Sand realm",
    "get.melt":              "Melt spare gear: 5 Refined Ore per Purple, 10 per Orange",
    "get.vault_ore":         "Buy {n} Refined Ore at the Vault for {n} Dawnium",
    "get.refresh":           "Refresh the General Store for {cost} Rolla and buy {item} on discount",
    "get.sell":              "Sell spare gear shards at the Trading Post",
    "get.wait_stamina":      "Wait about {hours} h for {n} Stamina",
    "get.wait":              "Collect {n} more {item} on the map",

    # ---- Time words
    "when.today":            "today",
    "when.tomorrow":         "tomorrow",
    "when.days":             "in {n} days",
}

# Events the engine may announce, with their in-game names. An event type that is not listed is never shown.
EVENTS = {
    "ScratchCard": "Lucky Scratch",
    "BingoActivity": "Lucky Bingo",
    "BattlePass": "Battle Pass",
    "Puzzle": "Puzzle Game",
    "ActivitySign": "Sign-in",
    "SevenDayTask": "7-Day Quest",
}

# Server day each era opens (T: TbRankKeepTimeInfo), and the name the player sees.
ERAS = [
    (4, "Elite Era"), (12, "Expert Era"), (47, "Champion Era"), (71, "Season Shop"), (114, "Master Era"),
    (215, "Paragon Era"), (316, "Saint Era"), (417, "Ethereal I Era"),
]


def say(key: str, **values) -> str:
    return W[key].format(**values)


def when(days: int) -> str:
    """0 -> today, 1 -> tomorrow, n -> in n days."""
    return say("when.today") if days <= 0 else say("when.tomorrow") if days == 1 else say("when.days", n=days)
