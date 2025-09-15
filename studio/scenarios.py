from studio.schema import Scenario, ProductSpec, WorkforceSpec, CapacitySpec, DemandSpec, ExtraSpec

# workforce → capacity will be derived from this
workforce = WorkforceSpec(
    regular_hours_per_day=8,
    workers=50,
    days_per_period={"Spring": 30, "Summer": 25}
)

# define products
products = {
    "frypan": ProductSpec(
        material_cost=7.0,
        prod_time=2.0,
        holding_cost=0.4,
        backorder_cost=3.0,
        capacity_group="pressA"
    ),
    "saucepan": ProductSpec(
        material_cost=8.0,
        prod_time=2.0,
        holding_cost=0.3,
        backorder_cost=3.5,
        capacity_group="pressB"
    )
}

# build the scenario
scenario = Scenario(
    periods=["Spring", "Summer"],
    products=["frypan", "saucepan"],
    products_params=products,
    demand=DemandSpec(
        demand={
            "Spring": {"frypan": 120, "saucepan": 100},
            "Summer": {"frypan": 140, "saucepan": 110}
        }
    ),
    capacity=CapacitySpec(
        capacity={
            # compute from workforce
            "Spring": {"pressA": workforce.regular_hours_per_day * workforce.workers * workforce.days_per_period["Spring"],
                       "pressB": workforce.regular_hours_per_day * workforce.workers * workforce.days_per_period["Spring"]},
            "Summer": {"pressA": workforce.regular_hours_per_day * workforce.workers * workforce.days_per_period["Summer"],
                       "pressB": workforce.regular_hours_per_day * workforce.workers * workforce.days_per_period["Summer"]}
        }
    ),
    extra=ExtraSpec(no_overtime=True, min_production={}, max_production={})
)