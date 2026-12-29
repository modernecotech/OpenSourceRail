# OpenSourceRail platform guide

**Scope of this guide.** The detailed platform history below follows the v0.6
passive-wheel development reference. The [v0.6 engineering dossier](design-engine/current/README.md)
records that reference's open propulsion choice. The earlier integrated
calculations remain available for historical verification at their own revisions. Motor, service and civil examples retain their original
candidate identities and evidence limits.

The [30 km digital reference](reference-v07/README.md) supplies the separate
powered-wheel engineering and cost basis. The [v0.7.2 release](releases/v0.7.2/README.md)
records the Baghdad Airport opening timetable, traction study and supplier
dossier. The [later Airport prototype](../cities/Baghdad/engineering/prototype/README.md)
carries a frame revision on the earlier 12 km schematic and its own feeder, cost and first-article
records. The [current Airport audit](../cities/Baghdad/engineering/simulation/AUDIT-RESULTS.md) covers the revised 17.46 km study. The [engineering status](ENGINEERING-STATUS.md) and [book](BOOK.md)
link the current design records and open interfaces.

This guide preserves the detailed platform, engineering, delivery and research explanation. For the shorter introduction and practical starting points, see the [project README](../README.md). Current numerical results and evidence status belong to the linked source-bound publications.

OpenSourceRail develops affordable urban rail and the open tools needed to **plan, design, procure, manufacture, construct, operate, maintain and renew it**. The aim is to retain design authority, software, fabrication, integration and repair capability in-country, with competitive sourcing of specialist components.

**Historical v0.6 research used a station-powered freewheeling railway:** lightweight comfort cars run on passive steel-wheel bogies and conventional rails on precast concrete structures. Station-side propulsion is compared under candidate-specific designs; the vehicle retains passive reaction elements for LIM research alongside mechanical launch alternatives. Normal-service traction motors, traction batteries and levitation magnets are absent from the train; passenger services, essential power, protection and independent brakes remain.

The wider project encompasses city planning, CAD/BIM, manufacturing, business execution, equipment supervision and open controls. The current main-branch Workbench exposes planning proposals, candidate engineering and delivery records; business and supervision functions require separate configuration, and complete city delivery remains open. **The railway is a research and prototype design, without manufacturing or operating release.**

**The transport goal leads the search.** The current vehicle, station propulsion, formation, guideway and service are revisable reference choices. Alternative propulsion, shorter or articulated vehicles, running gear, alignments, manufacturing methods and other transport comparators remain open when they address the same passenger needs. The [open approach policy](../engineering/outline/transport-goal.toml) retains unfamiliar concepts as research proposals, calls for their own complete models and costs, and limits any “best” claim to the alternatives actually evaluated. Safety and accessibility remain mandatory.

**Propulsion research:** The [station regenerative capture and mechanical-launch plan](design-engine/station-regenerative-launch/README.md) compares sprung contacts, hydraulic or flywheel storage, controlled forward release, wayside rollers and compact acceleration. Its executable Rust screen compares recovery energy, storage, grade and booster demands at variable speeds. This is an **outline-stage research family**. Speed, powered length, acceleration, headway and whole-life cost must follow passenger requirements; no installed propulsion system is selected.

**Start here:** [how the whole system works](#from-a-city-brief-to-a-working-railway) · [illustrated reader](../OpenSourceRail-Book.pdf) · [project overview](open-source-rail-overview.md) · [current platform capabilities](capabilities/README.md) · [selected development reference and open evidence](design-engine/current/README.md) · [sourcing and cost evidence](design-engine/sourcing/README.md) · [city designs and maps](../cities/catalogue/README.md) · [roadmap](ROADMAP.md).

![OpenSourceRail v0.6 proposed wheel-supported train at a compact elevated station](images/v06/v06-hero-elevated-station.webp)

*Architectural concept: a lightweight wheel-supported train, roof solar, conventional rails, repeatable precast beams and an accessible elevated station. [Inspect the engineering models](engineering-models/README.md). The illustration communicates the design intent; geometry, installed equipment and physical qualification follow the candidate records.*

## Why OpenSourceRail

- **Build useful capability locally.** Develop concrete precasting, structural fabrication, GFRP panels, interiors, winding, wiring, assembly, inspection and maintenance alongside the railway. Qualify local suppliers rather than assuming every component can already be made locally.
- **Keep ownership of the design and information.** Open software, drawings, interfaces, component identities and maintenance records let an owner change suppliers and repair equipment without depending on one closed turnkey provider.
- **Simplify the complete installed system.** Compare vehicle mass, bogies, station power, beams, piers, foundations, equipment, factory tooling and erection together. A cheaper train that requires more expensive stations is not automatically a cheaper railway.
- **Serve constrained urban corridors.** Mostly elevated, prefabricated construction and compact stations aim to reduce surface occupation and site disruption. Land, utilities, buildings, ground conditions, drainage, access and evacuation still govern each route.
- **Offer comfortable, frequent travel.** The reference prioritises seated accommodation and wheelchair spaces; frequency is optimised against demand, with a two-minute comparison case retained. Capacity, dwell, safe separation, transfers and whole-system cost must be evaluated together.

Local content means **origin-traced domestic value added**, not the address of a distributor. Imported cells, semiconductors, bearings, sensors, materials and machinery retain their actual origin. No local-content percentage or cost saving is established until the installed BOM, processes and supplier evidence support it.

## Three connected products

| Product | Purpose | Present boundary |
|---|---|---|
| Design and delivery tools | City inputs, design alternatives, engineering evidence, quantities, procurement, manufacturing and project records | Current main-branch Workbench, planning editor, candidate exports and integration components; complete city-specific delivery remains open |
| Reference railway and manufacturing system | Lightweight vehicles, stations, civil works, tooling, assembly and repair methods | v0.6 passive-wheel development reference plus the separate v0.7 powered-wheel digital cost reference and Baghdad planning candidate; physical equipment qualification remains open |
| Open GoA4 control software | ATP, interlocking, station-led dispatch, train supervision and fault response | Rust research software, simulation and formal/method checks; no live railway or safety approval |

The [first adoption path](first-adoptable-product.md) describes the current planning and engineering interfaces, candidate delivery drafts and separately configured business and supervision integrations. Owners can use them to organise research and review before a train is qualified; they do not provide a live railway operating interface.

## From a city brief to a working railway

**The intended end-to-end loop is: define the transport need → generate competing designs → calculate and test them → plan their manufacture and construction → estimate complete costs → revise and compare → approve, build and operate.** Every revision should flow through the *same* vehicle, station, civil, factory, service and financial models. A change to a panel, bogie, beam, winding or service assumption must automatically update all affected quantities, analyses, tasks and costs.

| Stage | What the platform should do | Output and next decision |
|---|---|---|
| **1. Define the remit** | Record city geography, passengers, station locations, comfort, speed, climate, accessibility, safety, local manufacturing capability and target cost | One versioned requirements and site scenario; distinguish mandatory requirements from preferences |
| **2. Generate alternatives** | Explore vehicle materials/shapes, structures, bogies, propulsion, stations, beams, foundations and production methods—not just small parameter changes | Several fully identified competing physical candidates |
| **3. Detail and check** | Produce CAD/BIM, part-by-part installed BOM, weight/CG/inertia, joints, service routes and manufacturing interfaces; run structural, motor, braking, thermal and fault models | Explicit pass, fail or missing-evidence records for every candidate |
| **4. Repair and iterate** | On failure, revise geometry, material, component, assembly method or entire architecture; rerun dependent calculations without relaxing safety requirements | New candidate generations with ancestry and Pareto comparisons |
| **5. Calculate build costs** | Derive gross material quantities, labour/process hours, machine time, tooling and QA from each design; use dated rates or declared engineering assumptions even where no quote exists | Low/base/high factory, delivered, installed and whole-life **planning estimates**, with confidence and exclusions |
| **6. Plan production and construction** | Generate EBOM/MBOM, assembly order, precast and vehicle factory throughput, workstations, crews, inspections, haulage, cranes/launchers and site sequence | Capacity, workforce, construction duration and cashflow scenarios |
| **7. Review and execute** | Compare equal-service candidates and independently check the preferred design; prepare procurement, production, project, QA and training records in ERPNext/Frappe HR | Reviewed handoffs; purchasing, fabrication, installation and commissioning require human approval |
| **8. Operate and improve** | Integrate approved equipment, GoA4 protection, FUXA monitoring, maintenance, serial records and actual measured hours/consumption | Real performance and cost evidence fed back into new design revisions |

**This is the target workflow, not a claim that every stage is already commissioned.** The current generator, engineering Workbench, component registry, numerical models and preliminary manufacturing/cost outputs cover much of stages 2–5. City-specific production schedules, site-validated quantities, physical proof, approved business transactions and operating integration remain incomplete. See the [step-by-step cost and delivery implementation plan](design-engine/model-based-cost-and-delivery.md).

A failed design is not the end of the process. The coordinator should diagnose *why* it failed, propose a larger change where necessary, and rerun that candidate through weight, simulation, factory work, construction and whole-life economics. Missing prices can trigger calculated estimate ranges; missing safety-critical physical evidence must still block physical approval.

Candidate completion is reported in three separate levels: **simulation complete** for a named scope with measured or explicitly assumed inputs; **engineering validated** with credible physical evidence and independent review; and **approved for manufacture or operation** under the applicable safety, accessibility and release requirements. A completed provisional cost scenario does not imply an integrated journey simulation, engineering validation or release. The current counts and evidence rules are in the [coordinated railway report](design-engine/coupled-railway/README.md).

The separate [conditional P1 journey study](design-engine/conditional-journey-study/README.md) runs low/base/high assumed force maps through the reduced journey model for the 28 coordinated campaign variants and the exact selected v0.6 vehicle. The selected vehicle keeps its physical identity while its P1 route remains a separate evaluation. These cases are assumption-only; they do not change the coordinated report's count of completed physical journeys.

Structural refinement is tracked against the exact candidate, loads, mesh, solver and resource request. Completed, failed and nonconverged executions remain inspectable in the [coordinated engineering report](design-engine/coupled-railway/README.md); solver completion and mesh agreement alone do not qualify the structure.

The [selected vehicle mass reserve sensitivity](design-engine/mass-reserve-sensitivity/current/README.md) turns the existing positive mass-account residuals into provisional low/base/high tare scenarios by replacing each residual once. It does not label the vehicle's installed mass complete.

## v0.6 development basis

[development-baseline.toml](../engineering/development-baseline.toml) selects one reference vehicle, body and running gear, with a passive interface for propulsion comparisons; it does not select an installed propulsion system. Research alternatives receive separate identities and do not silently replace it.

| Design choice | Reference basis |
|---|---|
| Formation | Six 17 m cars; approximately 104.5 m including gaps |
| Comfort | 44 fixed seats + two wheelchair places/car; 276/train; no planned standing |
| Layout | Four abreast where structure permits, wall benches at doors; two passenger doors on one side |
| Body | Aluminium/GFRP architecture, sandwich floor/roof, lightweight benches and glazing |
| Running gear | Twelve unpowered two-axle bogies: 24 axles, 48 wheels |
| Propulsion interface | Passive aluminium secondary on each car for LIM comparisons; installed architecture and powered length remain candidate-specific |
| Ordinary guideway | Conventional rails and fastenings on precast concrete; box, twin-beam and U-beam comparisons |
| Services | Flush solar roof and a separately sized auxiliary battery; HVAC, doors, ATP and emergency loads remain |
| Automation | Station-led GoA4 architecture, continuous onboard ATP and independent mechanical brakes |
| Network | Passenger transfers between fixed lines; no mainline switches, with depot exceptions explicit |
| Reference service case | 72 km/h, 0.4 m/s² acceleration, 0.6 m/s² service deceleration, 35 s dwell, 120 s target headway |
| Capacity arithmetic | 8,280 passengers/hour/direction at 30 departures/hour; protected headway remains unqualified |

The normal passenger cap is a comfort and load-management choice; it does not remove crowd, evacuation or accidental-load checks. Structural checks retain a 160-person/car crowd-load control case. One-sided doors require compatible platforms, accessible boarding and emergency exits. Any change to propulsion, formation or passenger loading is a separate candidate whose mass, energy, vehicle, civil, factory and service effects must be evaluated together.

Loss of station propulsion leaves the vehicle supported on its wheels. Independent braking must remain available, and a train stopped outside a powered zone needs a protected recovery/towing and evacuation arrangement. Walkway removal or a proposed escape device is not treated as approved.

A separate [practical launch comparison](design-engine/practical-launch/README.md) applies the same 1.5 km and 2 km analytical route matrix to 12 station-LIM, wheel, roller, cable and gravity concepts. It exposes required effort, peak mechanical power, route bounds and open force-map, thermal, stopping, recovery, grid and headway evidence; it does not produce a physical journey. These comparisons do not choose an active installed propulsion system.

**The active baseline selects a wheel-supported vehicle reference, not an installed propulsion system.** Propulsion architecture, powered geometry, acceleration, braking and headway are candidate-specific design variables. Neither the former 900 m shared-winding allocation nor the separate 100 m experiment is a prescribed installation.

Start with passenger demand, waiting/journey limits, accessible stations and protected operation. Generate and compare compact LIM sections, common-drive rollers, cable/capstan launch, distributed wayside supply, onboard traction, hybrids or another explicitly modelled approach. Each needs its own vehicle/interfaces, installed quantities, force and thermal model, independent stopping/recovery provisions, manufacturing route and whole-life cost. An unfamiliar idea is a valid research proposal; a real physical contradiction requires revision.

Kinematic acceleration distance is not motor length. The [candidate-specific layout model](../engineering/station_rail/propulsion_layout.py) requires explicit sections and counts whole modules or declared tails, directions, joints and electrical branches. No missing length becomes zero or falls back to another fixed installation. The [30 km demand-led outline](design-engine/demand-outline/README.md) compares calculated concepts under common transport requirements; force-map, structural, thermal, braking and prototype evidence remain separate engineering work.

The current [candidate export manifest](design-engine/current/exports/manifest.json) and [coupled delivery index](design-engine/coupled-railway/delivery-index.json) expose candidate-bound CAD/IFC, engineering BOM, manufacturing, procurement, assembly and controls records. `./osr twin export` inspects these outputs. They do not establish complete installed equipment, a physically supported journey, approved production instructions or operating acceptance. The [cost and delivery model](design-engine/model-based-cost-and-delivery.md) calculates provisional factory, delivery, installation and lifecycle ranges when supplier quotes are unavailable; assumptions, uncertainty and evidence status remain attached.

### The railway in pictures

| Passenger-focused lightweight car | Local modular vehicle assembly |
|---|---|
| ![Proposed v0.6 passenger cabin with seated accommodation, an accessible door zone and wheelchair provision](images/v06/v06-cabin.webp) | ![Workshop assembly concept with body, roof, doors, glazing, seating and passive bogies](images/v06/v06-assembly.webp) |
| Seated comfort, level circulation, wheelchair provision, lighting and HVAC remain part of the vehicle. Detailed seating and accessibility come from the controlled layout. | Modular shells, doors, glazing, service systems and running gear support repeatable offsite assembly, inspection and repair. |
| **Precast guideway construction** | **Station LIM comparison** |
| ![Crane placing a precast rail beam onto elevated piers beside an urban corridor](images/v06/v06-viaduct-construction.webp) | ![Concept cutaway of passive wheel bogies and an aluminium secondary between two wayside LIM primaries](images/v06/v06-wayside-lim-cutaway.webp) |
| Repeated spans, conventional running rails and planned access aim to simplify construction. Lifting and temporary stability require site-specific engineering. | A passive aluminium fin provides an interface for a LIM alternative. Mechanical launch and other propulsion approaches remain open; the picture selects no installed motor or powered length. |

![Station LIM comparison showing launch, freewheeling, receiving and independent protected stopping](images/v06/v06-launch-to-arrival.svg)

*These original concept renders complement the CAD-based models below. They are illustrations, not accepted engineering geometry. The [illustration brief and original files](images/v06/README.md) retain their provenance. The schematic explains a LIM comparison; propulsion, speed, powered length, braking and headway remain candidate-specific.*

### See how it is built and propelled

The [3D engineering gallery](engineering-models/README.md) connects the mechanical layout to construction and fabrication. Each image comes from explicit geometry, with **rotatable STL, coloured GLB, editable FreeCAD and STEP models**, source identities and export checks.

![Exploded 3D assembly of the source 17 m vehicle, with roof, seating, doors, passive bogies and proposed shop fixtures](engineering-models/images/vehicle-fabrication.webp)

*The parametric vehicle model preserves all 2,482 located source parts. Render-only separation reveals the assemblies; downloadable CAD retains source positions. Located stock is distinct from complete installed mass and physical qualification.*

| Capture braking energy | Launch and accelerate under control |
|---|---|
| [![Paired cable arrestor drums, hydraulic vessels, isolation, cooling and controls](engineering-models/images/arrestor-storage.webp)](engineering-models/README.md#controlled-capture-and-station-energy-storage) | [![Guided launch shuttle, coupling interface and optional capstan booster drive](engineering-models/images/launcher-booster.webp)](engineering-models/README.md) |
| Progressive cable engagement feeds a proposed station-side hydraulic store. Independent train brakes remain. | A controlled rear shuttle returns stored energy; an optional motor supplies further acceleration through the same capstan. |
| **Erect repeatable viaduct spans** | **Manufacture precast stock locally** |
| [![Crawler crane, spreader and temporary restraints placing a source 20 m box beam](engineering-models/images/viaduct-crane.webp)](engineering-models/README.md) | [![Exploded concrete box beam with reusable forms, proposed void former, tendon and reinforcement jigs](engineering-models/images/precast-fabrication.webp)](engineering-models/README.md) |
| Whole-span crane erection and an [overhead gantry alternative](engineering-models/models/viaduct-gantry.stl) share the same beam. Site access, lifting ratings and temporary stability govern the choice. | Source concrete quantities are preserved. Mould/core extraction, reinforcement, prestress, curing and inspection need detailed production engineering. |

![Proposed rail-finishing, wheelset assembly, bearing and passive-bogie inspection workstation](engineering-models/images/rail-running-gear.webp)

*Purchase standard rolled rails, then finish, join, inspect and fasten locally. Assemble and check wheelsets and passive bogies using proposed fixtures. The geometry identifies the process; it does not imply qualified tooling or a local rail-rolling mill.*

The [complete station layout](engineering-models/models/station-overview.stl) shows five capture stages, the stationary store, launch/boost travel and a separate shuttle runout. Its illustrative hydraulic study uses a 60 km/h departure target. Speed, headway, capture/storage technology and acceleration remain design variables; this gallery selects neither a mandatory LIM length nor a final propulsion system. Equipment envelopes, source geometry and tooling are labelled separately, and engineering/manufacturing/operating releases remain separate gates.

[Passenger interior and architectural concepts](images/v06/README.md) complement these source-based models.

## Delivery records and operations integrations

The v0.6 workflow links candidate revisions to engineering and delivery records. The Workbench exposes current candidate exports and links to the separately configured business and supervision components:

| Capability | Where to inspect it | What remains necessary |
|---|---|---|
| City geography and planning | [266 city design dossiers](../cities/catalogue/README.md), [source-verified planning workspace](workbench/planning/index.html) | Current map context and route/service proposals; survey, demand, grades, route fit and service evaluation remain open |
| Engineering Workbench | `./osr workbench`, [current UI](workbench/current/index.html), [coordinated design experiment](design-engine/coupled-railway/README.md) | Available physical models, complete equipment and independently confirmed designs |
| CAD, BIM and quantities | [Current CAD/IFC and delivery records](design-engine/current/exports/manifest.json), [candidate body-stock IFC packages](design-engine/coupled-railway/delivery-index.json) | Complete installed geometry, tolerances, full civil federation and surveyed interfaces |
| ERPNext and Frappe HR | [Business deployment and integration app](../deployment/erpnext/README.md) | Configured legal entities, roles, calendars, masters, reviewed imports and production procedures |
| Equipment supervision | [FUXA/gateway deployment](../deployment/supervision/README.md), [integration source](../services/integration/osr_integration) | Authenticated device bindings, current equipment models and deployment-specific commissioning |
| Manufacturing and procurement | [Reference manufacturing/procurement exports](design-engine/current/exports/manifest.json), [coupled EBOM/MBOM and assembly records](design-engine/coupled-railway/README.md#manufacturing-economics-and-evidence) | Supplier configurations, prices, tooling, labour, QA, inspection and release |
| Maintenance and evidence | [ERPNext lifecycle app](../deployment/erpnext/apps/osr_erpnext/osr_erpnext), [FUXA and gateway integration](../deployment/supervision/README.md) | Real serials, measurements, approved procedures and independent handback |
| Train protection and supervision | [Rust crates](../crates/README.md), [v0.6 control adapter](../engineering/station_rail/controls.py) | Physical braking, localisation, timing, hardware and operating assurance |

The ERPNext app provides draft project, procurement, stock, workforce, manufacturing, quality and maintenance workflows when deployed and configured. FUXA and the gateway provide observation, trends, alarms and review-linked lifecycle integration when connected to authenticated equipment. Business case closure, an alarm reset or a completed repair cannot approve manufactured hardware or grant movement authority.

The current development candidate exports carry candidate-bound CAD/IFC, engineering BOM, manufacturing, procurement, assembly, civil and controls records. The manufacturing and assembly exports also carry low/base/high process-hour work packages linked to selected cost-line identities, quantities and source/occurrence records. Hours remain provisional; they are not timed work instructions, crew assignments or qualified production capacity, and broad assembly operations remain unallocated where no direct mapping exists. Unlocated equipment, compatible supplier prices, complete installed quantities and physical acceptance remain open. ERPNext/Frappe HR and FUXA/gateway handoffs use their own configured permissions; generated business records remain disabled drafts until reviewed.

### Candidate delivery records follow the work

```text
transport requirements + city/site inputs
                    ↓
candidate geometry + materials + installed equipment
                    ↓
physics / interfaces / quantities / manufacturing evidence
                    ↓
EBOM + MBOM → suppliers + assembly + inspection tasks
                    ↓
project schedule + resource plan + local/import cash requirements
                    ↓
reviewed business records + serial installation + maintenance history
```

The current development coordinator binds the selected candidate through engineering, inventory and delivery drafts. Planning handoffs carry route, stop, service and OD proposals only; they are verified with `./osr plan verify`. Priced outline revisions generate provisional construction programmes and local business-system drafts. Verified physical performance, approved production data and measured operating records remain separate release work.

The [vehicle mass and support sensitivity](design-engine/installed-mass-support/README.md) shows the effect of assumed equipment positions without claiming installed mass or axle loads. A [known terminal-recharge calculation issue](design-engine/service-energy-terminal-recharge.md) and its pending source-epoch migration are recorded separately.

The [repeated-duty thermal sensitivity](design-engine/periodic-thermal-research/README.md) explores two cooling assumptions using a synthetic 500 m propulsion trace. Its results do not establish actual motor thrust or cooling performance.

From a verified planning handoff, `./osr twin factory-draft compile build/my-plan --output build/factory-plan` creates a provisional six-car factory work package; `./osr twin factory-draft verify build/my-plan build/factory-plan` checks its source and candidate identities. The draft carries modelled production hours and low/base/high cost estimates under the declared two 8-hour production shifts. It does not release procurement or manufacture, and it does not complete site civil schedules or operating acceptance.

## Manufacturing, civil works and affordability

### Cost a design from its parts and production process

OpenSourceRail calculates provisional prices for panels, chassis members, bogie parts, electrical equipment, LIM banks, precast beams and installation activities even when no finished product or supplier quotation exists. The [candidate-bound cost model](../engineering/design_search/model_cost.py) connects [material and supplier evidence](design-engine/sourcing/README.md) to manufacturing, civil, delivery, operations and lifecycle estimates. Each scope records its inputs, assumptions, uncertainty and exclusions.

A simple first estimate is **(gross material quantity × material rate + direct labour hours × hourly wage) × 1.20**. The 20% is a *declared illustrative allowance* for a quick fabrication screen, not an approved market margin. A fuller estimate adds separately counted machine hours, energy, mould/tooling amortisation, consumables, inspection, scrap and rework, with any overhead applied **once** to a stated cost base. Delivery, cranes/erection, foundations, wiring/connection and testing are then added to obtain installed cost; fleet, staffing, electricity, maintenance, replacements and downtime form the whole-life model.

For example, a **GFRP panel** should be priced from ply areas, glass/resin/core quantities, inserts and fasteners, mould preparation, layup/infusion, curing, trimming, assembly and inspection hours. A **20 m precast span** should include concrete, reinforcement, prestress, mould cycles, curing, crew, transport, lifting, bearings, rail equipment, piers and foundations. Changing the part shape, material, section or method should regenerate **both** its cost and its engineering checks.

Publish one calculated price for the chosen service. [The Iraqi cost account](../cities/Iraq/COSTS.md) sums the full works and tracks replacements and operating cash separately. Use legacy imported costs for historical comparison only. Keep research sensitivities and stress tests with their own evidence. Identify quantities, source dates, currency, locality, labour and yield. Distinguish an internal estimate from a purchasing basis that suppliers have reviewed. Physical acceptance requires separate engineering and safety evidence. A Class C estimate can support a provisional economic comparison. Keep missing quantities and prices visible. [See the detailed implementation and regression plan](design-engine/model-based-cost-and-delivery.md).

The manufacturing objective is a repeatable system a local builder can fabricate, assemble, inspect and repair. The design search compares frames, sandwich panels, honeycombs, material arrangements, joints, inserts, floors, roofs and integrated service supports. Joining, fire/thermal behaviour, tooling, access and replacement matter alongside stock mass.

Breadth-first exploration retains different physical families before detailed refinement. The [body portfolio](design-engine/breadth-first-shape-portfolio/README.md) compares 54 stock compositions; the [20 m civil competition](design-engine/civil-shape-portfolio/README.md) generates 18 box, ribbed, varying-depth, folded and hybrid geometries with provisional manufacturing and delivery costs. The [material-distribution study](design-engine/civil-topology/README.md) generates cut-steel web layouts through filtered topology optimization, then checks their explicit binary stock on two meshes and propagates manufacture, construction and renewal costs through the same corridor scenario. Its [explicit revisions](design-engine/civil-topology-revisions/README.md) connect or remove disconnected stock while preserving every parent and failed attempt. All twelve revisions have unresolved mesh sensitivity; large calculated displacements also require a more suitable physical model. A separate [flanged-girder study](design-engine/flanged-span-study/README.md) compares three steel-girder and concrete-deck configurations using a preliminary beam model and scoped per-span costs. Its [same-service system scenarios](design-engine/flanged-system-cost-study/README.md) use common rates and cover fourteen provisional cost scopes. The [reference beam changes with each mass case](design-engine/flanged-system-cost-context.md); separate [matched-renewal research](design-engine/matched-renewal-research/README.md) compares bounded alternatives without selecting a railway. An [implicit-geometry experiment](design-engine/implicit-geometry-study/README.md) generates a three-dimensional cellular volume and reproducible voxel export; its use in a complete civil design remains open. These research models do not establish structural strength, buckling, fatigue or installed feasibility.

The Workbench's Design Portfolio lets you inspect physical alternatives, scoped costs, assumptions and remaining engineering tasks. Separate quantity and conditional-mechanics archives preserve diverse next experiments without selecting a replacement railway. Optional pymoo/pyribs adapters independently check existing archives; the topology study uses its own bounded numerical method.

Civil alternatives must include rails and fastenings, beam stiffness and torsion, bearings, piers, foundations, containment, drainage, emergency access, transport and erection. Common precast parts and offsite inspection should reduce site operations; minimum concrete volume alone does not identify the least-cost structure.

The economic comparison covers **rolling stock + guideway + stations and power + factories and construction + energy + maintenance and renewals + service availability**. Passenger capacity, headway, fleet size and travel time belong in the same comparison. Local/foreign-currency procurement and financing sensitivity matter, but financing terms are separate from physical resource cost.

The reference vehicle retains a calculated factory/assembly estimate. Active railway budgets come from explicit candidate studies: geometry and service drive material, labour, production, civil, energy, maintenance and thirty-year cost calculations. Supplier quotations improve confidence; their absence does not block a transparent parametric outline. Earlier fixed-service system calculations remain comparison controls and are not the active hardware or city budget.

## Current engineering and the next working-system milestone

The [priced city and design outlines](design-engine/outline-completion/README.md) cover **266 mapped city networks and 1565 lines**, plus 112 railway bundles, 54 bodies and 18 civil spans. The Workbench compares original, straighter and rounded square-ring proposals, joins close stop markers into operational complexes, and exposes fleet, manufacturing, construction and fourteen whole-life cost scopes. The local workflow edits and re-costs an outline, then exports a resource-leveled delivery plan and disabled business-system drafts. These are completed calculated outlines under explicit demand, site and rate assumptions; physical approval remains separate.

The [city design dossiers](../cities/catalogue/README.md) show each city's map, network, service, fleet, energy, civil/factory resources, costs and explicit finance scenarios directly in its README. [Baghdad](../cities/catalogue/west-asia/Iraq/Baghdad/README.md) and [Samawah](../cities/catalogue/west-asia/Iraq/Samawah/README.md) provide examples. The [city railway atlas](design-engine/city-atlas/README.md) connects those calculations to selectable routes, station/platform and access layers, journey inspection, line capacity and energy, civil quantities, full cost ledgers and explicit fare scenarios. Completed recalculations replace the map and its figures together; geographic context and every displayed study remain source-bound.

The [demand-led outline workflow](design-engine/demand-outline/README.md) connects a passenger brief to conditional service screening, complete provisional costs, production/resource quantities and an **‘outline accepted’** result. The Workbench explores service choices and three station-launch concepts under selectable pricing bases. Its illustrative 4,000-passenger/hour/direction project-volume case uses a 200-second service and costs a central **US$15.03m/km**; this differs from the higher-capacity benchmark below. Supplier quotations and prototype validation remain later evidence requirements. Other approaches remain open under the transport-goal policy.

The [30 km / 12 station cost benchmark](design-engine/line30-benchmark/README.md) preserves the original generic-rate comparison for equal-service design analysis: a double-track elevated line, 72 km/h, 1.0 m/s², 120-second peak headway and 276 places/train. Its **Class C central estimate is USD 738 million, or USD 24.6 million per route-km**, including **52 six-car trains**, stations, civil works, compact launch/power equipment, depot, production/tooling, testing and contingency. The [versioned criteria](../campaigns/line30-affordable-benchmark.toml) and [analysis selector](../engineering/analysis-baseline.toml) retain the assumptions, full ledger and broad sensitivities. Cable launch is a provisional budget anchor; the selected hardware, engineering acceptance and physical release remain separate. Future comparisons must preserve transport requirements and use the same rate basis; different formations, seating, bogies and propulsion arrangements need their own complete quantities and service calculations.

The [project-volume supply comparison](design-engine/supply-economics/README.md) reprices those same 30 km, 12 stations and 52 trains using Chinese wholesale/manufacturer observations, landed costs and calculated manufacturing alternatives. Its retained **Class C installed estimate is US$548.1m, or US$18.27m per route-km**. Fixed factories, shared premises, freight, QA, duties and future replacement setup are included once. Lower purchasing prices do not change physical acceptance or establish a globally best transport architecture.

Use [historical verification](design-engine/v07-execution/README.md) for
the integrated v0.6 calculations. Their source records differ from the
current vehicle reference. The [design-closure ledger](design-engine/v06-design-closure/README.md)
records open engineering findings. The [coordinated railway campaign](design-engine/coupled-railway/README.md)
passes one candidate identity through geometry, mass, analysis, delivery and
costing. A research scenario may use explicit assumptions to complete a
calculation; physical validation and release remain separate gates.

| Workstream | Current capability | Open evidence |
|---|---|---|
| Candidate design | Composable body and system alternatives with ancestry and candidate-bound downstream evaluations | Broader validated evaluators and independently confirmed Pareto selections |
| Installed inventory | Component identities, geometry-linked stock and explicit mass reserves | Located equipment, complete installed mass, centre of gravity, inertia and interfaces |
| Propulsion and journey | Candidate-specific LIM, braking, electrical and conditional journey calculations | Available motor force and thermal maps, validated stopping and a physically supported protected journey |
| Production and civil works | Candidate CAD/IFC, BOM, process, assembly, procurement and provisional construction quantities | Complete installation scope, site data, qualified processes and supplier evidence |
| Cost and service | Research-bundle Class C scenarios plus selected-vehicle and synthetic-corridor Class C estimates | City-specific site quantities, compatible prices, operating performance and independently reviewed equal-service comparison |
| Business and supervision | Candidate-linked draft ERPNext/Frappe HR and FUXA/gateway handoffs | Configured organisations, reviewed records, authenticated devices and commissioned procedures |
| Verification | Source-bound publications, independent numerical checks and software workflows | Prototype correlation and physical engineering, manufacturing and operating acceptance |

Current cost scenarios use two 8-hour production shifts and two 8-hour civil
shifts. Operating costs cover two shifts for 16/18-hour service and a three-shift
24-hour case. These staffing and shift premiums are planning assumptions, not an
approved local roster.

The selected candidate now has internally calculated factory-to-lifecycle
cost coverage for one declared synthetic corridor, with visible assumptions
and separate physical-validation holds. The next economic work is to replace
generic account allowances with supported account-specific estimates and to
replace synthetic corridor and site proxies with candidate-specific survey,
service and quantity inputs. The software labels calculated, benchmarked and
supplier-confirmed values separately.

## Cities, service and deployment

All **266 city geographies** remain available as planning inputs. The workspace uses indexed routes, station and transfer locations, plus source-verified road, water, building, land-use and place context where supplied. It supports local route, stop, service and origin–destination proposals. `./osr plan compile edits.json --output build/my-plan` creates an immutable handoff bound to the selected v0.6 candidate; `./osr plan verify build/my-plan` checks its candidate, source and payload identities. The handoff contains proposals only. It excludes vehicle, propulsion, fleet, civil quantity, cost, performance and cashflow results; those require candidate-specific evaluation. Planning revisions do not grant movement authority.

Each corridor still needs its own demand, terrain, climate, geotechnical, utility, accessibility, transfer, power, rescue and procurement assessment. A common vehicle and precast family can reduce manufacturing complexity without proving that every city needs the same formation or service pattern.

## Run and reproduce

```bash
./install.sh
./osr status
./osr readiness
./osr workbench
./osr plan --help
./osr twin export
./osr design railway plan
./osr design railway run --max-bundles 2 --native-jobs 1
./osr design railway publish
./osr design railway verify
./osr build
./osr verify
./osr book --check
./osr test
./osr sim baghdad
```

The Workbench shows the factory draft inputs and open holds. Without a verified
planning handoff, its compiler reports a hold and creates no package.

The coordinated run is bounded and restartable; it preserves pending work and failed executions. Native FEM/CAD workers need the relevant installed tools and declared resources. The old `./osr build` dossier path is held at its source-binding mismatch and must be regenerated only with compatible source evidence. `./osr book` builds the maintained platform reader independently. The local review UI has no live train-control authority.

## Find your way

| I want to… | Start here |
|---|---|
| Understand the whole project | [Overview](open-source-rail-overview.md), [architecture](ARCHITECTURE.md), [first adoption path](first-adoptable-product.md) |
| Review the selected train and open engineering | [v0.6 design-closure ledger](design-engine/v06-design-closure/README.md), [implementation](../engineering/station_rail/README.md), [roadmap](ROADMAP.md) |
| Generate and compare new designs | [Coupled experiment](design-engine/coupled-railway/README.md), [design engine](../engineering/design_search/README.md) |
| Inspect city geography or planning proposals | [Current city register](design-engine/current/cities.json), [city catalogue](../cities/catalogue/README.md), [planning UI](workbench/planning/index.html) |
| Review CAD, BIM, BOM and manufacturing | [Reference exports](design-engine/current/exports/manifest.json), [candidate delivery packages](design-engine/coupled-railway/delivery-index.json) |
| Follow the end-to-end workflow and calculated costing | [Workflow above](#from-a-city-brief-to-a-working-railway), [cost formula above](#cost-a-design-from-its-parts-and-production-process), [implementation plan](design-engine/model-based-cost-and-delivery.md) |
| Inspect current candidate delivery exports | [Current export manifest](design-engine/current/exports/manifest.json), [candidate delivery packages](design-engine/coupled-railway/delivery-index.json), `./osr twin export` |
| Configure business and people workflows | [ERPNext/Frappe HR deployment](../deployment/erpnext/README.md) |
| Inspect supervision and maintenance integration | [FUXA/gateway deployment](../deployment/supervision/README.md), [ERPNext lifecycle app](../deployment/erpnext/apps/osr_erpnext/osr_erpnext) |
| Work on controls or electronics | [Rust packages](../crates/README.md), [v0.6 control interfaces](../engineering/station_rail/controls.py) |
| Set up tools or contribute | [Tools](../tools/README.md), [CONTRIBUTING](../CONTRIBUTING.md), [GOVERNANCE](../GOVERNANCE.md), [project instructions](../AGENTS.md) |

## About the author

**Hayder Aziz** initiated OpenSourceRail. His published work on engineering design systems dates back more than 20 years. Beginning in the early 2000s, he researched how product data management, manufacturing knowledge, open standards and collaborative software could be joined into a coherent design process, enabling engineering teams to assess manufacturability and exchange design knowledge from the conceptual stage rather than treating design and production as separate activities.

Among his research publications are *[New Technologies and Standards for Design Knowledge Management in Collaborative Conceptual Design](https://researchportal.northumbria.ac.uk/en/publications/new-technologies-and-standards-for-design-knowledge-management-in)* (2003, with James Gao, Paul Maropoulos and Wai Ming Cheung), *[Open standard, open source and peer-to-peer tools and methods for collaborative product development](https://gala.gre.ac.uk/id/eprint/17781/)* (2005, *Computers in Industry*), and *[Engineering design knowledge management in de-centralised virtual enterprises](https://gala.gre.ac.uk/id/eprint/2623/)* (2008, *Computer-Aided Design and Applications*). These works investigated reusable engineering knowledge, distributed product-development systems and the integration and automation of design-related workflows.

OpenSourceRail carries that research direction into an ambitious open transport-system project. The aim is to connect requirements, alternative generation, material selection, CAD/BIM, weight and cost calculations, supplier evidence, assembly methods, operational simulation and safety analysis in a traceable toolchain. This is the project's design philosophy and research ambition; the current railway candidates remain in development, without completed physical validation or certification for passenger operation.

## Sources, revisions and contributions

| Concern | Source to change |
|---|---|
| Selected v0.6 requirements and assembly | [Development selector](../engineering/development-baseline.toml), [station-rail inputs and generators](../engineering/station_rail/README.md) |
| Functional remit, design grammar and campaign budgets | [Design-search source](../engineering/design_search), [campaign definitions](../campaigns) |
| City inputs and geographic proposals | Each city's `city.json` under [cities/catalogue/](../cities/catalogue); current service outputs remain held |
| Controls and simulation behaviour | [Rust crates](../crates), their tests and candidate-specific physical adapters |
| Business and equipment integration | [ERPNext app](../deployment/erpnext), [supervision deployment](../deployment/supervision), [integration service](../services/integration/osr_integration) |
| System boundaries and remaining work | [Architecture](ARCHITECTURE.md), [roadmap](ROADMAP.md), [engineering instructions](../AGENTS.md) |

Regenerate derived artifacts from their current sources. Physical candidate, evaluation and selection identities are distinct; a source hash identifies bytes and does not approve engineering. `./osr verify` checks the current source-bound publication, and `./osr twin export` verifies the selected candidate's delivery exports. Neither command grants engineering, manufacturing or operating acceptance.

Contributions can improve supplier/material evidence, structural and motor models, complete equipment, manufacturing and repair methods, city data, controls, tests and documentation. Follow [CONTRIBUTING.md](../CONTRIBUTING.md) and [GOVERNANCE.md](../GOVERNANCE.md). The [documentation index](INDEX.md) is a search aid; it is not another engineering authority.

Software uses **Apache 2.0**, open physical designs use **CERN-OHL-S v2**, and documentation uses **CC-BY-SA 4.0**, subject to more-specific and upstream notices. See [LICENSE.md](../LICENSE.md) and [LICENSES/](../LICENSES/README.md).
