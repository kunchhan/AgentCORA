from pydantic import BaseModel, field_validator, ValidationError, ConfigDict
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple, Literal, Any

# Pydantic schema for complex production planning 
class ProductParams(BaseModel):
    material_cost: float                 # $ per unit
    prod_time: float                     # hours per unit (processing time)
    holding_cost: float = 0.0            # optional $/unit/period
    backorder_cost: float = 0.0          # optional $/unit/period
    capacity_group: str = "default"      # map product to capacity group/machine

class PeriodDemand(BaseModel):
    # demand[period][product] = quantity
    demand: Dict[str, Dict[str, float]]

class CapacitySpec(BaseModel):
    # capacity[period][group] = hours available (or machine-minutes, etc.)
    capacity: Dict[str, Dict[str, float]]

class WorkforceSpec(BaseModel):
    regular_hours_per_day: float
    workers: int
    days_per_period: Dict[str, int]

class ExtraConstraints(BaseModel):
    # Use simple flags or structured constraints you’ll implement in MILP builder
    no_overtime: bool = True
    min_production: Dict[str, Dict[str, float]] = {}
    max_production: Dict[str, Dict[str, float]] = {}
    # e.g., setup or changeover approximations can be added later
    # precedence, lot-sizing, batching, etc.

#// Main scenario schema
class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid")
    periods: List[str]
    products: List[str]
    products_params: Dict[str, ProductParams]
    demand: PeriodDemand
    capacity: CapacitySpec
    workforce: Optional[WorkforceSpec] = None
    extra: ExtraConstraints = ExtraConstraints()

    @field_validator("products_params")
    @classmethod
    def check_products_params(cls, v, info):
        # ensure keys match products list
        products = info.data.get("products", [])
        missing = [p for p in products if p not in v]
        if missing:
            raise ValueError(f"Missing product params for: {missing}")
        return v

    @field_validator("demand")
    @classmethod
    def check_demand(cls, v, info):
        periods = info.data.get("periods", [])
        products = info.data.get("products", [])
        for t in periods:
            if t not in v.demand:
                raise ValueError(f"Missing demand for period: {t}")
            for p in products:
                if p not in v.demand[t]:
                    raise ValueError(f"Missing demand for {p} in period {t}")
        return v

    @field_validator("capacity")
    @classmethod
    def check_capacity(cls, v, info):
        periods = info.data.get("periods", [])
        for t in periods:
            if t not in v.capacity:
                raise ValueError(f"Missing capacity for period: {t}")
        return v