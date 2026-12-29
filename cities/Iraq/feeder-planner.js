"use strict";
// Standalone. All network, market and account data travel with this file.
(() => {
  const el = (id) => document.getElementById(id);
  const label = {
    Walk: "Walk only",
    Single: "One per station",
    Outer: "Suburbs first",
    Pool: "Pooled fleet",
    Partner: "Operator partnerships",
  };
  const names = {
    Order1: "Baghdad · Stage 1",
    "Mid-Euphrates": "Central Euphrates",
    Order2: "Comparison · Baghdad with extension",
    Baghdad: "Comparison · full Baghdad",
  };
  const number = (x, d = 0) =>
    x.toLocaleString("en-US", {
      maximumFractionDigits: d,
      minimumFractionDigits: d,
    });
  const cash = (amount) =>
    (amount < 0 ? "−" : "") +
    "$" +
    (Math.abs(amount) < 0.1
      ? number(Math.abs(amount) * 1e6)
      : number(Math.abs(amount), 2) + "m");
  const show = (id, t) => (el(id).textContent = t);
  function node(type, t) {
    const x = document.createElement(type);
    x.textContent = t;
    return x;
  }
  function button(t, act, on = false) {
    const x = node("button", t);
    x.onclick = act;
    x.setAttribute("aria-pressed", String(on));
    return x;
  }
  function list(id, items) {
    el(id).replaceChildren(
      ...items.flatMap(([a, b]) => [node("dt", a), node("dd", b)]),
    );
  }
  const field = (key) => el(key).value;
  const key = () => field("network");
  let data,
    layout,
    results,
    choice,
    base,
    market,
    duty,
    params,
    selected = 0;
  const station = () => layout.sites[field("station")];
  const routes = (s) => (field("roads") === "Return" ? s.paired : s.runs);
  const round = (id, i) => id + "|" + i;
  const isBaseline = (skip = "") =>
    Object.keys(base).every(
      (k) => k === skip || Math.abs(base[k] - params[k]) < 1e-8,
    );
  function calculate(scheme) {
    const sites = Object.entries(layout.sites);
    const cycles = Math.floor((duty.hours * 60) / params.cycle);
    const cap = Math.min(
      (duty.legs_day * cycles) / data.unit.cycles,
      2 * duty.seats * cycles,
      (Math.floor(60 / params.cycle) * duty.seats) / duty.peak_direction_share,
    );
    const paidRate = (params.new * 0.01 * market.collected) / params.ends;
    const price = params.price * duty.days,
      revenue = paidRate * params.fare * market.sales_days;
    const priority = (s) => s.priority;
    const offers = [],
      used = new Map(),
      hired = new Map();
    let duties = 0,
      legs = 0,
      people = 0,
      warnings = 0,
      outer = 0;
    const pool = scheme === "Pool" || scheme === "Outer";
    if (scheme !== "Walk")
      for (const [id, s] of sites)
        for (const r of routes(s)) {
          const demand =
            r.people * market.journeys * (params.share / 100) * params.ends;
          for (let j = 0; j < data.max_duties; j++) {
            if (scheme === "Single" && (j !== 0 || r.round !== 1)) break;
            const remaining = demand - j * cap;
            if (remaining <= 0) break;
            const first =
              scheme === "Outer" && priority(s) && r.round === 1 && !j;
            offers.push({
              id,
              s,
              r,
              j,
              n: Math.min(cap, remaining),
              remaining,
              first,
            });
          }
        }
    offers.sort(
      (a, b) =>
        Number(b.first) - Number(a.first) ||
        b.n - a.n ||
        b.remaining - a.remaining ||
        a.j - b.j ||
        a.r.round - b.r.round ||
        (a.id < b.id ? -1 : a.id > b.id ? 1 : 0),
    );
    for (const { id, s, r, n, first } of offers) {
      if (pool && duties >= sites.length) break;
      if (
        (used.get(id) || 0) >= data.max_duties ||
        (pool && !first && n * revenue * market.first_year < price)
      )
        continue;
      const k = round(id, r.round);
      if (!used.has(id) && priority(s)) outer++;
      if (!hired.has(k)) people += r.people;
      const job = hired.get(k) || { id, r, legs: 0, duties: 0 };
      job.duties++;
      job.legs += n;
      job.paid = job.legs * paidRate;
      hired.set(k, job);
      used.set(id, 1 + (used.get(id) || 0));
      if (r.flags.length) warnings++;
      duties++;
      legs += n;
    }
    const amount =
      ((scheme === "Walk" ? 0 : pool ? duties : sites.length) * price) / 1e6;
    const income = (legs * revenue) / 1e6;
    const outside = Math.max(0, (duties * price) / 1e6 - amount);
    return {
      scheme,
      used,
      hired,
      duties,
      legs,
      paid: legs * paidRate,
      served: used.size,
      people,
      outer,
      warnings,
      cost: amount,
      expense: (duties * price) / 1e6,
      income,
      outside,
      cap,
      cycles,
      gain: income - amount,
      first: income * market.first_year - amount,
    };
  }
  function financial() {
    const official = layout.finance.filter(
      (v) =>
        v.roads === field("roads") &&
        v.plan === choice.scheme &&
        (!v.scenario || v.scenario === choice.scheme),
    );
    const term = official.find(
      (v) => Math.abs(v.rail_fare - params.fare) < 1e-6,
    );
    let note =
      field("roads") === "Initial"
        ? "Historical comparison with the original equipment. "
        : "Return paths and the reserve package. ";
    if (layout.order) note += "Same bank loans across feeder options. ";
    else
      note +=
        "Walking uptake at " + number(100 * data.policy.walk_share) + "%. ";
    const valid = term && isBaseline("fare");
    show("account", valid ? "Published case" : "Custom calculation");
    if (valid) {
      list("finance", [
        ["Rail trips / day", number(term.paid_total)],
        ["Debt cover", number(term.cover, 3) + "×"],
        [
          "Equity IRR",
          term.irr == null ? "Unavailable" : number(term.irr * 100, 2) + "%",
        ],
        ["Financial indicators", term.funded_screen ? "Within limits" : "Review"],
      ]);
      note +=
        "The minimum debt cover is " +
        number(data.policy.coverage, 2) +
        "×. Other conditions apply.";
      if (key() === "Order1" && field("roads") === "Return") {
        note +=
          " Stage 1 would need $" + number(term.equity_m, 1) +
          "m in shareholder commitments including $" + number(term.initial_call_m, 1) +
          "m for year one. The loans are proposals.";
      }
    } else {
      list("finance", []);
      note =
        "Only minibus demand and cash have been recalculated. Reset assumptions to see a matching railway funding case.";
    }
    if (key() === "Baghdad")
      note +=
        " The " +
        number(data.terms.target / 1e6, 1) +
        "m company target is a separate planning case.";
    show("financeNote", note);
  }
  function update() {
    const inputs = Object.keys(base).map(el);
    const error = inputs.find((x) => !x.validity.valid || x.value === "");
    for (const id of ["download", "csv"]) el(id).disabled = Boolean(error);
    show(
      "problem",
      error
        ? "Use a value between " +
            error.min +
            " and " +
            error.max +
            " for " +
            error.parentElement.firstChild.textContent +
            ". Results show the last valid inputs."
        : "",
    );
    // While a number is being edited, recalculate the selected city using
    // the last valid assumptions. Never carry over another city's station IDs.
    if (!error)
      params = Object.fromEntries(inputs.map((x) => [x.id, Number(x.value)]));
    results = layout.schemes.map(calculate);
    choice = results.find((x) => x.scheme === field("scheme"));
    const c = choice,
      n = Object.keys(layout.sites).length;
    show("served", number(c.served) + " / " + number(n));
    show(
      "priority",
      layout.city === "Baghdad"
        ? number(c.outer) + " outer stations served"
        : number(n - c.served) + " without a duty",
    );
    show("jobs", number(c.duties));
    show("legs", number(c.legs) + " bus boardings");
    show("extra", number(c.paid));
    show("reached", number(c.people) + " residents in reach");
    show("gain", cash(c.gain));
    el("gain").classList.toggle("negative", c.gain < 0);
    show("first", cash(c.first) + " in the first year");
    const unitPrice = params.price * duty.days,
      breakEven = Math.ceil(unitPrice / params.fare / market.sales_days);
    show(
      "unit",
      c.cycles +
        " return journeys per vehicle. Up to " +
        number(c.cap) +
        " daily boardings. Each duty needs " +
        number(breakEven) +
        " additional paid rail trips per day to break even.",
    );
    list("ledger", [
      ["Added fares", cash(c.income)],
      ["Railway budget", cash(c.cost)],
      ["Cost of active duties", cash(c.expense)],
      ["Other funding", cash(c.outside)],
      ["Unassigned budget", cash(Math.max(0, c.cost - c.expense))],
    ]);
    show(
      "gap",
      c.outside > 1e-7
        ? "Partners need " +
            cash(c.outside) +
            " a year from other sources. Paying all duties leaves " +
            cash(c.income - c.expense) +
            "."
        : "",
    );
    const explain = {
      Single:
        "Allow one duty per site. Keep unused funding in the station budget.",
      Pool: "Hire only duties that can pay for themselves at first-year usage, within one network budget.",
      Partner:
        "Use up to " +
        data.max_duties +
        " duties at each stop with the same station budget.",
      Outer:
        "Protect the first eligible route at stations at least " +
        data.policy.radius +
        " km from the modelled centre. Allocate remaining duties by demand.",
      Walk: "Use rail access on foot alone.",
    };
    show(
      "policy",
      explain[c.scheme] +
        (c.warnings
          ? " " + c.warnings + " hired duties have mapped access warnings."
          : ""),
    );
    financial();
    el("plans").replaceChildren(
      ...results.map((x) => {
        const row = node("tr", "");
        row.classList.toggle("active", x === c);
        const td = node("td", "");
        td.append(
          button(
            label[x.scheme],
            () => {
              el("scheme").value = x.scheme;
              update();
            },
            x === c,
          ),
        );
        row.append(
          td,
          ...[
            number(x.served),
            number(x.duties),
            number(x.paid),
            cash(x.cost),
            cash(x.outside),
            cash(x.gain),
          ].map((v) => node("td", v)),
        );
        return row;
      }),
    );
    showRoute();
    schedule();
  }
  function showRoute() {
    const s = station(),
      id = field("station"),
      paired = field("roads") === "Return";
    const choices = routes(s);
    if (selected >= choices.length) selected = 0;
    el("spokes").replaceChildren(
      ...choices.map((r, i) =>
        button(
          "Route " +
            r.round +
            (choice.hired.has(round(id, r.round)) ? " · in use" : ""),
          () => {
            selected = i;
            focus();
            showRoute();
          },
          selected === i,
        ),
      ),
    );
    const panel = el("route");
    panel.replaceChildren();
    panel.append(
      node(
        "p",
        id +
          " · " +
          s.lines.join(" / ") +
          " · " +
          s.coordinates[1].toFixed(5) +
          "° N, " +
          s.coordinates[0].toFixed(5) +
          "° E",
      ),
    );
    el("back").hidden = !paired;
    if (!choices.length) {
      panel.append(
        node(
          "p",
          "No route selected. " + (paired ? s.paired_reason : s.reason),
        ),
      );
      return;
    }
    const r = choices[selected],
      job = choice.hired.get(round(id, r.round));
    const text =
      number(r.road_m / 1000, 2) +
      " km out" +
      (paired ? " and " + number(r.return_m / 1000, 2) + " km back" : "") +
      ". " +
      number(r.people) +
      " residents, " +
      r.pickups.length +
      " pickups" +
      (paired
        ? ", " + r.return_pickups.length + " return stops."
        : " on the original path.");
    const c = data.policy.cycle;
    const time =
      r.scheduled_s ||
      (7.2 * r.road_m) / c.km_h +
        2 * r.pickups.length * c.dwell_s +
        c.turn_total_s;
    panel.append(
      node(
        "p",
        text +
          " Estimated cycle " +
          number(time / 60, 1) +
          " minutes. Station walk " +
          number(r.station_join_m) +
          " m.",
      ),
    );
    panel.append(
      node(
        "p",
        job
          ? job.duties +
              " minibus " +
              (job.duties === 1 ? "duty" : "duties") +
              ", every " +
              number(params.cycle / job.duties, 1) +
              " minutes. About " +
              number(job.paid) +
              " extra paid rail trips a day."
          : "No bus assigned to this candidate.",
      ),
    );
    if (r.flags.length)
      panel.append(
        node(
          "p",
          "Check these street restrictions before use. " + r.flags.join(", "),
        ),
      );
  }
  function setNetwork() {
    layout = data.layouts[key()];
    el("scheme").replaceChildren(
      ...layout.schemes.map((k) => new Option(label[k], k)),
    );
    el("scheme").value = key() === "Baghdad" ? "Outer" : "Single";
    el("station").replaceChildren(
      ...Object.entries(layout.sites).map(
        ([id, s]) =>
          new Option(id + (s.label !== id ? " — " + s.label : ""), id),
      ),
    );
    selected = 0;
    update();
    if (choice?.hired.size)
      el("station").value = choice.hired.values().next().value.id;
    showRoute();
    fit();
  }

  const canvas = el("map"),
    ctx = canvas.getContext("2d");
  let chart, home, frame, drag, halfWidth, halfHeight;
  function project([lon, lat]) {
    return [
      (lon - chart.x) * chart.zoom * chart.cos + halfWidth,
      (chart.y - lat) * chart.zoom + halfHeight,
    ];
  }
  function fitPoints(points, pad) {
    const w = canvas.clientWidth,
      h = canvas.clientHeight;
    const ext = [Infinity, Infinity, -Infinity, -Infinity];
    for (const [x, y] of points) {
      ext[0] = Math.min(x, ext[0]);
      ext[1] = Math.min(y, ext[1]);
      ext[2] = Math.max(x, ext[2]);
      ext[3] = Math.max(y, ext[3]);
    }
    const x = (ext[0] + ext[2]) / 2,
      y = (ext[1] + ext[3]) / 2,
      cos = Math.cos((y * Math.PI) / 180);
    chart = {
      x,
      y,
      cos,
      zoom: Math.min(
        (w - 2 * pad) / Math.max(0.014, (ext[2] - ext[0]) * cos),
        (h - 2 * pad) / Math.max(0.014, ext[3] - ext[1]),
      ),
    };
    schedule();
  }
  function fit() {
    fitPoints(
      [
        ...Object.values(layout.rail).flat(),
        ...Object.values(layout.sites).flatMap((s) =>
          routes(s).map((r) => r.path.at(-1)),
        ),
      ],
      32,
    );
    home = chart.zoom;
  }
  function focus() {
    const s = station(),
      r = routes(s)[selected];
    fitPoints(
      [s.coordinates, ...(r?.path || []), ...(r?.return_path || [])],
      48,
    );
  }
  function move(dx, dy) {
    chart.x -= dx / chart.zoom / chart.cos;
    chart.y += dy / chart.zoom;
    schedule();
  }
  function zoom(f, x = canvas.clientWidth / 2, y = canvas.clientHeight / 2) {
    const old = chart.zoom;
    chart.zoom = Math.max(
      home * 0.75,
      Math.min(Math.max(home * 90, 190000), old * f),
    );
    move(
      (x - canvas.clientWidth / 2) * (1 - chart.zoom / old),
      (y - canvas.clientHeight / 2) * (1 - chart.zoom / old),
    );
  }
  function schedule() {
    if (!frame)
      frame = requestAnimationFrame(() => {
        frame = null;
        if (chart && choice) draw();
      });
  }
  function draw() {
    const scale = Math.min(2, devicePixelRatio || 1),
      w = canvas.clientWidth,
      h = canvas.clientHeight;
    // Read layout once per paint. Dense city layers have thousands of points.
    halfWidth = w / 2;
    halfHeight = h / 2;
    canvas.width = w * scale;
    canvas.height = h * scale;
    ctx.scale(scale, scale);
    ctx.lineJoin = "round";
    ctx.lineCap = "round";
    const layers = data.cities[layout.city];
    const path = (line) => {
      let first = true;
      for (const xy of line) {
        const [x, y] = project(xy);
        if (first) ctx.moveTo(x, y);
        else ctx.lineTo(x, y);
        first = false;
      }
    };
    function group(lines, color, width = 0, dash = []) {
      ctx.setLineDash(dash);
      ctx.beginPath();
      for (const pts of lines) path(pts);
      if (width) {
        ctx.lineWidth = width;
        ctx.strokeStyle = color;
        ctx.stroke();
      } else {
        ctx.fillStyle = color;
        ctx.fill("evenodd");
      }
      ctx.setLineDash([]);
    }
    function dot(xy, r, fill, border = "#fff", weight = 1) {
      const [x, y] = project(xy);
      ctx.beginPath();
      ctx.arc(x, y, r, 0, Math.PI * 2);
      ctx.fillStyle = fill;
      ctx.fill();
      ctx.lineWidth = weight;
      ctx.strokeStyle = border;
      ctx.stroke();
    }
    const local = chart.zoom / home > 3.7;
    group(layers.landuseArea || [], "#d7ded7");
    group(layers.waterArea || [], "#95c8dc");
    group(layers.water || [], "#aad0e1", 1.35);
    group(layers.roads || [], "#cad1c9", local ? 5 : 1.5);
    group(layers.roads || [], "#fffef8", local ? 3 : 0.85);
    const stops = Object.entries(layout.sites);
    const duties = [...choice.hired.values()];
    const set = field("roads") === "Return";
    group(
      duties.map((j) => j.r.path),
      "#bd5029",
      local ? 2.3 : 1.45,
    );
    if (set)
      group(
        duties.map((j) => j.r.return_path),
        "#3b62ac",
        local ? 1.8 : 1.1,
        [3, 5],
      );
    group(Object.values(layout.rail), "#fff", local ? 8 : 5.5);
    group(Object.values(layout.rail), "#056755", local ? 5.7 : 3.3);
    const s = station(),
      r = routes(s)[selected];
    if (local && r) {
      const active = choice.hired.has(round(field("station"), r.round));
      const lines = [r.path, ...(r.return_path ? [r.return_path] : [])];
      group(lines, "#fff", 9);
      group([r.path], active ? "#b44520" : "#8d7467", 5);
      if (set)
        group([r.return_path], active ? "#224bb1" : "#646e7e", 3, [5, 6]);
      for (const p of r.pickups) dot(p, 4, active ? "#a5380d" : "#8d7467");
      for (const p of r.return_pickups || [])
        dot(p, 2.7, "white", active ? "#204c9e" : "#646e7e", 1.5);
    }
    for (const [id, site] of stops) {
      const active = choice.used.has(id);
      dot(
        site.coordinates,
        local ? 5 : 2.6,
        active ? "#0c4853" : "white",
        active ? "white" : "#788892",
        1.1,
      );
    }
    dot(s.coordinates, local ? 8 : 6, "#ffbf42", "#132d41", 2.2);
    ctx.font = "600 12px system-ui";
    ctx.textAlign = "center";
    const boxes = [];
    for (const [name, p] of layers.places || []) {
      const [x, y] = project(p),
        size = ctx.measureText(name).width / 2;
      if (
        x < size + 5 ||
        y < 54 ||
        x > w - size - 5 ||
        y > h - 35 ||
        boxes.some(
          ([a, b, c]) =>
            Math.abs(a - x) < size + c + 28 && Math.abs(b - y) < 36,
        )
      )
        continue;
      boxes.push([x, y, size]);
      ctx.lineWidth = 3.5;
      ctx.strokeStyle = "rgba(255,255,250,0.94)";
      ctx.strokeText(name, x, y);
      ctx.fillStyle = "#304b53";
      ctx.fillText(name, x, y);
      if (boxes.length >= Math.floor((w * h) / 12000)) break;
    }
    if (local) {
      const [sx, sy] = project(s.coordinates);
      if (sx >= 0 && sx <= w && sy >= 0 && sy <= h) {
        const id =
          field("station") +
          (r && !choice.hired.has(round(field("station"), r.round))
            ? " · candidate"
            : "");
        const width = ctx.measureText(id).width + 18;
        const x = Math.min(w - width - 4, Math.max(4, sx - width / 2)),
          y = Math.min(h - 26, Math.max(5, sy - 39));
        ctx.fillStyle = "#102e41";
        ctx.fillRect(x, y, width, 23);
        ctx.fillStyle = "white";
        ctx.fillText(id, x + width / 2, y + 16);
      }
    }
    const km =
      [0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, 20, 50, 100]
        .filter((v) => (v * chart.zoom) / 111.2 < Math.min(w * 0.32, 145))
        .at(-1) || 0.02;
    const length = (km * chart.zoom) / 111.2;
    ctx.fillStyle = "rgba(255,255,252,.92)";
    ctx.fillRect(8, h - 36, length + 30, 30);
    ctx.fillStyle = "#102e41";
    ctx.fillRect(20, h - 14, length, 2);
    ctx.textAlign = "left";
    ctx.fillText(km < 1 ? number(km * 1000) + " m" : km + " km", 20, h - 19);
    ctx.textAlign = "right";
    ctx.fillText("N ↑", w - 12, h - 13);
    ctx.textAlign = "left";
    ctx.font = "bold 11px system-ui";
    const name = key().startsWith("Order")
      ? "Baghdad"
      : key() in names
        ? "Baghdad"
        : key();
    ctx.fillStyle = "#ffffffea";
    ctx.fillRect(12, 13, ctx.measureText(name).width + 22, 27);
    ctx.fillStyle = "#102e41";
    ctx.fillText(name, 23, 31);
  }
  canvas.onpointerdown = (e) => {
    canvas.setPointerCapture(e.pointerId);
    drag = { x: e.clientX, y: e.clientY, moved: 0 };
  };
  canvas.onpointermove = (e) => {
    if (!drag) return;
    const dx = e.clientX - drag.x,
      dy = e.clientY - drag.y;
    move(dx, dy);
    drag.moved += Math.hypot(dx, dy);
    drag.x = e.clientX;
    drag.y = e.clientY;
  };
  canvas.onpointercancel = () => {
    drag = null;
  };
  canvas.onpointerup = (e) => {
    if (drag && drag.moved < 6) {
      const rect = canvas.getBoundingClientRect();
      let min = 23,
        id;
      for (const [k, s] of Object.entries(layout.sites)) {
        const [x, y] = project(s.coordinates);
        const d = Math.hypot(
          x - e.clientX + rect.left,
          y - e.clientY + rect.top,
        );
        if (d < min) {
          min = d;
          id = k;
        }
      }
      if (id) {
        el("station").value = id;
        selected = 0;
        showRoute();
        focus();
      }
    }
    drag = null;
  };
  canvas.onwheel = (e) => {
    e.preventDefault();
    zoom(e.deltaY < 0 ? 1.22 : 1 / 1.22, e.offsetX, e.offsetY);
  };
  canvas.onkeydown = (e) => {
    const actions = {
      "+": () => zoom(1.5),
      "-": () => zoom(1 / 1.5),
      "=": () => zoom(1.5),
      ArrowUp: () => move(0, 60),
      ArrowDown: () => move(0, -60),
      ArrowLeft: () => move(60, 0),
      ArrowRight: () => move(-60, 0),
      Home: fit,
    };
    if (Object.hasOwn(actions, e.key)) {
      e.preventDefault();
      actions[e.key]();
    }
  };
  function save(ext, text) {
    const url = URL.createObjectURL(
      new Blob([text], {
        type: ext === "csv" ? "text/csv" : "application/geo+json",
      }),
    );
    const a = document.createElement("a");
    a.download = key() + "-" + field("roads") + "-" + choice.scheme + "." + ext;
    a.href = url;
    a.click();
    setTimeout(() => URL.revokeObjectURL(url), 30000);
  }
  el("download").onclick = () => {
    const features = [];
    for (const { id, r, paid, duties } of choice.hired.values()) {
      for (const [direction, path] of [
        ["outward", r.path],
        ["return", r.return_path],
      ]) {
        if (!path) continue;
        features.push({
          type: "Feature",
          properties: {
            network: key(),
            station: id,
            route: r.round,
            direction,
            duties,
            paid_per_route: paid,
            flags: r.flags.join(", "),
            verified: false,
          },
          geometry: { type: "LineString", coordinates: path },
        });
      }
    }
    save(
      "geojson",
      JSON.stringify({
        type: "FeatureCollection",
        network: key(),
        scheme: choice.scheme,
        assumptions: params,
        features,
        attribution:
          "© OpenStreetMap contributors ODbL 1.0, WorldPop CC BY 4.0",
      }),
    );
  };
  el("csv").onclick = () => {
    const fields = [
      "scheme",
      "served",
      "duties",
      "people",
      "legs",
      "paid",
      "cost",
      "expense",
      "outside",
      "income",
      "first",
      "gain",
    ];
    const csv = [
      ["network", "roads", ...Object.keys(params), ...fields].join(","),
      ...results.map((x) =>
        [
          key(),
          field("roads"),
          ...Object.values(params),
          ...fields.map((k) => x[k]),
        ].join(","),
      ),
    ];
    save("csv", csv.join("\n") + "\n");
  };
  function reset() {
    for (const [id, v] of Object.entries(base)) el(id).value = v;
  }
  async function start() {
    const raw = atob(el("raw").textContent.trim());
    const bytes = Uint8Array.from(raw, (x) => x.charCodeAt(0));
    const stream = new Blob([bytes])
      .stream()
      .pipeThrough(new DecompressionStream("gzip"));
    data = await new Response(stream).json();
    el("raw").remove();
    duty = data.terms.duty;
    market = data.terms.market;
    base = {
      price: duty.daily_usd,
      fare: market.fare_usd,
      cycle: duty.cycle_min,
      share: market.feed_share * 100,
      new: market.additional * 100,
      ends: market.legs_per_journey,
    };
    el("network").replaceChildren(
      ...["Order1", ...Object.keys(data.layouts).filter((k) => k !== "Order1")].map(
        (k) => new Option(names[k] || k, k),
      ),
    );
    el("network").onchange = setNetwork;
    el("scheme").onchange = update;
    el("station").onchange = () => {
      selected = 0;
      showRoute();
      focus();
    };
    el("roads").onchange = () => {
      selected = 0;
      update();
      fit();
    };
    el("assumptions").oninput = update;
    el("assumptions").onchange = update;
    el("reset").onclick = () => {
      reset();
      update();
    };
    el("focus").onclick = focus;
    el("fit").onclick = fit;
    el("in").onclick = () => zoom(1.65);
    el("out").onclick = () => zoom(1 / 1.65);
    new ResizeObserver(() => {
      if (chart && chart.zoom === home && !drag) fit();
      else schedule();
    }).observe(canvas);
    el("app").hidden = false;
    reset();
    setNetwork();
    el("status").hidden = true;
  }
  start().catch((error) => {
    show(
      "status",
      "Could not read the local maps. Open this file in a browser with gzip stream support. " +
        error.message,
    );
    console.error(error);
  });
})();
