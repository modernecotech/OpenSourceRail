"""Source notes for the offline neighbourhood feeder model."""

from .book import num, money, price
from .feeder_publication import find, TRAVEL
from . import feeders as f
from .feeder_inputs import DUTY, POLICY, LICENCE


def write(folder, tables, policy, layouts):
    b = policy["baghdad"]
    u = policy["unit"]
    c = policy["counts"]
    city = b["commercial"]

    def scenario(label, roads=TRAVEL):
        return find(tables["networks"], network="Baghdad", roads=roads, scenario=label)

    a = scenario("Outer")
    d = find(tables["stages"], network="Order1", roads=TRAVEL, plan="Single")

    def line(x):
        return (
            f"| {x['network']} | {x['active']} / {x['stations']} | {money(x['operator_budget_m'])} | "
            f"{num(x['trial_added'])} | {money(x['trial_contribution_m'])} |"
        )

    detail = "\n".join(map(line, tables["concessions"]))
    (folder / "FEEDERS.md").write_text(f"""# Neighbourhood minibuses and rail journeys

[Read the Baghdad decision on page 7](../Iraqi-Railway-Company/Investor-brief.pdf#page=7) · [Explore the feeder map](Iraq_Feeder_Planner.html) · [Stage 1 funding](../Baghdad-stages/README.md)

Budget **${DUTY['daily_usd']} a day per station** for a complete {DUTY['hours']}-hour duty. Buy fuel, drivers, insurance, accessible vehicles, maintenance and spare cover in one contract. Quotes and site checks are outstanding. For Stage 1 in Baghdad, {d['active_sites']} of {d['sites']} stations have a return route in this search. Keep all {money(d['bus_cost_m'])} in the yearly budget. An extra {num(d['new_paid'])} paid rail journeys per day would leave {money(d['contribution_m'])} a year at maturity before changes to train service.

Download the HTML and open it locally in a modern browser with gzip decompression. It contains the city layers and every route. It opens on Baghdad Stage 1 with two-way route checks and one duty per station. The other railways and service options are separate comparisons. Inspect the station before testing prices. The calculator recomputes bus duties and contributions. It shows financing only when the inputs match a published cash model. Vehicle duties cover a day of service. Contracted spare vehicles are additional.

## What one minibus can earn

A {DUTY['seats']}-seat vehicle can run {u['cycles']} circuits in {DUTY['hours']} hours. That gives {u['seat_legs']} seat legs a day. Cap expected boardings at {u['legs']} and check peak loading. Allow {f.DEMAND['legs_per_journey']:.2f} feeder legs per linked trip, {f.DEMAND['additional']:.0%} genuinely additional demand and {f.COLLECT:.0%} collection. That gives {u['paid']:.1f} incremental paid journeys a day. At {price(f.FARE)} and {f.DAYS} sales days this brings ${num(u['fares_usd'])} for ${num(u['annual_usd'])} spent, or **${num(u['mature_usd'])}** at maturity. Break-even needs {u['minimum']} paid journeys a day, or {u['minimum_opening']} on a mature basis for first-year cover after ramp-up.

## Can a passenger get back home?

The original study supplied on 29 December 2026 identified {num(c['Initial']['all'])} routes. This includes {num(c['Initial']['full'])} in the 19 city and regional networks. Four overlapping openings and orders account for the balance. Of {num(c['choices'])} first choices in full networks, {num(c['warnings'])} have flags. {num(c['slow'])} miss the cycle at 15 km/h and {num(c['longer_stops'])} miss it with 20-second stops. These tests overlap.

- **Initial** reproduces the outward-only comparison on the original scope. Keep it for checking the supplied analysis.
- **Return** searches afresh in both directions, including nearer turnarounds. It finds {num(c['Return']['all'])} candidate pairs, {num(c['Return']['full'])} in full networks. It uses the active station lines, revised staffing and provision for reserves. Compare allocations within one cost basis. The difference between Initial and Return also includes changes to prices, service and funding.
- Inspect [routes and warnings](stations.csv), [vehicle assignments](duties.csv), [daily budgets](supply.csv), [rail capacity](line-checks.csv) and [transfer penalties](connections.csv). Drive the route at peak, confirm traffic restrictions, measure wheelchair boarding, kerb space, crossings and crowding. Replace straight-line pickup distances with surveyed paths. No route here is authorised.

## Separate full Baghdad network, including suburbs

Set aside {f.P["mobility"]["baghdad_spares"]:.0%} of the peak working fleet as reserve trains for Baghdad. Keep these sets in the maintenance and battery rotation.

At the full network midpoint, {num(b['paid'])} paid trips imply {num(b['trips'])} linked journeys before collection and {num(b['boardings'])} boardings after transfers. The [vehicle diagram](baghdad-runs.csv) assigns {city['active']} trainsets to both directions over {b['hours']} hours, including {num(b['runs'])} one-way runs and complete ring circuits. Buy {city['fleet']} in all. [Spare alternatives](baghdad-fleet.csv) carry the extra rolling stock, depot and renewal costs. Check [loads by period](baghdad-loads.csv) and retest T03 with only {b['minimum_turn_margin_s']:.1f} seconds of recovery above the minimum. Depot movements, junction conflicts and delay recovery still need a working timetable.

Serve the {a['priority_active']} viable outer sites first, then place remaining vehicles by marginal additional trips. At {f.DEMAND['walk_share']:.0%} uptake of the weighted walk market, this yields **{num(a['paid_total'])} paid trips** with {a['cover']:.3f}x cover at {price(f.FARE)} and no shops. The {num(b['gap_paid'])}-trip gap to the commercial target needs evidence. A partner plan needs {money(scenario("Partner")['outside_m'])} a year from other sources. [The network trials](networks.csv) price that exposure separately.

## Compare one concession at a time

These are changes at {price(f.FARE)} per paid fare. The margin is incremental rail receipts less bus costs. It excludes a larger railway or extra trains. The commercial plans pay for the entire station budget and already include feeder riders in their demand. Never add this income again. Central Euphrates replaces the individual Najaf, Karbala and Hillah proposals.

| Concession | Sites served | Annual budget | Extra paid trips/day | Annual margin |
|---|---:|---:|---:|---:|
{detail}

[Commercial accounts](concessions.csv) · [Survey sections only](openings.csv) · [Slower or dearer services](stress.csv) · [Feeder options on the same loans](stages.csv). Use the [commercial delivery account](../Baghdad-stages/README.md) for current costs and debt service.

## Reproduction and attribution

[Input policy](../feeders.toml) records the supplied archive digest, street and behavioural assumptions. [Basis](basis.json) binds each result to its railway geometry. Run `python3 -m cities.Iraq.publish --feeder-kit` to create `build/iraq-extracts/Iraq_Feeder_Model.zip`. The ZIP includes the two GeoJSON collections, station layouts, source extracts, annual cash ledgers and calculation tables. Run against this repository for the shared railway models and pinned population and street data. Rebuild geometry after changing a source layout or street input. Verify with `python3 -m cities.Iraq.feeder_geography --check` and `python3 -m cities.Iraq.publish --check` from the root.

{LICENCE} [Map attribution and licence](https://www.openstreetmap.org/copyright) · [WorldPop](https://www.worldpop.org/) · [Regional transport context]({POLICY['vehicles']}) · [World Bank transport report]({POLICY['market']}). These sources do not establish price, conversion, or a commitment from an operator.
""")
