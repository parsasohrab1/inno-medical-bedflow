"""Deterministic aggregate surge scenario explorer, not an allocator."""
from bestflow.core.contracts import ModuleResult, ModuleStatus

def _count(v, name):
    if type(v) is not int or v < 0 or v > 1000000:
        raise ValueError(f"{name} must be an integer from 0 to 1000000")
    return v

def run(document):
    required={"staffed_beds","occupied_beds","daily_arrivals","daily_departures","horizon_days","scenarios"}
    if not isinstance(document, dict) or set(document) != required:
        raise ValueError("Expected staffed_beds, occupied_beds, daily_arrivals, daily_departures, horizon_days, scenarios")
    cap=_count(document["staffed_beds"],"staffed_beds")
    initial=_count(document["occupied_beds"],"occupied_beds")
    arrivals=_count(document["daily_arrivals"],"daily_arrivals")
    departures=_count(document["daily_departures"],"daily_departures")
    days=document["horizon_days"]
    if not cap or initial>cap or type(days) is not int or not 1<=days<=30:
        raise ValueError("Require positive staffed_beds, initial occupancy <= staffed, horizon_days 1..30")
    scenarios=document["scenarios"]
    if not isinstance(scenarios,list) or not 1<=len(scenarios)<=10:
        raise ValueError("scenarios must contain 1..10 entries")
    output=[]
    names=set()
    for i, spec in enumerate(scenarios):
        if not isinstance(spec,dict) or set(spec)!={"name","arrival_multiplier","capacity_delta"}:
            raise ValueError(f"scenarios[{i}] invalid shape")
        name=spec["name"]
        mult=spec["arrival_multiplier"]
        delta=spec["capacity_delta"]
        if not isinstance(name,str) or not 1<=len(name)<=60 or name in names:
            raise ValueError("Scenario names must be distinct and 1..60 chars")
        names.add(name)
        if type(mult) not in (int,float) or not 0<=mult<=5 or type(delta) is not int or not -cap<delta<=100000:
            raise ValueError("Invalid scenario multiplier or capacity_delta")
        capacity=cap+delta
        current=float(initial)
        series=[]
        for day in range(1,days+1):
            # Unserved demand stays in projected count: do NOT silently cap at capacity.
            current=max(0.0,current+arrivals*mult-min(current,departures))
            series.append({"day":day,"projected_occupied":round(current,2),
                           "staffed_beds":capacity,
                           "excess_over_capacity":round(max(0,current-capacity),2)})
        output.append({"name":name,"days_above_capacity":sum(x["excess_over_capacity"]>0 for x in series),
                       "peak_excess":max(x["excess_over_capacity"] for x in series),"trajectory":series})
    return ModuleResult.create(module="surge_lab",result_type="scenario",payload={
        "horizon_days":days, "scenarios":output},
        limitations=("Aggregate arithmetic what-if only; arrivals/departures assumed constant, no length-of-stay distribution.",
                     "Projected excess is unmet demand, not actual occupancy or admission recommendations.",
                     "No automated bed assignment, diversion or clinical decision-making.")).to_dict()
