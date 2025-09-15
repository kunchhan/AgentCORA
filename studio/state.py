from typing_extensions import TypedDict, Literal
from typing import List, Optional, Dict, Any
from .schema import Scenario


# State schema ( Input schema) for production planning agent
class PPState(TypedDict, total=False):
    messages: List[Any]
    scenario: Scenario
    scenario_errors: Optional[str]
    model_json: Optional[Dict[str, Any]]
    solution: Optional[Dict[str, Any]]
    status: Literal["NEED_SCENARIO","VALIDATED","MODEL_BUILT","SOLVED","INFEASIBLE","ERROR"]