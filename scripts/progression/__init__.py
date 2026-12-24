"""Modular progression engine driving the SxS hub (`plan.json` contract)."""
from .state import State
from .actions import Action, action_catalog
from .resolver import ShortfallOption, ShortfallResolver
from .notices import Notice, generate_notices
from .season import SeasonEvaluator
from .plan import build_plan
from .forecast import Forecast, run_plans
from .bot import run_bot, compare_with_bot

__all__ = [
    "State",
    "Action",
    "action_catalog",
    "ShortfallOption",
    "ShortfallResolver",
    "Notice",
    "generate_notices",
    "SeasonEvaluator",
    "build_plan",
    "Forecast",
    "run_plans",
    "run_bot",
    "compare_with_bot",
]
