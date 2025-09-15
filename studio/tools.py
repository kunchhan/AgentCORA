from typing import Any, Dict, Mapping
from pydantic import ValidationError, TypeAdapter
from langchain_core.tools import tool  # <-- decorator
from .schema import Scenario  # <-- you forgot this import
import pulp as pl


@tool("validate_scenario", return_direct=False)
def tool_validate_scenario(scenario_like: Mapping[str, Any]) -> Dict[str, Any]:
    """Validate a production-planning scenario against the Pydantic schema."""
    try:
        scenario = TypeAdapter(Scenario).validate_python(dict(scenario_like))
        return {"ok": True, "scenario": scenario.model_dump()}
    except ValidationError as e:
        return {"ok": False, "errors": e.errors()}


@tool("solve_mip", return_direct=False)
def tool_solve_mip(scenario_like: Mapping[str, Any]) -> Dict[str, Any]:
    """Build & solve a basic multi-period, multi-product MILP with capacity groups."""
    try:
        scenario = TypeAdapter(Scenario).validate_python(dict(scenario_like))
    except ValidationError as e:
        return {"ok": False, "stage": "validate", "errors": e.errors()}
   

    T = scenario.periods
    P = scenario.products
    par = scenario.products_params
    demand = scenario.demand.demand
    capacity = scenario.capacity.capacity
    extra = scenario.extra

    # Model
    m = pl.LpProblem("ProductionPlanning", pl.LpMinimize)

    # Decision vars (continuous; switch to LpInteger if needed)
    x = pl.LpVariable.dicts("x", (T, P), lowBound=0)
    I = pl.LpVariable.dicts("I", (T, P), lowBound=0)
    B = pl.LpVariable.dicts("B", (T, P), lowBound=0)

    # Objective
    material_cost = pl.lpSum(par[p].material_cost * x[t][p] for t in T for p in P)
    holding_cost  = pl.lpSum(par[p].holding_cost  * I[t][p] for t in T for p in P)
    backorder_cost= pl.lpSum(par[p].backorder_cost* B[t][p] for t in T for p in P)
    m += material_cost + holding_cost + backorder_cost, "TotalCost"

    # Inventory balance: I_{t-1} + x_t - B_{t-1} - d_t = I_t - B_t
    for idx, t in enumerate(T):
        t_prev = T[idx - 1] if idx > 0 else None
        for p in P:
            lhs = ((I[t_prev][p] if t_prev else 0)
                   + x[t][p]
                   - (B[t_prev][p] if t_prev else 0)
                   - demand[t][p])
            m += lhs == I[t][p] - B[t][p], f"inv_bal_{t}_{p}"

    # Capacity by group per period
    groups: Dict[str, list] = {}
    for p in P:
        groups.setdefault(par[p].capacity_group, []).append(p)

    for t in T:
        for g, products_in_g in groups.items():
            rhs = capacity[t].get(g)
            if rhs is not None:
                m += pl.lpSum(par[p].prod_time * x[t][p] for p in products_in_g) <= rhs, f"cap_{t}_{g}"

    # Optional min/max production
    for t in T:
        for p in P:
            minp = extra.min_production.get(t, {}).get(p)
            maxp = extra.max_production.get(t, {}).get(p)
            if minp is not None:
                m += x[t][p] >= minp, f"minprod_{t}_{p}"
            if maxp is not None:
                m += x[t][p] <= maxp, f"maxprod_{t}_{p}"

    # Solve (optional time limit)
    status = m.solve(pl.PULP_CBC_CMD(msg=False))  # , timeLimit=30
    pulp_status = pl.LpStatus[status]

    # Prefer Optimal; change if you want to accept "Feasible"
    if pulp_status != "Optimal":
        return {"ok": False, "stage": "solve", "status": pulp_status}

    sol = {
        "status": pulp_status,
        "objective": pl.value(m.objective),
        "x": {t: {p: x[t][p].value() for p in P} for t in T},
        "I": {t: {p: I[t][p].value() for p in P} for t in T},
        "B": {t: {p: B[t][p].value() for p in P} for t in T},
    }
    return {"ok": True, "solution": sol}


@tool("check_feasibility_lb", return_direct=False)
def tool_check_feasibility(scenario_like: Mapping[str, Any]) -> Dict[str, Any]:
    """Crude lower bound check: required processing time vs available capacity per period."""
    try:
        scenario = TypeAdapter(Scenario).validate_python(dict(scenario_like))
    except ValidationError as e:
        return {"ok": False, "stage": "validate", "errors": e.errors()}

    T = scenario.periods
    P = scenario.products
    par = scenario.products_params
    demand = scenario.demand.demand
    capacity = scenario.capacity.capacity

    per_period = {}
    for t in T:
        req_time = sum(par[p].prod_time * demand[t][p] for p in P)
        cap_time = sum(capacity[t].values())
        per_period[t] = {"required_time": req_time, "total_capacity_time": cap_time}

    return {"ok": True, "feasibility_lb": per_period}


# Export list for ToolNode / llm.bind_tools
domain_tools = [tool_validate_scenario, tool_solve_mip, tool_check_feasibility]