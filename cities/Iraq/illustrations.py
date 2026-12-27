"""An illustrated walk from the land boundary to a day in service."""

from .visuals import ASSET, BASE, BAG, image, steps

MECH = BAG + "engineering/mechanical/"
YARD = MECH + "civil/rail-fed/"
PROTO = BAG + "engineering/prototype/"
FACTORY = PROTO + "vehicle-factory/"

PLATES = [
    (
        "Where would the work start?",
        "A viaduct carries trains above the street. This Baghdad construction study shows two crews building from opposite ends. Follow each crew back to the yard supplying its beams.",
        [YARD + "two-fronts.png"],
        "Before granting land, mark the places where construction vehicles would cross public roads. Agree how residents will reach homes and shops while each crew passes.",
    ),
    (
        "How much room does a yard need?",
        "This example shows how a terminal yard can supply a construction crew by rail. Follow one beam from storage through loading to dispatch.",
        [YARD + "terminal-yard.png"],
        "Include the space needed to turn vehicles, unload materials and reach the site during an emergency. Survey the plot before setting the land boundary.",
    ),
    (
        "How does a beam reach the next pier?",
        "In this proposal, equipment on the completed track delivers a beam to the front of the works. Look for the supports that carry the load before the new span is complete.",
        [YARD + "launch-section.png", BASE + "viaduct-construction.webp"],
        "The upper drawing tests one Baghdad method. The lower illustration shows the general construction idea. Engineers must check every temporary load and lifting position.",
    ),
    (
        "What supports the track?",
        "The bearing at the top of a pier transfers the weight of the bridge to the column. The second view shows how a concrete beam is formed before it goes to site.",
        [ASSET + "viaduct-43.png", ASSET + "viaduct-57.png"],
        "Ask how the crew will reach a worn bearing, lift the beam and replace it. Allow for the necessary equipment and service closures in the maintenance budget.",
    ),
    (
        "From a single span to a railway",
        "The upper view shows the lifting frame placing a beam. Below it is a completed section. In this Baghdad sequence, the same operation repeats along the route.",
        [ASSET + "viaduct-placement.jpg", ASSET + "viaduct-completed.jpg"],
        "A river crossing or a tight bend can interrupt this sequence. Locate each exception on the survey and ask contractors to price it separately.",
    ),
    (
        "Where do the platform and track meet?",
        "This earlier Baghdad drawing shows how the station and supporting concrete box fit together. Use it to identify the platform edge, track and space below.",
        [MECH + "civil/station-and-box.svg"],
        "The earlier span arrangement is an example only. Check the chosen train, passenger gap and supports together before using dimensions for a city.",
    ),
    (
        "A factory for local assembly",
        "The illustration shows the idea of assembling vehicles in Iraq. The floor plan below comes from the smaller Baghdad Airport study. Trace the route from incoming parts to the finished vehicle.",
        [BASE + "assembly.webp", FACTORY + "installed-ga.svg"],
        "The airport example covers 36 cars. A city factory needs its own production schedule, storage, access roads and utility connections. Include them in the land request.",
    ),
    (
        "Which machines would hold up production?",
        "This Baghdad Airport comparison asks whether teams should share computer-controlled machines or have their own. Look for work that must wait for another job to finish.",
        [PROTO + "rapid-production/workcells.png"],
        "Compare the time saved with the cost of buying, maintaining and staffing a second machine. Ask suppliers to demonstrate the work on representative parts.",
    ),
    (
        "How is the passenger car put together?",
        "The frame supports the floor, roof, doors and equipment. Compare the Baghdad frame drawing with the assembly view of the end of the car.",
        [MECH + "vehicle/frame-overview.svg", ASSET + "train-144.png"],
        "Every opening changes the path forces take through the body. Engineers must test the joints and allow room to inspect them after the interior is installed.",
    ),
    (
        "How do the wheels meet the body?",
        "A bogie is a wheeled frame beneath the car. The workshop lifts the body, aligns it with the bogies and lowers it onto its supports. This drawing comes from the airport workshop study.",
        [FACTORY + "body-bogie-mating.svg"],
        "Check lifting equipment against the actual weight and centre of gravity. Allow space for staff to inspect the connections and remove a bogie for repair.",
    ),
    (
        "From the platform to a seat",
        "These Baghdad assembly views show the outside of a car and its passenger area. Follow the path from the platform through the doorway to the aisle.",
        [ASSET + "train-exterior.jpg", ASSET + "train-saloon.jpg"],
        "Test boarding with wheelchairs, luggage and pushchairs. Time passengers entering and leaving together before deciding how long a train should wait at each stop.",
    ),
    (
        "What is behind the interior panels?",
        "The cutaway exposes equipment normally hidden from passengers. The lower view shows the connection area. Trace where a technician could reach the fittings.",
        [ASSET + "train-interior.jpg", ASSET + "train-connector.jpg"],
        "Record the identity of each part and the tools needed to replace it. Ask suppliers how long replacements take and how long the train would be out of service.",
    ),
    (
        "How does the train fit the track?",
        "Read the section as if looking along the rails. Compare the development train with the track equipment. The view below comes from the separate Baghdad assembly study.",
        [
            "docs/design-engine/current/interface-section.svg",
            ASSET + "train-terminal.jpg",
        ],
        "Check the space a train needs on a bend and when the suspension moves. A drawing at rest cannot establish safe clearance in motion.",
    ),
    (
        "One way to accelerate a train",
        "A linear induction motor produces a push along the track. In this research option the powered equipment sits beside the track and acts on an aluminium plate on the vehicle.",
        [BASE + "wayside-lim-cutaway.webp", BASE + "launch-to-arrival.svg"],
        "Follow acceleration, coasting and braking in the lower diagram. Other proposals drive the wheels directly. Each choice changes the electricity supply and maintenance costs.",
    ),
    (
        "How would power reach the trains?",
        "The Baghdad Airport study uses a single line to represent a group of electrical conductors. Trace each supply to the section of railway it feeds.",
        [BAG + "airport-traction-single-line.svg"],
        "Ask which sections lose power after a fault and how staff can isolate equipment for repair. Each city needs a separate grid study.",
    ),
    (
        "Who allows a train to leave?",
        "A station departure needs several independent checks. The sequence below explains the questions the control system must answer. Detailed tests belong in the safety case.",
        [],
        "If a signal is missing or out of date, the control system must keep the train from departing until it can establish safe conditions.",
    ),
    (
        "How do you read a railway timetable?",
        "On this airport example, time runs to the right. Each sloping line follows a train. A horizontal section shows a stop. Read across one station to see the gaps between trains.",
        [BAG + "airport-time-distance.svg"],
        "Check the busiest hour, empty trains returning to the depot and the time needed to turn around. The airport example is separate from the metropolitan timetable.",
    ),
    (
        "How to check a proposal on the ground",
        "Bring the map, the cost schedule and the drawings to the same meeting. Keep one record of every change to the route, fleet and budget.",
        [],
        "All pictures and diagrams in this guide are design studies. The authority and its independent reviewers still need surveys, physical tests and evidence of safe operation.",
    ),
]


def gallery(b, files):
    for i, (title, intro, paths, note) in enumerate(PLATES):
        b.page("Illustrated guide", title, "chapter20" if not i else None, i == 0)
        b.p(intro)
        for path in paths:
            image(b, files, path, 435 if len(paths) == 1 else 199)
            b.link(
                "Open the original "
                + ("drawing" if path.endswith(".svg") else "image")
                + "  /  "
                + path.split("/")[-1],
                path,
            )
        if title.startswith("Who allows"):
            b.h("When the train arrives")
            steps(
                b,
                [
                    ("Position", "At the platform?"),
                    ("Speed", "Stopped?"),
                    ("Door side", "Correct side?"),
                    ("Release", "Safe to open?"),
                ],
            )
            b.p(
                "The train must stop where passengers can board safely. Platform staff and controllers need a way to deal with a train that stops short or passes its stopping point."
            )
            b.h("Before departure")
            steps(
                b,
                [
                    ("Doors", "Closed?"),
                    ("Locks", "Confirmed?"),
                    ("Route", "Permission valid?"),
                    ("Drive", "Safe to move?"),
                ],
            )
            b.p(
                "Movement authority means permission to enter a defined length of track. A timetable tells passengers when a train is due. Only the protection system can confirm that movement is allowed."
            )
            b.h("What should the test team try?")
            b.p(
                "Simulate a blocked door, a lost position report and a failed radio link. Record what the train does, what staff see and how the operator protects passengers during recovery."
            )
        elif not paths:
            for heading, desc, target in [
                (
                    "Walk the route with residents",
                    "Mark footpaths, crossings, station entrances, depot gates and plots where construction would disturb a business.",
                    "cities/Iraq/Iraqi-Railway-Company/land-concession.csv",
                ),
                (
                    "Compare the price with the service",
                    "Match each quote to the trains, stations, spares, factory equipment and support it covers. Identify which items qualify as UK supply.",
                    "cities/Iraq/Iraqi-Railway-Company/origin-budget.csv",
                ),
                (
                    "Watch the assembly sequence",
                    "Check where a crew must work at height, lift a load or gain access for repairs. Allow time for inspections between tasks.",
                    ASSET + "GUIDE.md",
                ),
                (
                    "Test the first loan payment",
                    "Replace assumed passenger numbers with survey results and repeat the calculation with slower growth.",
                    "cities/Iraq/Iraqi-Railway-Company/investor-cash.csv",
                ),
            ]:
                b.h(heading)
                b.p(desc)
                b.link("Open " + target.split("/")[-1], target)
        b.call(note)
