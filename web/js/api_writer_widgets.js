import { MULTICLIP, buildStory } from "./multiclip.js";
import { element, frame } from "./mmx_window.js";
import { app } from "../../scripts/app.js";
import { editHint, installTaskRows } from "./ref_edit.js";
import { STACK, stackAvailable, stackConnected, stackSlots } from "./refmod_stack.js";
import { api } from "../../scripts/api.js";
import { addDurationLimit, applyDurationCeiling } from "./duration_limit.js";
import { addApiWidgetMigration, moveApiControls } from "./api_writer_migration.js";
import { apiInputSwitches } from "./api_writer_slots.js";
import { modelControls } from "./api_writer_models.js";
import { previewFor, releasePreviews } from "./reference_previews.js";
import { addSlotSwitches } from "./slot_switches.js";
import { chipElement, installStripStyle, numberEntries, placeDragged, readInstructions,
    slotNumber, slots, stripHeight, writeInstruction } from "./reference_strip.js";
import { MARGIN, graphChanged, installBaseStyle, installStyle, onRefresh, ratiosHeight, refresh,
    renderRatios, renderSegments, repaintOn, replaceWithDom, setWidgetValue,
    showWidget, widgetNamed, widgetValues } from "./mmx_controls.js";

const NODE = "MiniMaxH3ApiUniversalWriter";
const STATE = "__minimaxH3ApiWriter";
const LAYOUT = "reference_layout";
const INSTRUCTIONS = "reference_instructions";
const ROLES = ["Picture", "Subject", "Video"];
const REF_TYPES = "IMAGE,VIDEO,AUDIO,H3_REWRITER_REFMOD";
const DESCRIPTIONS = "reference_descriptions";
const OPTION_WIDGETS = ["max_tokens", "response_format", "temperature", "timeout_seconds", "auto_download_guide",
    "video_sample_seconds", "video_max_seconds", "batch_video_fps", "audio_sample_rate", "repair_once"];
const profiles = new Map();
const activeNodes = new Set();
let profileProblem = "Connection details are loading.";
let refreshInputSwitches;

function layoutOf(node) {
    try {
        const parsed = JSON.parse(widgetNamed(node, LAYOUT)?.value || "{}");
        return { order: Array.isArray(parsed.order) ? parsed.order : [],
            off: Array.isArray(parsed.off) ? parsed.off : [], roles: parsed.roles || {}, subjects: parsed.subjects,
            sound: Array.isArray(parsed.sound) ? parsed.sound : [] };
    } catch {
        return { order: [], off: [], roles: {}, sound: [] };
    }
}

function entriesOf(node) {
    const layout = layoutOf(node);
    const isRefTask = widgetNamed(node, "task")?.value === "Ref2VA";
    const composite = isRefTask ? stackSlots(node, layout.off) : [];
    const connected = new Map([...slots(node, "ref_"), ...composite]
        .filter((one) => one.connected).map((one) => [one.name, one]));
    const order = [...new Set(layout.order.filter((name) => connected.has(name)))];
    order.push(...[...connected.keys()].filter((name) => !order.includes(name)).sort((a, b) => slotNumber(a) - slotNumber(b)));
    return numberEntries(order.map((name) => {
        const slot = connected.get(name);
        if (!slot.refmod) {
            const input = node.inputs.find((one) => one.name === name);
            const links = node.graph?.links;
            const link = links?.get ? links.get(input?.link) : links?.[input?.link];
            const source = node.graph?.getNodeById?.(link?.origin_id);
            const type = String(source?.outputs?.[link?.origin_slot]?.type || "").toUpperCase();
            if (["IMAGE", "VIDEO", "AUDIO"].includes(type)) slot.kind = type.toLowerCase();
        }
        const choices = slot.refmod ? ROLES.slice(0, 2) : ROLES;
        const role = slot.kind === "audio" ? "Audio" : slot.kind === "video" ? "Video"
            : choices.includes(layout.roles[name]) ? layout.roles[name] : "Picture";
        return { ...slot, on: !layout.off.includes(name) && slot.stackEnabled !== false, role,
            sound: slot.kind === "video" && !slot.refmod && layout.sound.includes(name) };
    }), isRefTask);
}

function descriptionsOf(node) {
    try {
        const value = JSON.parse(widgetNamed(node, DESCRIPTIONS)?.value || "{}");
        return value && typeof value === "object" && !Array.isArray(value) ? value : {};
    } catch { return {}; }
}

function changeLayout(node, change) {
    const layout = layoutOf(node);
    change(layout);
    widgetNamed(node, LAYOUT).value = JSON.stringify(layout);
    refresh(node);
    graphChanged();
}

function toggleReference(node, name) {
    changeLayout(node, (layout) => {
        if (layout.off.includes(name)) layout.off = layout.off.filter((slot) => slot !== name);
        else layout.off.push(name);
    });
}

export function instructionDialog(node, { title, fields, withClear, save }) {
    const state = node[STATE];
    if (!state || state.dialog) return;
    installStyle("minimax-h3-instructions-style", `
.mmxlib-panel.mmxlib-wide.mmx-instructions { width: min(620px, 94vw); }
.mmx-instructions .mmxlib-title { flex: none; }
.mmx-instructions-fields { display: flex; flex-direction: column; flex: 1 1 auto;
    min-height: 0; overflow: auto; gap: 12px; padding: 4px; margin: 4px -4px 0; }
.mmx-instructions-fields label { display: flex; flex: 1 1 auto; flex-direction: column;
    gap: 5px; font-size: 12px; color: var(--descrip-text, #aaa); }
.mmx-instructions-fields textarea { flex: 1 1 auto; height: 118px; line-height: 1.45; }
.mmx-instructions .mmxlib-row { flex: none; flex-wrap: wrap; margin-top: 12px; }
.mmx-instructions .mmx-instructions-clear { margin-right: auto; }
`);
    state.dialog = frame(true, {
        sticky: true, size: "reference-instructions-" + fields.length,
        onClose: () => { delete state.dialog; },
    });
    const { panel, close } = state.dialog;
    panel.classList.add("mmx-instructions");
    panel.setAttribute("aria-label", title);
    const body = element("div", "mmx-instructions-fields");
    const boxes = fields.map(({ label, value, placeholder }) => {
        const field = element("label", "", label);
        const box = element("textarea");
        box.value = value || "";
        box.placeholder = placeholder || "";
        field.append(box);
        body.append(field);
        return box;
    });
    const actions = element("div", "mmxlib-row");
    if (withClear) {
        const clear = element("button", "mmx-instructions-clear", "Clear");
        clear.onclick = () => {
            for (const box of boxes) box.value = "";
            boxes[0].focus();
        };
        actions.append(clear);
    }
    const cancel = element("button", "", "Cancel");
    const apply = element("button", "mmxlib-go", "Save instructions");
    cancel.onclick = close;
    apply.onclick = () => {
        if (node.graph) save(boxes.map((box) => box.value));
        close();
    };
    actions.append(cancel, apply);
    panel.append(element("h3", "mmxlib-title", title), body, actions);
    // Keep keyboard navigation inside the editor, including the window size button.
    panel.addEventListener("keydown", (event) => {
        if (event.key !== "Tab") return;
        const first = panel.querySelector("button");
        if (event.target !== (event.shiftKey ? first : apply)) return;
        event.preventDefault();
        (event.shiftKey ? apply : first).focus();
    });
    boxes[0].focus();
}

function editInstruction(node, entry, withClear = false) {
    const current = descriptionsOf(node)[entry.name];
    const fields = [{
        label: "Instructions",
        value: readInstructions(node, INSTRUCTIONS)[entry.name]?.text,
        placeholder: "Keep this character's clothes, use only the lighting from this image...",
    }, {
        label: withClear
            ? entry.kind === "audio" ? "Sound description (required; this checkpoint receives text for sound)"
                : "Optional description of this reference; saved RefMod descriptions are included."
            : "Description of this reference (required in descriptions mode; RefMods can use their saved description)",
        value: typeof current === "string" ? current : current?.text,
        placeholder: "Describe the visible scene, motion, or the sound actually present.",
    }];
    if (entry.kind === "video" && !entry.refmod) {
        fields.push({
            label: withClear ? "Clip sound description (required when sound is enabled)"
                : "Clip sound description (required when sound is included in descriptions mode)",
            value: current?.sound,
        });
    }
    const ref = entry.on ? `${entry.role} ${entry.number}` : entry.name;
    instructionDialog(node, {
        title: `${ref}: instructions and description`, fields, withClear,
        save([instruction, text, sound = current?.sound || ""]) {
            writeInstruction(node, INSTRUCTIONS, entry.name, instruction, true);
            const map = descriptionsOf(node);
            if (text.trim() || sound.trim()) map[entry.name] = { text, sound };
            else delete map[entry.name];
            widgetNamed(node, DESCRIPTIONS).value = JSON.stringify(map);
            refresh(node);
            graphChanged();
        },
    });
}

function startGesture(node, chip, role, entry, event, allowRoleChange = true) {
    if (event.button !== 0 || event.target.closest("button")) return;
    event.preventDefault();
    event.stopPropagation();
    const strip = chip.parentElement;
    const startX = event.clientX, startY = event.clientY;
    const onLabel = event.clientY <= role.getBoundingClientRect().bottom;
    let dragged = false;
    const move = (moved) => {
        if (!dragged && Math.hypot(moved.clientX - startX, moved.clientY - startY) < 6) return;
        dragged = true;
        node[STATE].dragging = true;
        chip.classList.add("mmx-dragging");
        placeDragged(strip, chip, moved.clientX, moved.clientY);
    };
    const release = () => {
        window.removeEventListener("pointermove", move, true);
        window.removeEventListener("pointerup", finish, true);
        window.removeEventListener("pointercancel", finish, true);
        node[STATE].dragging = false;
        chip.classList.remove("mmx-dragging");
        delete node[STATE].releaseGesture;
    };
    const finish = (finished) => {
        release();
        if (!node.graph || finished.type === "pointercancel") return refresh(node);
        changeLayout(node, (layout) => {
            if (dragged) layout.order = [...strip.children].map((child) => child.dataset.slot).filter(Boolean);
            else if (onLabel && entry.kind === "video" && !entry.refmod) {
                if (layout.sound.includes(entry.name)) layout.sound = layout.sound.filter((name) => name !== entry.name);
                else layout.sound.push(entry.name);
            } else if (onLabel && entry.kind === "image" && allowRoleChange) {
                const choices = entry.refmod ? ROLES.slice(0, 2) : ROLES;
                layout.roles[entry.name] = choices[(choices.indexOf(entry.role) + 1) % choices.length];
            }
            else if (onLabel) return;
            else if (layout.off.includes(entry.name)) layout.off = layout.off.filter((name) => name !== entry.name);
            else layout.off.push(entry.name);
        });
    };
    node[STATE].releaseGesture = release;
    window.addEventListener("pointermove", move, true);
    window.addEventListener("pointerup", finish, true);
    window.addEventListener("pointercancel", finish, true);
}

function syncSlots(node) {
    const state = node[STATE];
    if (!state || state.syncing) return;
    state.syncing = true;
    try {
        const refs = (node.inputs || []).filter((one) => /^ref_(?:[0-9]|1[01])$/.test(one.name));
        for (const input of refs) input.type = REF_TYPES;
        const free = refs.filter((one) => one.link == null);
        const keep = free[0];
        for (let index = (node.inputs?.length || 0) - 1; index >= 0; index--) {
            const input = node.inputs[index];
            if (free.includes(input) && input !== keep) node.removeInput(index);
        }
        if (!keep && refs.length < 12) {
            const names = new Set(refs.map((one) => one.name));
            const index = Array.from({ length: 12 }, (_, position) => position).find((position) => !names.has(`ref_${position}`));
            node.addInput(`ref_${index}`, REF_TYPES);
        }
    } finally {
        state.syncing = false;
    }
}

function render(node) {
    const state = node[STATE];
    if (!state || state.dragging) return;
    refreshInputSwitches?.();
    state.models.update();
    const entries = entriesOf(node);
    state.count = entries.length;
    releasePreviews(state.strip);
    state.strip.replaceChildren();
    for (const entry of entries) {
        const { chip, role } = chipElement(entry, false, previewFor(node, entry.name, entry.kind));
        const instruction = document.createElement("button");
        instruction.className = "mmx-instr";
        instruction.type = "button";
        const current = readInstructions(node, INSTRUCTIONS)[entry.name]?.text;
        instruction.classList.toggle("mmx-set", !!current);
        instruction.textContent = "+ instr";
        instruction.title = current || "Instructions and an optional text description for this reference";
        instruction.onclick = (event) => { event.stopPropagation(); editInstruction(node, entry); };
        chip.appendChild(instruction);
        chip.addEventListener("pointerdown", (event) => startGesture(node, chip, role, entry, event));
        editHint(node, entry, chip);
        state.strip.appendChild(chip);
    }
    if (!entries.length) state.strip.textContent = stackConnected(node) ? "Run Ref2VA to load the RefMod Stack chips."
        : "Connect images, video, audio or RefMods to ref_0 and the next free slot.";
    state.renderModes?.(entries, state.strip);
    renderSegments(state.tasks, widgetValues(node, "task").map((name) => {
        const pictures = entries.filter((entry) => !entry.stack && entry.on && entry.role === "Picture").length;
        const wanted = { I2VA: 1, FL2VA: 2, L2VA: 1 }[name];
        const why = name === "Ref2VA" && !entries.some((entry) => entry.on) && !stackAvailable(node, layoutOf(node).off)
            ? "Connect and enable at least one reference."
            : wanted !== undefined && pictures !== wanted ? `${name} needs ${wanted} enabled Picture reference(s); the strip has ${pictures}.` : "";
        return { label: name, on: widgetNamed(node, "task")?.value === name, shut: !!why,
            title: why || name, pick: () => setWidgetValue(node, "task", name) };
    }));
    renderRatios(node, state.ratios, "resolution");
    if (!state.story) applyDurationCeiling(node);
    const profile = profiles.get(widgetNamed(node, "profile_id")?.value);
    const model = state.models.selected();
    const modelId = widgetNamed(node, "model")?.value || profile?.model;
    const task = widgetNamed(node, "task")?.value;
    const enabled = entries.filter((entry) => entry.on);
    const described = widgetNamed(node, "media_mode")?.value === "descriptions";
    const repeating = widgetNamed(node, "repeat_last")?.value;
    const bypassing = widgetNamed(node, "bypass")?.value;
    const profileInput = node.inputs?.find((input) => input.name === "profile_id");
    const wiredProfile = profileInput?.link != null;
    const recipient = wiredProfile ? "Connection ID comes from a wire; its profile is selected during execution."
        : profile ? `${profile.name} / ${modelId}\n${profile.base_url}` : profileProblem;
    const contents = task === "T2VA" ? "System/guide + raw prompt. Connected references are ignored in T2VA."
        : described ? `System/guide + raw prompt + descriptions of ${enabled.length} reference(s). No images or audio are sent. Missing descriptions stop execution.`
        : `System/guide + raw prompt + ${enabled.length} reference(s). JPEG max side ${widgetNamed(node, "image_max_side")?.value || 1024}px. Video: sampled frames, max ${widgetNamed(node, "video_max_frames")?.value || 8} per clip with timestamps. Audio: mono WAV; clip sound only when its label is purple.`;
    const needed = new Set(enabled.map((entry) => entry.role === "Audio" ? "audio" : "image"));
    if (enabled.some((entry) => entry.sound)) needed.add("audio");
    const missing = [...needed].filter((kind) => profile && !(model?.modalities || (widgetNamed(node, "model")?.value ? ["text"] : profile.modalities)).includes(kind));
    const warning = !described && !wiredProfile && profile && task !== "T2VA" && missing.length
        ? `\nThis profile has no ${missing.join("/")} input. Select a suitable profile or explicitly use descriptions.` : "";
    state.recipient.textContent = bypassing ? "Bypass: pass the original prompt and enabled original references through. No API request or media preparation."
        : `${recipient}\n${repeating ? "Repeat: return a kept prompt; if none exists yet, make one API request." : contents}${warning}`;
    if (state.story) {
        state.story();
        const get = name => widgetNamed(node, name)?.value;
        const local = get("backend") === "Local GGUF";
        const cost = get("action") === "Use edited" ? "No model calls." :
            get("action") === "Regenerate clip" ? "One clip request." :
            "One outline + one request per " + (get("target") === "LightX2V Windows" ? "window." : "clip.");
        state.recipient.textContent = bypassing ? "Bypass returns raw text. No model calls." :
            (repeating ? "Repeat saved storyboard if available. Otherwise: " : "") + cost +
            (get("action") === "Use edited" ? "" : local ?
            "\nLocal GGUF. Use writer_model for text or descriptions, caption_model for native visuals. Describe audio via + instr." :
            " Optional API repairs cost extra.\n" + recipient + "\n" + contents + warning);
    }
    state.recipient.title = state.recipient.textContent;
    node.setDirtyCanvas?.(true, true);
}

async function pullProfiles() {
    try {
        const response = await api.fetchApi("/minimax_h3_rewriter/api/profiles");
        const listing = response.ok ? await response.json() : null;
        profiles.clear();
        for (const profile of listing?.profiles || []) profiles.set(profile.id, profile);
        profileProblem = "Connection details unavailable. Open API providers to configure this connection.";
    } catch {
        profileProblem = "Connection details unavailable. The node will check the profile before sending.";
    }
    for (const node of activeNodes) {
        updateProfileChoices(node);
        node[STATE]?.models.update(true);
        render(node);
    }
}

function updateProfileChoices(node) {
    const widget = widgetNamed(node, "profile_id");
    if (widget?.options) widget.options.values = [...new Set([...profiles.keys(), widget.value].filter(Boolean))];
}

function build(node, multi) {
    installBaseStyle();
    installStripStyle();
    installStyle("minimax-h3-api-writer-style", `
.mmx-api-refs { display: flex; flex-direction: column; gap: 3px; width: 100%; height: 100%;
    font: 11px system-ui, sans-serif; color: var(--input-text, #ddd); overflow: hidden; }
.mmx-api-refs .mmx-instr { padding: 0; border: 0; border-top: 1px solid rgba(0, 0, 0, 0.35);
    border-radius: 0; font-family: inherit; width: 100%; min-width: 0; white-space: nowrap; }
.mmx-api-hint { flex: 0 0 12px; font-size: 9px; line-height: 12px; white-space: nowrap;
    overflow: hidden; text-overflow: ellipsis; color: var(--descrip-text, #aaa); }
.mmx-api-recipient { white-space: pre-line; font: 11px system-ui, sans-serif; overflow: hidden; color: var(--input-text, #ddd); }
`);
    const holder = document.createElement("div");
    holder.className = "mmx-api-refs";
    const strip = document.createElement("div");
    strip.className = "mmx-strip";
    const hint = document.createElement("div");
    hint.className = "mmx-api-hint";
    hint.textContent = "Drag to reorder; image label: Picture/Subject/Video; video label: sound; below: on/off.";
    holder.append(strip, hint);
    const tasks = document.createElement("div");
    const ratios = document.createElement("div");
    ratios.className = "mmx-ratios";
    const recipient = document.createElement("div");
    recipient.className = "mmx-api-recipient";
    const models = modelControls(node);
    node[STATE] = { strip, recipient, tasks, ratios, models, count: 0, dragging: false, syncing: false };
    activeNodes.add(node);
    updateProfileChoices(node);
    for (const name of ["profile_id", "task", "image_max_side", "repeat_last", "bypass", "media_mode", "video_max_frames",
        ...(multi ? ["backend", "target", "action", "clips", "duration", "clip_index"] : [])]) {
        const widget = widgetNamed(node, name);
        if (!widget) continue;
        const previous = widget.callback;
        widget.callback = function () {
            const result = previous?.apply(this, arguments);
            refresh(node);
            return result;
        };
    }
    showWidget(node, INSTRUCTIONS, false);
    showWidget(node, DESCRIPTIONS, false);
    for (const name of OPTION_WIDGETS) showWidget(node, name, false);
    replaceWithDom(node, LAYOUT, "minimaxh3_api_references", holder,
        () => stripHeight(node, node[STATE].count, 12, 3, MARGIN));
    node[STATE].renderModes = installTaskRows(node, "minimaxh3_api_task", tasks);
    replaceWithDom(node, "resolution", "minimaxh3_api_ratio", ratios, () => ratiosHeight(node, "resolution"));
    replaceWithDom(node, "model", "minimaxh3_api_model", models.holder, () => 43);
    node.addDOMWidget("api_recipient", "minimaxh3_api_recipient", recipient, {
        serialize: false, hideOnZoom: false, getMinHeight: () => 100, getMaxHeight: () => 100,
    });
    if (multi) node[STATE].story = buildStory(node);
    else moveApiControls(node);
    onRefresh(node, () => {
        render(node);
        queueMicrotask(() => syncSlots(node));
    });
    render(node);
    queueMicrotask(() => syncSlots(node));
}

export { layoutOf, entriesOf, toggleReference, editInstruction, startGesture, syncSlots };

app.registerExtension({
    name: "minimax_h3_rewriter.api_writer_widgets",
    setup() {
        refreshInputSwitches = apiInputSwitches(activeNodes,
            (node, name) => !layoutOf(node).off.includes(name), toggleReference);
        pullProfiles();
        window.addEventListener("minimax-h3-api-profiles-changed", pullProfiles);
    },
    afterConfigureGraph() { pullProfiles(); },
    beforeRegisterNodeDef(nodeType, nodeData) {
        const multi = nodeData.name === MULTICLIP;
        if (!multi && nodeData.name !== NODE) return;
        if (!multi) addDurationLimit(nodeType, nodeData);
        repaintOn(nodeType, node => build(node, multi));
        addSlotSwitches(nodeType, {
            prefixes: ["ref_", STACK],
            enabled: (node, name) => !layoutOf(node).off.includes(name),
            toggle: toggleReference,
        });
        addApiWidgetMigration(nodeType);
        const previous = nodeType.prototype.onRemoved;
        nodeType.prototype.onRemoved = function () {
            this[STATE]?.dialog?.close();
            activeNodes.delete(this);
            return previous?.apply(this, arguments);
        };
    },
});
