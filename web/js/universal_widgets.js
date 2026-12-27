import { app } from "../../scripts/app.js";
import { editHint, installTaskRows } from "./ref_edit.js";
import { STACK, stackAvailable, stackConnected, stackSlots } from "./refmod_stack.js";
import { applyDurationCeiling } from "./duration_limit.js";
import { previewFor, releasePreviews } from "./reference_previews.js";
import { addSlotSwitches } from "./slot_switches.js";
import {
    chipElement,
    installStripStyle,
    instructionBand,
    numberEntries,
    placeDragged,
    readInstructions,
    slotNumber,
    slots as slotsWithPrefix,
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


const NODE = "MiniMaxH3UniversalWriter";

const LAYOUT = "reference_layout";
const INSTRUCTIONS = "reference_instructions";
const TASK = "task";
const RESOLUTION = "resolution";

const PREFIX = "ref_";
const REF_TASK = "Ref2VA";
const TEXT_TASK = "T2VA";

const PICTURES_FOR_TASK = { I2VA: 1, FL2VA: 2, L2VA: 1 };

const IMAGE_ROLES = ["Picture", "Subject", "Video"];
const REFMOD_ROLES = ["Picture", "Subject"];

const HINT_H = 12;
const HINT_GAP = 3;
const HINT_IMAGES =
    "drag to reorder - click the label to change it (a clip's: its sound) - click below to switch off - 'instr' asks, right-click clears";
const HINT_PLAIN =
    "drag to reorder - click a square below its label to switch it off - 'instr' asks, right-click clears";


const DRAG_SLOP = 6;

const STYLE_ID = "minimax-h3-universal-style";
const STATE = "__minimaxH3Universal";

const STYLE = `
.mmx-refs { display: flex; flex-direction: column; gap: ${HINT_GAP}px;
    width: 100%; height: 100%; overflow: hidden;
    font-family: system-ui, sans-serif; }
.mmx-hint { flex: 0 0 ${HINT_H}px; font-size: 9px; line-height: ${HINT_H}px;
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
    return {
        subjects: parsed.subjects, order: names("order"),
        off: names("off"),
        roles: parsed.roles && typeof parsed.roles === "object" ? { ...parsed.roles } : {},
        sound: names("sound"),
    };
}

function writeLayout(node, layout) {
    const kept = {};
    if (layout.subjects) kept.subjects = layout.subjects;
    if (layout.order.length) kept.order = layout.order;
    if (layout.off.length) kept.off = layout.off;
    const settled = new Set(
        slots(node).filter((s) => s.connected && s.kind !== "image").map((s) => s.name)
    );
    const roles = {};
    for (const [name, role] of Object.entries(layout.roles || {})) {
        if (settled.has(name)) continue;
        if (IMAGE_ROLES.includes(role) && role !== IMAGE_ROLES[0]) roles[name] = role;
    }
    if (Object.keys(roles).length) kept.roles = roles;
    const notClips = new Set(
        slots(node).filter((s) => s.connected && s.kind !== "video").map((s) => s.name)
    );
    const sound = (layout.sound || []).filter((name) => !notClips.has(name));
    if (sound.length) kept.sound = sound;

    const widget = widgetNamed(node, LAYOUT);
    if (widget) widget.value = JSON.stringify(kept);
    redraw(node);
}


const slots = (node) => slotsWithPrefix(node, PREFIX);

function arranged(node) {
    const layout = readLayout(node);
    const connected = new Map();
    const composite = widgetNamed(node, TASK)?.value === REF_TASK ? stackSlots(node, layout.off) : [];
    for (const slot of [...slots(node), ...composite]) {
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
        const roles = slot.refmod ? REFMOD_ROLES : IMAGE_ROLES;
        let role = "Audio";
        if (slot.kind === "video") role = "Video";
        else if (slot.kind === "image") {
            role = roles.includes(layout.roles[name]) ? layout.roles[name] : roles[0];
        }
        const on = !layout.off.includes(name) && slot.stackEnabled !== false;
        const sound = on && slot.kind === "video" && !slot.refmod && layout.sound.includes(name);
        return { ...slot, role, on, sound };
    });
    return numberEntries(entries, widgetNamed(node, TASK)?.value === REF_TASK);
}

function anyEnabled(node) {
    return arranged(node).some((entry) => entry.on);
}

function pictureCount(node) {
    return arranged(node).filter((entry) => !entry.stack && entry.on && entry.role === IMAGE_ROLES[0]).length;
}

function whyShut(node, task) {
    if (task === TEXT_TASK) return "";
    if (task === REF_TASK) {
        return anyEnabled(node) || stackAvailable(node, readLayout(node).off)
            ? ""
            : "Ref2VA is written from at least one reference, and the strip is empty. " +
              "Connect an image, a clip or a sound and switch its square on.";
    }
    const wanted = PICTURES_FOR_TASK[task] ?? 0;
    const have = pictureCount(node);
    if (have === wanted) return "";
    const short = `${task} is written from ${wanted} picture(s), and the strip has ${have}.`;
    return have > wanted
        ? `${short} Switch the extra squares off, or click a badge to call one a subject ` +
          `or a clip -- those are not counted here.`
        : `${short} Connect the missing image, switch its square back on, or click a badge ` +
          `to turn a subject back into a picture.`;
}


function stripHeight(node) {
    return stripHeightFor(node, node[STATE]?.chipCount ?? 0, HINT_H, HINT_GAP, MARGIN);
}

const instructions = (node) => ({
    read: (slot) => readInstructions(node, INSTRUCTIONS)[slot] || null,
    write: (slot, text, add) => writeInstruction(node, INSTRUCTIONS, slot, text, add),
});

function commitOrder(node, strip) {
    const layout = readLayout(node);
    layout.order = [...strip.children]
        .filter((child) => child.dataset?.slot)
        .map((child) => child.dataset.slot);
    writeLayout(node, layout);
}

function cycleRole(node, name, roles = IMAGE_ROLES) {
    const layout = readLayout(node);
    const current = Math.max(0, roles.indexOf(layout.roles[name]));
    layout.roles[name] = roles[(current + 1) % roles.length];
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
        else if (onLabel && entry.kind === "image") {
            cycleRole(node, entry.name, entry.refmod ? REFMOD_ROLES : IMAGE_ROLES);
        } else if (onLabel && entry.kind === "video" && entry.on && !entry.refmod) {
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
        entry, false, previewFor(node, entry.name, entry.kind)
    );
    chip.appendChild(instructionBand(entry.name, entry.role, instructions(node)));

    let relabel = "";
    if (entry.kind === "image" && entry.refmod) {
        relabel = "click the dark label band to call it a subject instead, ";
    } else if (entry.kind === "image") {
        relabel = "click the dark label band to call it a subject or a clip instead, ";
    } else if (entry.kind === "video" && !entry.refmod) {
        relabel = entry.sound
            ? "click the label band to stop counting its own sound, "
            : "click the label band to count its own sound as a reference too, ";
    }
    let heard = "";
    if (entry.sound) {
        heard = entry.soundNumber
            ? `, its sound audio ${entry.soundNumber}`
            : ", its sound switched on (counted on Ref2VA only)";
    }
    chip.title =
        `${entry.name}: ${entry.role.toLowerCase()}` +
        (entry.on ? ` ${entry.number}${heard}` : ", switched off") +
        (entry.refmod ? `\nRefMod '${entry.refmod.name}', its ${entry.refmod.channel} output` : "") +
        (about ? `\n${about}` : "") +
        `\nDrag to reorder, ${relabel}click below the label to switch it off.`;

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
    const hint = node[STATE].hint;

    releasePreviews(strip);
    strip.replaceChildren();
    if (!entries.length) {
        const note = document.createElement("span");
        note.className = "mmx-note";
        note.textContent = stackConnected(node) ? "Run Ref2VA to load the RefMod Stack chips." : "no references connected";
        strip.appendChild(note);
        if (hint) hint.textContent = "";
        return;
    }
    for (const entry of entries) strip.appendChild(buildChip(node, entry));

    if (hint) {
        hint.textContent = entries.some((entry) => entry.kind === "image" || entry.kind === "video")
            ? HINT_IMAGES
            : HINT_PLAIN;
    }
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


function redraw(node) {
    if (!node[STATE]) return;
    renderStrip(node);
    renderTasks(node);
    node[STATE].renderModes?.(node[STATE].entries, node[STATE].strip);
    renderRatios(node, node[STATE].ratios, RESOLUTION);
    applyDurationCeiling(node);
    node.setDirtyCanvas?.(true, true);
}

function build(node) {
    installBaseStyle();
    installStripStyle();
    installStyle(STYLE_ID, STYLE);
    showWidget(node, INSTRUCTIONS, false);

    const references = document.createElement("div");
    references.className = "mmx-refs";
    const strip = document.createElement("div");
    strip.className = "mmx-strip";
    const hint = document.createElement("div");
    hint.className = "mmx-hint";
    references.appendChild(strip);
    references.appendChild(hint);

    const tasks = document.createElement("div");
    tasks.className = "mmx-seg-row";
    const ratios = document.createElement("div");
    ratios.className = "mmx-ratios";

    node[STATE] = { strip, hint, tasks, ratios, chipCount: 0, dragging: false };
    onRefresh(node, () => redraw(node));

    replaceWithDom(node, LAYOUT, "minimaxh3_references", references, () => stripHeight(node));
    node[STATE].renderModes = installTaskRows(node, "minimaxh3_task", tasks);
    replaceWithDom(node, RESOLUTION, "minimaxh3_ratio", ratios, () => ratiosHeight(node, RESOLUTION));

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
    name: "minimax_h3_rewriter.universal_widgets",
    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name === NODE) addControls(nodeType);
    },
});
