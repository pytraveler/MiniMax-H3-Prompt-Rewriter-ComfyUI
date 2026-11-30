import { app } from "../../scripts/app.js";
import { ask, confirmed, element, footNote, frame } from "./mmx_window.js";
import { installStyle, onRefresh, repaintOn, replaceWithDom, setWidgetValue, widgetNamed } from "./mmx_controls.js";
import { STACK_NODE, STACK_STATE, stackInventory, stackPreviewUrl } from "./refmod_stack.js";
import { refreshAll } from "./refmods.js";

const LIST = "/minimax_h3_rewriter/refmods?members=1";
const PRESETS = "/minimax_h3_rewriter/refmods/stack-presets";
const MAX_PICKS = 64;
const MAX_COMPONENTS = 128;
const CHANNELS = ["visual", "audio"];
const DEFAULTS = { enabled: true, strength: 1, copies: 1 };
const STATE = new WeakMap();
let catalogue = new Map();
let loaded = false;
let libraryRequest = null;
let opened = null;

const STYLE = `
.mmx-stack { width: 100%; height: 100%; display: flex; flex-direction: column; gap: 8px;
    min-width: 0; font: 11px system-ui, sans-serif; color: var(--input-text, #ddd); }
.mmx-stack[hidden] { display: none; }
.mmx-stack-tools, .mmx-stack-presets { display: flex; align-items: center; gap: 6px; min-width: 0; }
.mmx-stack-stat { margin-left: auto; color: var(--descrip-text, #aaa); }
.mmx-stack-list { display: grid; gap: 8px; align-content: start; overflow: auto; min-height: 0; }
.mmx-stack-card { background: var(--comfy-menu-bg, #242428); padding: 8px; border-radius: 4px;
    display: grid; grid-template-columns: 36px minmax(0, 1fr); align-items: center; gap: 8px; }
.mmx-stack-card-controls { display: grid; min-width: 0; gap: 4px; }
.mmx-stack-card.mmx-stack-off { opacity: .6; }
.mmx-stack-card img, .mmx-stack-icon { display: block; width: 36px; height: 36px; object-fit: cover;
    border-radius: 3px; background: var(--comfy-input-bg, #424249); }
.mmx-stack-icon { display: grid; place-items: center; font-size: 9px; }
.mmx-stack-head, .mmx-stack-channel { display: flex; align-items: center; gap: 8px; }
.mmx-stack-head span, .mmx-stack-name { flex: 1; min-width: 0; white-space: nowrap;
    overflow: hidden; text-overflow: ellipsis; }
.mmx-stack-channel { flex-wrap: wrap; gap: 5px 12px; }
.mmx-stack-channel > label { display: flex; align-items: center; gap: 6px; white-space: nowrap; }
.mmx-stack-channel > label:first-child { flex: 0 0 60px; }
.mmx-stack input[type="checkbox"] { margin: 0; }
.mmx-stack-channel input[type="number"] { box-sizing: border-box; width: 54px; padding: 2px 4px; }
.mmx-stack-library .mmx-stack-list { max-height: 52vh; padding: 4px; }
.mmx-stack-library .mmx-stack-card { grid-template-columns: auto 36px minmax(0, 1fr) auto; cursor: pointer; }
.mmx-stack-library .mmx-stack-card.mmx-stack-added { cursor: default; }
.mmx-stack-library .mmx-stack-controls { display: flex; flex-direction: column; gap: 8px; }
.mmx-stack-library :is(.mmx-stack-tools, .mmx-stack-presets) {
    align-items: stretch; justify-content: flex-start; margin: 0; gap: 8px; }
.mmx-stack-library .mmx-stack-search { flex: 1; min-width: 0; }
.mmx-stack-library .mmx-stack-tools > select { flex: 0 0 auto; width: auto; }
.mmx-stack-library .mmx-stack-presets { flex-wrap: wrap; }
.mmx-stack-library .mmx-stack-presets :is(select, input[type="text"]) { flex: 1 1 132px; min-width: 0; width: auto; }
.mmx-stack-missing { color: #ff9898; }
`;

function picks(node) {
    try {
        const parsed = JSON.parse(widgetNamed(node, STACK_STATE).value);
        return parsed?.version === 1 && Array.isArray(parsed.entries) ? parsed.entries : [];
    } catch { return []; }
}

function update(node, entries) {
    setWidgetValue(node, STACK_STATE, JSON.stringify({ version: 1, entries }));
    refreshAll(node.graph);
}

function entryId() {
    return Array.from(crypto.getRandomValues(new Uint8Array(16)), (byte) => byte.toString(16).padStart(2, "0")).join("");
}

function button(label, action, title = "") {
    const node = element("button", "", label);
    node.type = "button";
    if (title) { node.title = title; node.setAttribute("aria-label", title); }
    node.onclick = (event) => { event.stopPropagation(); action(); };
    return node;
}

function checkbox(checked, label, change) {
    const input = element("input");
    input.type = "checkbox";
    input.checked = checked;
    input.setAttribute("aria-label", label);
    input.onchange = () => change(input.checked);
    return input;
}

function decodedPosters(manifest, entries) {
    const visualPicks = new Set(entries.filter((row) => catalogue.get(row.name)?.visual
        && row.enabled !== false && row.visual?.enabled !== false && (row.visual?.strength ?? DEFAULTS.strength) > 0)
        .map((row) => row.name));
    const posters = new Map();
    for (const entry of manifest?.entries ?? []) {
        // The node's own picks follow its upstream components in the manifest.
        if (entry.kind !== "audio" && visualPicks.has(entry.name)) {
            posters.set(entry.name, manifest.previews?.[entry.source]?.thumb);
        }
    }
    return posters;
}

function poster(item, decoded) {
    const src = item?.preview ? stackPreviewUrl(item.name) : decoded;
    const placeholder = () => {
        const icon = element("span", "mmx-stack-icon", item?.audio && !item.visual ? "AUD" : "MOD");
        if (item?.visual) icon.title = "Connect the H3 video VAE to 'vae' and run the stack to build a preview.";
        return icon;
    };
    if (!src) return placeholder();
    const image = element("img");
    image.alt = "";
    image.loading = "lazy";
    image.onerror = () => {
        if (decoded && image.getAttribute("src") !== decoded) image.src = decoded;
        else image.replaceWith(placeholder());
    };
    image.src = src;
    return image;
}

function library(refresh = false, signal) {
    if (loaded && !refresh) return Promise.resolve(true);
    if (libraryRequest) return libraryRequest;
    libraryRequest = ask(LIST, undefined, { signal }).then(({ ok, payload }) => {
        if (!ok || !Array.isArray(payload.items)) return false;
        catalogue = new Map(payload.items.map((item) => [item.name, item]));
        loaded = true;
        refreshAll();
        return true;
    }).finally(() => { libraryRequest = null; });
    return libraryRequest;
}

function reorder(entries, id, other) {
    const from = entries.findIndex((entry) => entry.id === id);
    const to = entries.findIndex((entry) => entry.id === other);
    if (from < 0 || to < 0 || from === to) return entries;
    const next = [...entries];
    next.splice(to, 0, next.splice(from, 1)[0]);
    return next;
}

function channelRow(node, row, channel) {
    const config = { ...DEFAULTS, ...row[channel] };
    const strip = element("div", "mmx-stack-channel");
    const label = channel === "visual" ? "Look" : "Sound";
    const patch = (field, value) => update(node, picks(node).map((entry) =>
        entry.id === row.id ? { ...entry, [channel]: { ...config, [field]: value } } : entry));
    const enabled = element("label");
    enabled.append(checkbox(config.enabled, `${row.name} ${label}`, (value) => patch("enabled", value)), label);
    strip.append(enabled);
    for (const [field, title, min, max, step] of [
        ["strength", "Strength", 0, 1, 0.05], ["copies", "Copies", 1, MAX_COMPONENTS, 1],
    ]) {
        const tag = element("label", "", title);
        const input = element("input");
        input.type = "number";
        Object.assign(input, { min, max, step, value: config[field] });
        input.setAttribute("aria-label", `${row.name} ${label} ${title}`);
        input.onchange = () => {
            let value = input.valueAsNumber;
            if (!Number.isFinite(value)) { input.value = config[field]; return; }
            if (field === "copies") value = Math.round(value);
            patch(field, Math.max(min, Math.min(max, value)));
        };
        tag.append(input);
        strip.append(tag);
    }
    return strip;
}

function render(node) {
    const state = STATE.get(node);
    const entries = picks(node);
    const manifest = stackInventory(node);
    const decoded = decodedPosters(manifest, entries);
    state.list.replaceChildren();
    let active = 0, copies = 0, tokens = 0;
    for (const [index, row] of entries.entries()) {
        const item = catalogue.get(row.name);
        const card = element("div", "mmx-stack-card");
        card.classList.toggle("mmx-stack-off", row.enabled === false);
        card.dataset.entry = row.id;
        const controls = element("div", "mmx-stack-card-controls");
        const head = element("div", "mmx-stack-head");
        const title = element("span", !item && loaded ? "mmx-stack-missing" : "", row.name);
        title.title = !item && loaded ? "Missing from the RefMod library" : row.name;
        title.draggable = true;
        title.ondragstart = (event) => {
            state.dragged = row.id;
            event.dataTransfer.setData("text/plain", row.id);
            event.stopPropagation();
        };
        title.ondragend = () => { state.dragged = null; };
        card.ondragover = (event) => { if (state.dragged) event.preventDefault(); };
        card.ondrop = (event) => {
            if (!state.dragged) return;
            event.preventDefault();
            event.stopPropagation();
            update(node, reorder(entries, state.dragged, row.id));
            state.dragged = null;
        };
        head.append(checkbox(row.enabled !== false, `Enable ${row.name}`, (enabled) =>
            update(node, entries.map((entry) => entry.id === row.id ? { ...entry, enabled } : entry))), title);
        const up = button("↑", () => update(node, reorder(entries, row.id, entries[index - 1]?.id)), "Move up");
        const down = button("↓", () => update(node, reorder(entries, row.id, entries[index + 1]?.id)), "Move down");
        up.disabled = index === 0;
        down.disabled = index === entries.length - 1;
        head.append(up, down, button("×", () => update(node, entries.filter((entry) => entry.id !== row.id)), "Remove RefMod"));
        controls.append(head);
        for (const channel of CHANNELS) {
            if (!item?.[channel]) continue;
            controls.append(channelRow(node, row, channel));
            const config = { ...DEFAULTS, ...row[channel] };
            if (row.enabled !== false && config.enabled && config.strength > 0) {
                active++;
                copies += config.copies - 1;
                tokens += item[channel].tokens * config.copies;
            }
        }
        card.append(poster(item, decoded.get(row.name)), controls);
        state.list.append(card);
    }
    const upstream = manifest?.entries.length;
    const count = `${entries.length} picks · ${active} channels · ${copies} extra copies · ${tokens.toLocaleString()} tokens`;
    state.stat.textContent = count;
    state.stat.title = upstream === undefined ? count : `${upstream} components including upstream on the last run.`;
    state.stat.classList.toggle("mmx-stack-missing", active + copies > MAX_COMPONENTS);
    node.setDirtyCanvas?.(true, true);
}

function openLibrary(node) {
    opened?.close();
    const read = new AbortController();
    const made = frame(true, { size: "refmod-stack", onClose: () => { read.abort(); opened = null; } });
    opened = { node, close: made.close };
    const panel = made.panel;
    panel.classList.add("mmx-stack-library");
    const note = footNote();
    const selected = new Set();
    const search = element("input", "mmx-stack-search");
    search.placeholder = "Find RefMods";
    search.type = "search";
    const filter = element("select");
    for (const [value, label] of [["all", "All"], ["visual", "Look"], ["audio", "Sound"], ["both", "Look and sound"]]) {
        const option = element("option", "", label);
        option.value = value;
        filter.append(option);
    }
    const list = element("div", "mmx-stack-list");
    const selectPreset = element("select");
    selectPreset.setAttribute("aria-label", "RefMod Stack preset");
    const presetName = element("input");
    presetName.type = "text";
    presetName.placeholder = "Preset name";
    presetName.maxLength = 80;
    let presets = {};

    const add = button("Add selected", () => {
        const entries = picks(node);
        const added = new Set(entries.map((entry) => entry.name));
        const names = [...selected].filter((name) => !added.has(name) && catalogue.has(name));
        if (!names.length) return paint();
        if (entries.length + names.length > MAX_PICKS) return note.say(`Select up to ${MAX_PICKS} picks in the stack.`, true);
        update(node, [...entries, ...names.map((name) => ({ id: entryId(), name, enabled: true }))]);
        made.close();
    });
    add.className = "mmxlib-go";

    function paint() {
        const text = search.value.trim().toLowerCase();
        const entries = picks(node);
        const added = new Set(entries.map((entry) => entry.name));
        const decoded = decodedPosters(stackInventory(node), entries);
        for (const name of selected) if (added.has(name) || !catalogue.has(name)) selected.delete(name);
        list.replaceChildren();
        for (const item of catalogue.values()) {
            if (!item.name.toLowerCase().includes(text)) continue;
            const kind = filter.value;
            if (kind === "both" ? !(item.visual && item.audio) : kind !== "all" && !item[kind]) continue;
            const inStack = added.has(item.name);
            const label = element("label", inStack ? "mmx-stack-card mmx-stack-added" : "mmx-stack-card");
            const name = element("span", "mmx-stack-name", item.name);
            name.title = inStack ? `${item.name} is already in the stack` : item.name;
            const summary = [item.visual?.kind, item.audio ? "audio" : null].filter(Boolean).join(" + ");
            const check = checkbox(inStack || selected.has(item.name), item.name, (on) => {
                if (on) selected.add(item.name);
                else selected.delete(item.name);
                add.disabled = !selected.size;
            });
            check.disabled = inStack;
            label.append(check, poster(item, decoded.get(item.name)), name, element("span", "", summary));
            list.append(label);
        }
        if (!list.children.length) list.append(element("div", "mmxlib-problem", "No matching RefMods."));
        add.disabled = !selected.size;
    }

    async function fetchPresets(body) {
        const { ok, payload } = await ask(PRESETS, body, { signal: read.signal });
        if (read.signal.aborted) return;
        if (!ok) { note.say(payload.error || "Could not read RefMod Stack presets.", true); return; }
        presets = payload.presets ?? {};
        selectPreset.replaceChildren(element("option", "", "Choose preset"));
        selectPreset.firstChild.value = "";
        for (const name of Object.keys(presets).sort((a, b) => a.localeCompare(b))) {
            const option = element("option", "", name);
            option.value = name;
            selectPreset.append(option);
        }
        selectPreset.value = body?.action === "save" ? body.name : "";
        if (body) note.say(body.action === "save" ? "Preset saved." : "Preset deleted.");
    }

    search.oninput = paint;
    filter.onchange = paint;
    selectPreset.onchange = () => { presetName.value = selectPreset.value; };
    const browse = element("div", "mmx-stack-tools mmxlib-row");
    browse.append(search, filter, button("Refresh", async () => {
        note.say("Refreshing the library...");
        const ok = await library(true, read.signal);
        if (read.signal.aborted) return;
        note.say(ok ? "" : "Could not refresh the library.", !ok);
        paint();
    }));
    const presetButtons = element("div", "mmx-stack-presets mmxlib-row");
    presetButtons.append(selectPreset, button("Load preset", () => {
        const raw = presets[selectPreset.value];
        if (!raw) return;
        try {
            const saved = JSON.parse(raw);
            if (saved.version !== 1 || !Array.isArray(saved.entries)) throw Error();
            update(node, saved.entries);
            paint();
            const missing = saved.entries.filter((one) => !catalogue.has(one.name)).map((one) => one.name);
            note.say(missing.length ? `Missing RefMods: ${[...new Set(missing)].join(", ")}` : "Preset loaded.", !!missing.length);
        } catch { note.say("Unsupported RefMod Stack preset.", true); }
    }), presetName, button("Save preset", () => {
        const name = presetName.value.trim();
        if (!name) { presetName.focus(); return note.say("Enter a preset name.", true); }
        fetchPresets({ action: "save", name, state: widgetNamed(node, STACK_STATE).value });
    }), button("Delete preset", async () => {
        const name = selectPreset.value;
        if (name && await confirmed(`Delete preset '${name}'?`, { ok: "Delete", danger: true })
                && !read.signal.aborted) fetchPresets({ action: "delete", name });
    }));
    const actions = element("div", "mmxlib-row");
    actions.append(button("Close", made.close), add);
    const controls = element("div", "mmx-stack-controls");
    controls.append(browse, presetButtons, list, note.holder, actions);
    panel.append(element("h3", "mmxlib-title", "RefMod library"), controls);
    paint();
    library(false, read.signal).then((ok) => {
        if (read.signal.aborted) return;
        paint();
        if (!ok) note.say("Could not read the library.", true);
    });
    fetchPresets();
    search.focus();
}

function build(node) {
    installStyle("minimax-h3-refmod-stack-style", STYLE);
    const holder = element("div", "mmx-stack");
    const tools = element("div", "mmx-stack-tools");
    const list = element("div", "mmx-stack-list");
    const stat = element("span", "mmx-stack-stat");
    tools.append(button("Browse RefMods", () => openLibrary(node)), stat);
    holder.append(tools, list);
    STATE.set(node, { list, stat, dragged: null });
    onRefresh(node, () => render(node));
    replaceWithDom(node, STACK_STATE, "minimaxh3_refmod_stack", holder,
        () => 30 + Math.min(picks(node).length, 6) * 94);
    render(node);
    library();
}

app.registerExtension({
    name: "minimax_h3_rewriter.refmod_stack_widgets",
    afterConfigureGraph() { opened?.close(); },
    beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name !== STACK_NODE) return;
        repaintOn(nodeType, build);
        const removed = nodeType.prototype.onRemoved;
        nodeType.prototype.onRemoved = function () {
            if (opened?.node === this) opened.close();
            return removed?.apply(this, arguments);
        };
    },
});
