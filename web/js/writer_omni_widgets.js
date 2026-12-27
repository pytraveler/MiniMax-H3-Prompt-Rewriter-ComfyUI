import { app } from "../../scripts/app.js";
import { editHint, installTaskRows } from "./ref_edit.js";
import { STACK, stackAvailable, stackConnected, stackSlots } from "./refmod_stack.js";
import { previewFor, releasePreviews } from "./reference_previews.js";
import { addSlotSwitches } from "./slot_switches.js";
import {
    CHIP_H_PLAIN,
    chipElement,
    instructionBand,
    installStripStyle,
    numberEntries,
    placeDragged,
    readInstructions,
    slotNumber,
    slots,
    stripHeight as stripHeightFor,
    writeInstruction,
} from "./reference_strip.js";
import {
    MARGIN,
    installBaseStyle,
    installStyle,
    onRefresh,
    ratiosHeight,
    renderRatios,
    renderSegments,
    replaceWithDom,
    repaintOn,
    setWidgetValue,
    showWidget,
    widgetNamed,
    widgetValues,
} from "./mmx_controls.js";

const NODE = "MiniMaxH3PromptWriterOmni";

const LAYOUT = "reference_layout";
const INSTRUCTIONS = "reference_instructions";
const TASK = "task";
const RESOLUTION = "resolution";
const DURATION = "duration";

const PREFIX = "ref_";
const REF_TASK = "REF2AV";
const TEXT_TASK = "T2AV";

const PICTURES_FOR_TASK = { I2AV: 1, L2AV: 1, FL2AV: 2 };

const ROLE_FOR_KIND = { image: "Picture", video: "Video", audio: "Audio" };

const HINT_H = 12;
const HINT_GAP = 3;
const HINT =
    "drag to reorder - that order numbers the labels - click a square to switch it off - a clip's label: its sound";


const DRAG_SLOP = 6;

const STYLE_ID = "minimax-h3-omni-style";
const STATE = "__minimaxH3Omni";

const STYLE = `
.mmx-omni-refs { display: flex; flex-direction: column; gap: ${HINT_GAP}px;
    width: 100%; height: 100%; overflow: hidden;
    font-family: system-ui, sans-serif; }
.mmx-omni-hint { flex: 0 0 ${HINT_H}px; font-size: 9px; line-height: ${HINT_H}px;
    color: var(--descrip-text, #999); white-space: nowrap; overflow: hidden;
    text-overflow: ellipsis; }
`;


function readLayout(node) {
    let parsed = {};
    try {
        parsed = JSON.parse(widgetNamed(node, LAYOUT)?.value || "{}") || {};
    } catch (error) {
        parsed = {};
    }
    const names = (key) => {
        const found = parsed[key];
        return Array.isArray(found) ? found.filter((n) => typeof n === "string") : [];
    };
    return { subjects: parsed.subjects, order: names("order"), off: names("off"), sound: names("sound") };
}

function writeLayout(node, layout) {
    const kept = {};
    if (layout.subjects) kept.subjects = layout.subjects;
    if (layout.order.length) kept.order = layout.order;
    if (layout.off.length) kept.off = layout.off;
    const notClips = new Set(
        slots(node, PREFIX).filter((s) => s.connected && s.kind !== "video").map((s) => s.name)
    );
    const sound = (layout.sound || []).filter((name) => !notClips.has(name));
    if (sound.length) kept.sound = sound;

    const widget = widgetNamed(node, LAYOUT);
    if (widget) widget.value = JSON.stringify(kept);
    redraw(node);
}


function arranged(node) {
    const layout = readLayout(node);
    const connected = new Map();
    const composite = widgetNamed(node, TASK)?.value === REF_TASK ? stackSlots(node, layout.off) : [];
    for (const slot of [...slots(node, PREFIX), ...composite]) {
        if (slot.connected) connected.set(slot.name, slot);
    }

    const names = layout.order.filter((name) => connected.has(name));
    const known = new Set(names);
    names.push(
        ...[...connected.keys()]
            .filter((name) => !known.has(name))
            .sort((a, b) => slotNumber(a) - slotNumber(b))
    );

    const entries = names.map((name) => {
        const slot = connected.get(name);
        const role = ROLE_FOR_KIND[slot.kind] || ROLE_FOR_KIND.image;
        const on = !layout.off.includes(name) && slot.stackEnabled !== false;
        const sound = on && slot.kind === "video" && !slot.refmod && layout.sound.includes(name);
        return { ...slot, role, on, sound };
    });
    return numberEntries(entries, widgetNamed(node, TASK)?.value === REF_TASK);
}

function counted(node) {
    const on = arranged(node).filter((entry) => !entry.stack && entry.on);
    return {
        total: on.length,
        pictures: on.filter((entry) => entry.role === "Picture").length,
        heard: on.filter((entry) => entry.role !== "Picture").map((entry) => entry.role),
    };
}

function whyShut(node, task) {
    const { total, pictures, heard } = counted(node);

    if (task === TEXT_TASK) {
        return total
            ? "T2AV is written from text alone, and the strip is not empty. Switch every " +
              "square off, or pick a task that reads them."
            : "";
    }
    if (task === REF_TASK) {
        return total || stackAvailable(node, readLayout(node).off)
            ? ""
            : "Ref2AV describes how a target video reuses reference assets, so it needs at " +
              "least one. Connect a picture, a clip or a sound and switch its square on.";
    }
    if (heard.length) {
        const kinds = [...new Set(heard)].map((role) => role.toLowerCase()).join(" and ");
        return (
            `${task} is written from pictures alone, and ${kinds} is connected. Switch those ` +
            "squares off, or pick Ref2AV, which is the task that takes clips and sound."
        );
    }
    const wanted = PICTURES_FOR_TASK[task] ?? 0;
    if (pictures === wanted) return "";
    const short = `${task} is written from ${wanted} picture(s), and the strip has ${pictures}.`;
    return pictures > wanted
        ? `${short} Switch the extra squares off, or pick Ref2AV.`
        : `${short} Connect the missing picture, or switch its square back on.`;
}


function stripHeight(node) {
    const chipHeight = node[STATE]?.withInstructions ? undefined : CHIP_H_PLAIN;
    return stripHeightFor(
        node, node[STATE]?.chipCount ?? 0, HINT_H, HINT_GAP, MARGIN, chipHeight
    );
}

function commitOrder(node, strip) {
    const layout = readLayout(node);
    layout.order = [...strip.children]
        .filter((child) => child.dataset?.slot)
        .map((child) => child.dataset.slot);
    writeLayout(node, layout);
}

function toggleSlot(node, name) {
    const layout = readLayout(node);
    const at = layout.off.indexOf(name);
    if (at >= 0) layout.off.splice(at, 1);
    else layout.off.push(name);
    writeLayout(node, layout);
}

function toggleSound(node, name) {
    const layout = readLayout(node);
    const at = layout.sound.indexOf(name);
    if (at >= 0) layout.sound.splice(at, 1);
    else layout.sound.push(name);
    writeLayout(node, layout);
}

function isSlotEnabled(node, name) {
    return !readLayout(node).off.includes(name);
}

function beginGesture(node, chip, role, entry, event) {
    if (event.button !== 0) return;
    event.preventDefault();
    event.stopPropagation();

    const strip = chip.parentElement;
    const startX = event.clientX;
    const startY = event.clientY;
    const onLabel = event.clientY <= role.getBoundingClientRect().bottom;
    let dragging = false;

    const move = (moved) => {
        if (!dragging) {
            if (Math.hypot(moved.clientX - startX, moved.clientY - startY) < DRAG_SLOP) return;
            dragging = true;
            if (node[STATE]) node[STATE].dragging = true;
            chip.classList.add("mmx-dragging");
        }
        placeDragged(strip, chip, moved.clientX, moved.clientY);
    };

    const release = () => {
        window.removeEventListener("pointermove", move, true);
        window.removeEventListener("pointerup", finish, true);
        window.removeEventListener("pointercancel", finish, true);
        chip.classList.remove("mmx-dragging");
        if (node[STATE]) {
            node[STATE].dragging = false;
            delete node[STATE].releaseGesture;
        }
    };

    const finish = (finished) => {
        release();
        if (!node.graph || finished.type === "pointercancel") return;
        if (dragging) commitOrder(node, strip);
        else if (onLabel && entry.kind === "video" && entry.on && !entry.refmod) {
            toggleSound(node, entry.name);
        } else toggleSlot(node, entry.name);
    };

    node[STATE].releaseGesture = release;
    window.addEventListener("pointermove", move, true);
    window.addEventListener("pointerup", finish, true);
    window.addEventListener("pointercancel", finish, true);
}

function buildChip(node, entry) {
    const { chip, role, about } = chipElement(
        entry, !node[STATE].withInstructions, previewFor(node, entry.name, entry.kind)
    );
    let heard = "";
    if (entry.sound) {
        heard = entry.soundNumber
            ? `, its sound <Audio ${entry.soundNumber}>`
            : ", its sound switched on (counted on Ref2AV only)";
    }
    const clip =
        entry.kind === "video" && !entry.refmod
            ? entry.sound
                ? " Click the label band to stop counting its own sound."
                : " Click the label band to count its own sound as a reference too."
            : "";
    chip.title =
        `${entry.name}: <${entry.role} ${entry.on ? entry.number : "-"}>` +
        (entry.on ? heard : ", switched off") +
        (entry.refmod ? `\nRefMod '${entry.refmod.name}', its ${entry.refmod.channel} output` : "") +
        (about ? `\n${about}` : "") +
        "\nDrag to reorder -- the order is what numbers the labels. Click to switch off." +
        clip;

    if (node[STATE].withInstructions) {
        chip.appendChild(instructionBand(entry.name, entry.role, {
            read: (slot) => readInstructions(node, INSTRUCTIONS)[slot],
            write: (slot, text, add) => writeInstruction(node, INSTRUCTIONS, slot, text, add),
        }));
    }
    chip.addEventListener("pointerdown", (event) => beginGesture(node, chip, role, entry, event));
    editHint(node, entry, chip);
    return chip;
}

function renderStrip(node) {
    const strip = node[STATE]?.strip;
    if (!strip || node[STATE].dragging) return;

    const entries = arranged(node);
    node[STATE].entries = entries;
    node[STATE].chipCount = entries.length;
    node[STATE].withInstructions = entries.some((entry) => entry.stack);
    const hint = node[STATE].hint;

    releasePreviews(strip);
    strip.replaceChildren();
    if (!entries.length) {
        const note = document.createElement("span");
        note.className = "mmx-note";
        note.textContent = stackConnected(node) ? "Run Ref2AV to load the RefMod Stack chips." : "no references connected";
        strip.appendChild(note);
        if (hint) hint.textContent = "";
        return;
    }
    for (const entry of entries) strip.appendChild(buildChip(node, entry));
    if (hint) hint.textContent = HINT;
}

function renderTasks(node) {
    const holder = node[STATE]?.tasks;
    if (!holder) return;
    const chosen = widgetNamed(node, TASK)?.value;

    renderSegments(
        holder,
        widgetValues(node, TASK).map((name) => {
            const why = whyShut(node, name);
            return {
                label: name,
                on: name === chosen,
                shut: !!why,
                title: why || name,
                pick: () => setWidgetValue(node, TASK, name),
            };
        })
    );
}

const FRAME_RATE = 24;
const FRAME_STEP = 17;
const FRAME_BASE = 5;

function snapped(seconds) {
    let frames = Math.max(1, Math.round(FRAME_RATE * Number(seconds)));
    frames += (((FRAME_BASE - frames) % FRAME_STEP) + FRAME_STEP) % FRAME_STEP;
    return { frames, seconds: frames / FRAME_RATE };
}

function renderDuration(node) {
    const widget = widgetNamed(node, DURATION);
    if (!widget) return;
    const value = Number(widget.value);
    if (!isFinite(value) || value <= 0) return;
    const fit = snapped(value);
    widget.tooltip =
        `${fit.frames} frames at ${FRAME_RATE} fps, ${fit.seconds.toFixed(2)} s -- the ` +
        "nearest length MiniMax-H3 can actually produce, and the one the rewrite quotes." +
        "\n\nRight-click the node for 'duration' to move how far this reaches.";
}


function redraw(node) {
    if (!node[STATE]) return;
    renderStrip(node);
    renderTasks(node);
    node[STATE].renderModes?.(node[STATE].entries, node[STATE].strip);
    renderRatios(node, node[STATE].ratios, RESOLUTION);
    renderDuration(node);
    node.setDirtyCanvas?.(true, true);
}

function build(node) {
    installBaseStyle();
    installStripStyle();
    installStyle(STYLE_ID, STYLE);

    const references = document.createElement("div");
    references.className = "mmx-omni-refs";
    const strip = document.createElement("div");
    strip.className = "mmx-strip";
    const hint = document.createElement("div");
    hint.className = "mmx-omni-hint";
    references.appendChild(strip);
    references.appendChild(hint);

    const tasks = document.createElement("div");
    tasks.className = "mmx-seg-row";
    const ratios = document.createElement("div");
    ratios.className = "mmx-ratios";

    node[STATE] = { strip, hint, tasks, ratios, chipCount: 0, dragging: false };
    onRefresh(node, () => redraw(node));
    showWidget(node, INSTRUCTIONS, false);

    replaceWithDom(node, LAYOUT, "minimaxh3_omni_references", references, () => stripHeight(node));
    node[STATE].renderModes = installTaskRows(node, "minimaxh3_omni_task", tasks);
    replaceWithDom(node, RESOLUTION, "minimaxh3_omni_ratio", ratios, () => ratiosHeight(node, RESOLUTION));

    redraw(node);
}

function addControls(nodeType) {
    repaintOn(nodeType, build);
    const removed = nodeType.prototype.onRemoved;
    nodeType.prototype.onRemoved = function () {
        const state = this[STATE];
        state?.releaseGesture?.();
        releasePreviews(state?.strip);
        return removed?.apply(this, arguments);
    };

    addSlotSwitches(nodeType, {
        prefixes: [PREFIX, STACK],
        enabled: isSlotEnabled,
        toggle: (node, name) => toggleSlot(node, name),
    });
}

app.registerExtension({
    name: "minimax_h3_rewriter.writer_omni_widgets",
    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name === NODE) addControls(nodeType);
    },
});
