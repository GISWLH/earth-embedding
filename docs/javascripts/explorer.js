/* Curtain comparison of embedding layers. Data: scripts/build_explorer_assets.py. */
(() => {
  "use strict";

  const root = document.querySelector("[data-explorer]");
  if (!root) return;

  const site = new URL("../", document.currentScript.src);
  const assets = new URL("assets/explorer/", site);
  const SIDES = ["left", "right"];
  const TYPES = [
    ["reference", "Reference"],
    ["image", "Image encoder"],
    ["location", "Location encoder"],
    ["product", "Precomputed product"],
    ["prediction", "Prediction"],
  ];
  const TYPE_NAMES = Object.fromEntries(TYPES);
  const SMOOTH_ABOVE = 512; // columns; denser rasters have cells smaller than a screen pixel

  const state = { scene: null, left: null, right: null, linked: true, split: 50 };
  const ui = { left: {}, right: {} };
  let manifest;

  function h(tag, props = {}, ...children) {
    const node = document.createElement(tag);
    for (const [key, value] of Object.entries(props)) {
      if (key === "class") node.className = value;
      else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
      else node.setAttribute(key, value);
    }
    node.append(...children);
    return node;
  }

  /* ---- data ---- */

  const layerOf = (side) => state.scene.layers.find((l) => l.id === state[side].id);
  const shownStep = (side) => layerOf(side).steps[state[side].grain] || layerOf(side).steps[0];

  function cellSize(side) {
    const [x0, y0, x1, y1] = layerOf(side).extent || [0, 0, 1, 1];
    const [rows, cols] = shownStep(side).grid;
    return [((x1 - x0) * state.scene.size[0]) / cols, ((y1 - y0) * state.scene.size[1]) / rows];
  }

  function widthText(side) {
    const width = cellSize(side)[0];
    if (state.scene.unit === "°") return `${+width.toFixed(1)}°`;
    if (width >= 995) return `${(width / 1000).toFixed(1)} km`;
    return `${width.toFixed(width < 20 ? 1 : 0)} m`;
  }

  function sizeText([width, height]) {
    if (state.scene.unit === "°") return `${+width.toFixed(1)}° × ${+height.toFixed(1)}°`;
    if (Math.max(width, height) < 995) {
      const digits = width < 20 ? 1 : 0;
      return `${width.toFixed(digits)} × ${height.toFixed(digits)} m`;
    }
    return `${(width / 1000).toFixed(1)} × ${(height / 1000).toFixed(1)} km`;
  }

  /* ---- controls ---- */

  function buildSide(side) {
    const title = side === "left" ? "Left" : "Right";
    const parts = ui[side];
    parts.select = h("select", {
      "aria-label": `${title} layer`,
      onchange: (event) => setLayer(side, event.target.value),
    });
    parts.range = h("input", {
      type: "range", min: 0, step: 1, "aria-label": `${title} grain`,
      oninput: (event) => setGrain(side, Number(event.target.value)),
    });
    parts.grain = h("output", { class: "ee-grain" });
    const step = (delta, label, sign) =>
      h("button", {
        type: "button", class: "ee-step", "aria-label": `${label}, ${side} side`,
        onclick: () => {
          const list = [...parts.select.options].map((option) => option.value);
          const next = (list.indexOf(state[side].id) + delta + list.length) % list.length;
          setLayer(side, list[next]);
        },
      }, sign);
    return h("div", { class: `ee-side ee-${side}` },
      h("div", { class: "ee-pick" },
        h("span", { class: "ee-label" }, title),
        step(-1, "Previous layer", "‹"), parts.select, step(1, "Next layer", "›")),
      h("label", { class: "ee-range" },
        h("span", { class: "ee-label" }, "Grain"), parts.range, parts.grain));
  }

  function buildStage() {
    for (const side of SIDES) {
      ui[side].frame = h("div", { class: "ee-frame" });
      ui[side].tag = h("span", { class: "ee-tag" });
      ui[side].layer = h("div", { class: `ee-layer ee-layer-${side}` },
        ui[side].frame, ui[side].tag);
    }
    ui.cell = h("div", { class: "ee-cell", hidden: "" });
    ui.handle = h("div", {
      class: "ee-handle", role: "slider", tabindex: "0", "aria-label": "Curtain position",
      "aria-valuemin": 0, "aria-valuemax": 100, onkeydown: moveByKey,
    }, h("span", { class: "ee-grip", "aria-hidden": "true" }, "‹ ›"));
    ui.stage = h("div", { class: "ee-stage" },
      ui.right.layer, ui.left.layer, ui.cell, ui.handle);

    const drag = (event) => {
      const box = ui.stage.getBoundingClientRect();
      setSplit(((event.clientX - box.left) / box.width) * 100);
    };
    ui.stage.addEventListener("pointerdown", (event) => {
      if (event.button !== 0) return;
      ui.stage.setPointerCapture(event.pointerId);
      ui.handle.focus({ preventScroll: true });
      drag(event);
      event.preventDefault();
    });
    ui.stage.addEventListener("pointermove", (event) => {
      if (ui.stage.hasPointerCapture(event.pointerId)) drag(event);
      inspect(event);
    });
    ui.stage.addEventListener("pointerleave", clearInspection);
    return ui.stage;
  }

  function moveByKey(event) {
    const step = event.shiftKey ? 10 : 2;
    const target = {
      ArrowLeft: state.split - step, ArrowDown: state.split - step,
      ArrowRight: state.split + step, ArrowUp: state.split + step,
      Home: 0, End: 100,
    }[event.key];
    if (target === undefined) return;
    event.preventDefault();
    setSplit(target);
  }

  function setSplit(value) {
    state.split = Math.min(100, Math.max(0, value));
    ui.stage.style.setProperty("--split", `${state.split}%`);
    ui.handle.setAttribute("aria-valuenow", Math.round(state.split));
    ui.handle.setAttribute("aria-valuetext", `${Math.round(state.split)}% left layer`);
  }

  /* ---- pointer readout ---- */

  function inspect(event) {
    const box = ui.stage.getBoundingClientRect();
    const u = (event.clientX - box.left) / box.width;
    const v = (event.clientY - box.top) / box.height;
    if (u < 0 || u >= 1 || v < 0 || v >= 1) return clearInspection();

    const [nw, ne, se, sw] = state.scene.corners;
    const [lon, lat] = [0, 1].map((k) =>
      (1 - v) * ((1 - u) * nw[k] + u * ne[k]) + v * ((1 - u) * sw[k] + u * se[k]));
    const span = Math.abs(ne[0] - nw[0]);
    const digits = span > 90 ? 0 : span > 0.5 ? 2 : 4;
    const place = `${Math.abs(lat).toFixed(digits)}° ${lat < 0 ? "S" : "N"}, ` +
      `${Math.abs(lon).toFixed(digits)}° ${lon < 0 ? "W" : "E"}`;

    const classes = [];
    for (const side of SIDES) {
      const layer = layerOf(side);
      if (!layer.legend) continue;
      const cell = cellAt(side, u, v);
      const code = shownStep(side).classes[cell.row * cell.cols + cell.col];
      const entry = layer.legend.find((item) => item.code === code);
      classes.push(`${side}: ${entry ? entry.name : "not scored"}`);
    }
    ui.readout.textContent = [place, ...classes].join("  ·  ");

    const side = u * 100 < state.split ? "left" : "right";
    const cell = cellAt(side, u, v);
    const wide = (cell.width * box.width) >= 6;
    ui.cell.hidden = !wide;
    if (wide) {
      ui.cell.style.left = `${cell.x * 100}%`;
      ui.cell.style.top = `${cell.y * 100}%`;
      ui.cell.style.width = `${cell.width * 100}%`;
      ui.cell.style.height = `${cell.height * 100}%`;
    }
  }

  function cellAt(side, u, v) {
    const [x0, y0, x1, y1] = layerOf(side).extent || [0, 0, 1, 1];
    const [rows, cols] = shownStep(side).grid;
    const width = (x1 - x0) / cols;
    const height = (y1 - y0) / rows;
    const col = Math.floor((u - x0) / width);
    const row = Math.floor((v - y0) / height);
    return { row, col, cols, width, height, x: x0 + col * width, y: y0 + row * height };
  }

  function clearInspection() {
    ui.cell.hidden = true;
    ui.readout.textContent = "Drag the curtain. Point at the map to read a position.";
  }

  /* ---- state changes ---- */

  function setLayer(side, id) {
    state[side].id = id;
    refresh(side);
    remember();
  }

  function setGrain(side, grain) {
    for (const each of state.linked ? SIDES : [side]) {
      state[each].grain = grain;
      refresh(each);
    }
    remember();
  }

  function setScene(id, left, right) {
    state.scene = manifest.scenes.find((scene) => scene.id === id);
    const [width, height] = state.scene.size;
    ui.stage.style.setProperty("--ratio", width / height);
    for (const button of ui.scenes.children) {
      button.setAttribute("aria-pressed", String(button.dataset.scene === id));
    }
    ui.summary.textContent = state.scene.summary;
    state.left = { id: left[0], grain: left[1] };
    state.right = { id: right[0], grain: right[1] };
    setLinked(left[1] === right[1]);
    for (const side of SIDES) {
      const groups = TYPES.map(([type, label]) => {
        const layers = state.scene.layers.filter((layer) => layer.type === type);
        return layers.length && h("optgroup", { label },
          ...layers.map((layer) => h("option", { value: layer.id }, layer.name)));
      });
      ui[side].select.replaceChildren(...groups.filter(Boolean));
      ui[side].range.max = state.scene.steps.length - 1;
      refresh(side);
    }
    clearInspection();
  }

  function setLinked(linked) {
    state.linked = linked;
    ui.link.checked = linked;
  }

  function refresh(side) {
    const layer = layerOf(side);
    const { grain } = state[side];
    const step = shownStep(side);
    const label = grain === 0 ? "Native" : `≥ ${state.scene.steps[grain]}`;
    ui[side].select.value = layer.id;
    ui[side].range.value = grain;
    ui[side].range.setAttribute("aria-valuetext", label);
    ui[side].grain.textContent = label;
    ui[side].tag.textContent = `${layer.name} · ${widthText(side)}`;
    ui[side].facts.replaceChildren(...facts(side, layer, step, grain));
    draw(side, layer, step);
  }

  function facts(side, layer, step, grain) {
    const name = layer.page
      ? h("a", { href: new URL(layer.page, site).href }, layer.name)
      : layer.name;
    const [rows, cols] = step.grid;
    const kept = grain > 0 && !layer.steps[grain];
    const native = grain === 0 || kept || step === layer.steps[0];
    const lines = [
      h("p", { class: "ee-name" }, h("strong", {}, name), ` ${TYPE_NAMES[layer.type]}`),
      h("p", {},
        `${cols.toLocaleString("en")} × ${rows.toLocaleString("en")} cells of ` +
        `${sizeText(cellSize(side))}${native ? " (native)" : ""}`,
        layer.dim ? `, ${layer.dim.toLocaleString("en")} dimensions` : ""),
      h("p", {}, layer.input),
    ];
    if (kept) lines.push(h("p", { class: "ee-hint" }, "Already coarser than the chosen grain."));
    if (layer.note) lines.push(h("p", {}, layer.note));
    if (layer.placement && !layer.placement.confirmed) {
      lines.push(h("p", { class: "ee-warning" },
        "Position not confirmed: this archived grid matches the scene no better as stored " +
        "than when flipped or turned."));
    }
    if (layer.legend) {
      lines.push(h("ul", { class: "ee-legend" }, ...layer.legend.map((item) =>
        h("li", {}, h("i", { style: `background:${item.colour}` }), item.name))));
    }
    return lines;
  }

  async function draw(side, layer, step) {
    const parts = ui[side];
    const ticket = (parts.ticket = (parts.ticket || 0) + 1);
    const image = new Image();
    image.alt = "";
    image.draggable = false;
    image.className = step.grid[1] > SMOOTH_ABOVE ? "" : "ee-cells";
    const [x0, y0, x1, y1] = layer.extent || [0, 0, 1, 1];
    image.style.left = `${x0 * 100}%`;
    image.style.top = `${y0 * 100}%`;
    image.style.width = `${(x1 - x0) * 100}%`;
    image.style.height = `${(y1 - y0) * 100}%`;
    image.src = new URL(step.src, assets).href;
    parts.layer.classList.add("ee-loading");
    let failed = false;
    try {
      await image.decode();
    } catch {
      failed = true;
    }
    if (ticket !== parts.ticket) return; // a newer choice is already loading
    parts.layer.classList.remove("ee-loading");
    parts.frame.replaceChildren(failed
      ? h("p", { class: "ee-failed" }, `Could not load ${layer.name}.`)
      : image);
  }

  /* ---- shareable address ---- */

  function remember() {
    const url = new URL(location.href);
    url.searchParams.set("scene", state.scene.id);
    for (const side of SIDES) {
      url.searchParams.set(side, `${state[side].id}.${state[side].grain}`);
    }
    history.replaceState(history.state, "", url);
  }

  function fromAddress() {
    const query = new URLSearchParams(location.search);
    const scene = manifest.scenes.find((item) => item.id === query.get("scene"));
    if (!scene) return null;
    const sides = SIDES.map((side) => {
      const [id, grain] = (query.get(side) || "").split(".");
      const valid = scene.layers.some((layer) => layer.id === id) && scene.steps[Number(grain)];
      return valid ? [id, Number(grain)] : null;
    });
    return sides.every(Boolean) ? [scene.id, ...sides] : null;
  }

  const firstView = (scene) => {
    const preset = manifest.presets.find((item) => item.scene === scene.id);
    return [scene.id, preset.left, preset.right];
  };

  /* ---- start ---- */

  function build() {
    ui.scenes = h("div", { class: "ee-scenes", role: "group", "aria-label": "Area" },
      ...manifest.scenes.map((scene) => h("button", {
        type: "button", "data-scene": scene.id,
        onclick: () => { setScene(...firstView(scene)); remember(); },
      }, scene.name)));
    ui.summary = h("p", { class: "ee-summary" });
    ui.link = h("input", {
      type: "checkbox",
      onchange: (event) => {
        setLinked(event.target.checked);
        if (state.linked) setGrain("left", state.left.grain);
      },
    });
    const presets = h("div", { class: "ee-presets", role: "group", "aria-label": "Examples" },
      ...manifest.presets.map((preset) => h("button", {
        type: "button",
        onclick: () => {
          setScene(preset.scene, preset.left, preset.right);
          setSplit(50);
          remember();
        },
      }, preset.name)));
    ui.readout = h("p", { class: "ee-readout" });
    const controls = h("div", { class: "ee-controls" }, buildSide("left"),
      h("label", { class: "ee-link" }, ui.link, "Same grain"), buildSide("right"));
    for (const side of SIDES) {
      ui[side].facts = h("div", { class: "ee-fact", "aria-live": "polite" });
    }
    root.replaceChildren(
      h("div", { class: "ee-top" }, ui.scenes, ui.summary), presets, controls, buildStage(),
      ui.readout, h("div", { class: "ee-facts" }, ui.left.facts, ui.right.facts),
      h("p", { class: "ee-credit" }, manifest.attribution));
    setSplit(50);
    setScene(...(fromAddress() || firstView(manifest.scenes[0])));
    root.classList.add("ee-ready");
  }

  fetch(new URL("manifest.json", assets))
    .then((response) => {
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      return response.json();
    })
    .then((data) => {
      manifest = data;
      build();
    })
    .catch((error) => {
      console.error("Explorer:", error);
      root.replaceChildren(h("p", {}, "The explorer could not load its data. The ",
        h("a", { href: new URL("tutorials/model-comparison/", site).href }, "static gallery"),
        " shows the same layers."));
    });
})();
