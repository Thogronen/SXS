"""Declarative Action catalog for the progression engine (M2)."""
from dataclasses import dataclass, field
from typing import Dict, List
from .state import State, ORE, REFINED, BE, SAND, STAMINA
from .words import say


@dataclass
class Action:
    id: str
    label: str
    how: str
    time_hours: float = 0.0
    costs: Dict[int, float] = field(default_factory=dict)
    gains: Dict[int, float] = field(default_factory=dict)
    source: str = "T"
    can_do: bool = True
    note: str = ""


def action_catalog(s: State) -> List[Action]:
    """Return all currently relevant actions derived dynamically from State (no hardcoded daily checklist)."""
    acts: List[Action] = []

    if s.bed_xp > 0 and not s.at_level_cap:      # at the cap the XP would be wasted
        acts.append(Action(
            id="claim_bed",
            label=say("step.bed"),
            how=say("step.bed.how", xp=f"{int(s.bed_xp):,}"),
            gains={},
            source="T",
            can_do=True,
        ))

    if s.cart_stored_hours > 0:
        acts.append(Action(
            id="claim_cart",
            label=say("act.cart"),
            how=say("act.cart.how", hours=f"{s.cart_stored_hours:.0f}"),
            source="T",
            can_do=True,
        ))

    if s.daily_dungeon_remain > 0:
        acts.append(Action(
            id="daily_dungeon",
            label=say("act.dungeon"),
            how=say("act.dungeon.how", n=s.daily_dungeon_remain),
            source="T",
            can_do="daily_dungeon" not in s.dailies_done,
        ))

    if s.have(STAMINA) >= 5:
        acts.append(Action(
            id="spend_stamina",
            label=say("act.stamina"),
            how=say("act.stamina.how", n=int(s.have(STAMINA))),
            costs={STAMINA: s.have(STAMINA)},
            source="T",
            can_do=True,
        ))

    total_tools = sum(s.tools.values())
    if total_tools > 0:
        acts.append(Action(
            id="mop_up",
            label=say("act.tools"),
            how=say("act.tools.how"),
            source="T",
            can_do=True,
        ))

    acts.append(Action(
        id="vault_free_stamina",
        label=say("act.vault"),
        how=say("act.vault.how"),
        gains={STAMINA: 30},
        source="T",
        can_do=s.level >= 18 and "vault_free_stamina" not in s.dailies_done,
    ))

    # Dynamic affordability checks for upgrades
    if s.spare(REFINED) > 0:
        acts.append(Action(
            id="upgrade_gear",
            label=say("act.gear"),
            how=say("act.gear.how", refined=f"{int(s.spare(REFINED)):,}", ore=f"{int(s.spare(ORE)):,}"),
            costs={REFINED: min(s.spare(REFINED), 100)},
            source="T",
            can_do=True,
        ))

    if s.spare(BE) > 0:
        acts.append(Action(
            id="upgrade_skill_slot",
            label=say("act.slots"),
            how=say("act.slots.how", n=f"{int(s.spare(BE)):,}"),
            costs={BE: min(s.spare(BE), 1000)},
            source="T",
            can_do=True,
        ))

    if s.spare(SAND) > 0:
        acts.append(Action(
            id="upgrade_relic",
            label=say("act.relics"),
            how=say("act.relics.how", n=f"{int(s.spare(SAND)):,}"),
            costs={SAND: min(s.spare(SAND), 100)},
            source="T",
            can_do=True,
        ))

    return acts
