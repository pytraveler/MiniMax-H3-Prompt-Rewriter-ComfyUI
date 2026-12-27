import { app } from "../../scripts/app.js";
import { editHint, installTaskRows } from "./ref_edit.js";
import { STACK, stackAvailable, stackConnected, stackSlots, toggleStack } from "./refmod_stack.js";
import { previewFor, releasePreviews } from "./reference_previews.js";
import { chipElement, installStripStyle, instructionBand, numberEntries, readInstructions,
    stripHeight, writeInstruction } from "./reference_strip.js";
import { addSlotSwitches, hideWidget } from "./slot_switches.js";
import {
    installBaseStyle,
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


const NODE = "MiniMaxH3UniversalRewriter";

const LORA = "lora";
const TASK = "task";
const RESOLUTION = "resolution";
const SWITCHES = "frame_switches";
const LAYOUT = "reference_layout";
const INSTRUCTIONS = "reference_instructions";
const STRIP_FIRST = "minimax_h3_refmod_strip_first";
const SOUND = "sound";
const SOUND_ROWS = ["reference_video"];

const LORA_27B = "27B LoRA";
const LORA_8B = "8B LoRA";
const LORA_OMNI = "Omni LoRA";
const LORAS = [LORA_27B, LORA_8B, LORA_OMNI];

const TEXT_TASK = "T2VA";

const PER_TAB = {
    [LORA_27B]: ["model_27b", "quantization_27b"],
    [LORA_8B]: ["model_8b", "quantization_8b"],
    [LORA_OMNI]: ["model_omni", "quantization_omni"],
};

const TAB_SUB = {
    [LORA_27B]: "text only",
    [LORA_8B]: "sees frames",
    [LORA_OMNI]: "sees, hears",
};

const TAB_TITLE = {
    [LORA_27B]:
        "Qwen3.6-27B, one task. Reference frames reach it only as words, so the two IMAGE " +
        "inputs are not read on this tab.",
    [LORA_8B]:
        "Qwen3-VL-8B, four tasks. It looks at the frames you connect and writes the alignment " +
        "line from what it sees.",
    [LORA_OMNI]:
        "Qwen2.5-Omni-7B, all five tasks. It looks at the frames too, and it is the one that " +
        "hears: Ref2VA reads the clip and sound rows as well, and the speaker box on " +
        "reference_video counts the clip's own sound. More than four references, and a strip " +
        "to order them, are on the Prompt Rewriter Omni node.",
};

const REF_TASK = "Ref2VA";

const FRAME_FOR_TASK = {
    T2VA: [],
    I2VA: ["first_frame"],
    FL2VA: ["first_frame", "last_frame"],
    L2VA: ["last_frame"],
};

const LEGACY_WIDGET_ORDER = [
    LORA, TASK, RESOLUTION, "duration", "prompt", "model_27b", "model_8b",
    "quantization_27b", "quantization_8b", "greedy", "seed", "control_after_generate",
    "keep_model_loaded", SWITCHES, "bypass", "model_omni", "quantization_omni",
    "aspect_ratio", "repeat_last", "library_pick",
];

const REFERENCE_SLOTS = ["first_frame", "last_frame", "reference_video", "reference_audio"];

const HEARD_SLOTS = ["reference_video", "reference_audio"];

const PREFIXES = ["first_", "last_", "reference_"];

const TABS_H = 34;

const STATE = "__minimaxH3UniversalRewriter";


function readSwitches(node) {
    try {
        const parsed = JSON.parse(widgetNamed(node, SWITCHES)?.value ?? "{}");
        return parsed && typeof parsed === "object" ? parsed : {};
    } catch (error) {
        return {};
    }
}

function isSlotEnabled(node, name) {
    const map = readSwitches(node);
    return map[name] === undefined ? true : !!map[name];
}

function soundRows(map) {
    return Array.isArray(map[SOUND]) ? map[SOUND].filter((n) => typeof n === "string") : [];
}

function writeSwitches(node, map, heard) {
    for (const key of Object.keys(map)) {
        if (map[key] !== false) delete map[key];
    }
    if (heard.length) map[SOUND] = heard;
    const widget = widgetNamed(node, SWITCHES);
    if (widget) widget.value = JSON.stringify(map);
    redraw(node);
}

function toggleSlot(node, name) {
    const map = readSwitches(node);
    const heard = soundRows(map);
    map[name] = !isSlotEnabled(node, name);
    writeSwitches(node, map, heard);
}

function isSoundOn(node, name) {
    return soundRows(readSwitches(node)).includes(name);
}

function toggleSound(node, name) {
    const map = readSwitches(node);
    const heard = soundRows(map).filter((row) => row !== name);
    if (!isSoundOn(node, name)) heard.push(name);
    writeSwitches(node, map, heard);
}

function frameReady(node, name) {
    if (!isSlotEnabled(node, name)) return false;
    const input = (node.inputs || []).find((slot) => {
        const label = String(slot.name || "");
        return label.slice(label.lastIndexOf(".") + 1) === name;
    });
    return input?.link !== null && input?.link !== undefined;
}

function currentTab(node) {
    const chosen = widgetNamed(node, LORA)?.value;
    return chosen === LORA_8B || chosen === LORA_OMNI ? chosen : LORA_27B;
}


function renderTabs(node) {
    const holder = node[STATE]?.tabs;
    if (!holder) return;
    const chosen = currentTab(node);

    renderSegments(
        holder,
        widgetValues(node, LORA).map((name) => ({
            label: name,
            sub: TAB_SUB[name],
            on: name === chosen,
            title: TAB_TITLE[name] || name,
            pick: () => setWidgetValue(node, LORA, name),
        })),
        "mmx-tabs"
    );
}

function whyShut(node, name, tab) {
    if (tab === LORA_27B) {
        return name === TEXT_TASK
            ? ""
            : `${name} needs the frames, which only the 8B and Omni LoRAs read. Switch tabs.`;
    }
    if (name === REF_TASK) {
        if (tab !== LORA_OMNI) {
            return (
                "Ref2VA is the full-reference task, and only the Omni LoRA was trained on it. " +
                "Switch to the Omni tab."
            );
        }
        return REFERENCE_SLOTS.some((slot) => frameReady(node, slot)) || stackAvailable(node, stackLayout(node).off)
            ? ""
            : "Ref2VA is written from at least one reference, and nothing is connected. Plug " +
              "in a frame, a clip or a sound and switch its row on.";
    }
    const missing = (FRAME_FOR_TASK[name] || []).filter((slot) => !frameReady(node, slot));
    if (missing.length) {
        return (
            `${name} is written from ${missing.join(" and ")}, which is not connected or is ` +
            "switched off on its row."
        );
    }
    const heard = HEARD_SLOTS.filter((slot) => frameReady(node, slot));
    if (heard.length && tab === LORA_OMNI) {
        return (
            `${name} is written from pictures alone, and ${heard.join(" and ")} ` +
            `${heard.length > 1 ? "are" : "is"} connected. Switch those rows off, or pick ` +
            "Ref2VA."
        );
    }
    return "";
}

function renderTasks(node) {
    const holder = node[STATE]?.tasks;
    if (!holder) return;

    const tab = currentTab(node);
    const text = tab === LORA_27B;
    const chosen = text ? TEXT_TASK : widgetNamed(node, TASK)?.value;

    renderSegments(
        holder,
        widgetValues(node, TASK).map((name) => {
            const why = whyShut(node, name, tab);
            let title = why || name;
            if (text && name === TEXT_TASK) {
                title =
                    "The 27B LoRA writes T2VA and nothing else. Switch to the 8B or Omni tab " +
                    "to choose a task -- the one you had there is still set.";
            }
            return {
                label: name,
                on: name === chosen,
                shut: !!why,
                title,
                pick: text ? null : () => setWidgetValue(node, TASK, name),
            };
        })
    );
}

function applyTab(node) {
    const chosen = currentTab(node);
    for (const [tab, names] of Object.entries(PER_TAB)) {
        for (const name of names) showWidget(node, name, tab === chosen);
    }
}


function stackLayout(node) {
    try {
        const state = JSON.parse(widgetNamed(node, LAYOUT)?.value || "{}");
        return {
            subjects: state?.subjects,
            order: Array.isArray(state?.order) ? state.order : [],
            off: Array.isArray(state?.off) ? state.off : [],
        };
    } catch { return { order: [], off: [] }; }
}

function renderStackStrip(node) {
    const state = node[STATE];
    const strip = state.strip;
    const visible = currentTab(node) === LORA_OMNI && widgetNamed(node, TASK)?.value === REF_TASK;
    strip.hidden = !visible;
    state.stripVisible = visible;
    releasePreviews(strip);
    strip.replaceChildren();
    state.count = 0;
    state.entries = [];
    if (!visible) return;

    const layout = stackLayout(node);
    const modSlots = stackSlots(node, layout.off);
    const regular = REFERENCE_SLOTS.filter((name) => node.inputs?.some((slot) => slot.name === name && slot.link != null))
        .map((name) => ({ name, displayName: name.replace("reference_", "").replace("_frame", ""),
            kind: name === "reference_video" ? "video" : name === "reference_audio" ? "audio" : "image",
            sound: isSoundOn(node, name), stackEnabled: isSlotEnabled(node, name) }));
    const byName = new Map([...regular, ...modSlots].map((one) => [one.name, one]));
    const order = [...new Set([...layout.order.filter((name) => byName.has(name)), ...byName.keys()])];
    const roles = { image: "Picture", video: "Video", audio: "Audio" };
    const entries = numberEntries(order.map((name) => {
        const entry = byName.get(name);
        return { ...entry, role: roles[entry.kind], on: entry.stackEnabled && !layout.off.includes(name) };
    }), true);
    state.entries = entries;
    state.count = entries.length;
    if (!entries.length) strip.textContent = stackConnected(node)
        ? "Run Ref2VA to load the RefMod Stack chips." : "Connect a frame and a reference video.";
    for (const entry of entries) {
        const { chip } = chipElement(entry, false, previewFor(node, entry.name, entry.kind));
        const band = instructionBand(entry.name, entry.role, {
            read: (slot) => readInstructions(node, INSTRUCTIONS)[slot],
            write: (slot, text, add) => writeInstruction(node, INSTRUCTIONS, slot, text, add),
        });
        chip.append(band);
        chip.title = entry.detail || entry.name;
        editHint(node, entry, chip);
        chip.draggable = true;
        chip.ondragstart = (event) => {
            state.dragged = entry.name;
            event.dataTransfer.setData("text/plain", entry.name);
            event.stopPropagation();
        };
        chip.ondragend = () => { state.dragged = null; };
        chip.ondragover = (event) => { if (state.dragged) event.preventDefault(); };
        chip.ondrop = (event) => {
            if (!state.dragged || !order.includes(state.dragged)) return;
            event.preventDefault();
            event.stopPropagation();
            order.splice(order.indexOf(state.dragged), 1);
            order.splice(entries.indexOf(entry), 0, state.dragged);
            state.dragged = null;
            setWidgetValue(node, LAYOUT, JSON.stringify({ ...layout, order }));
        };
        chip.onclick = (event) => {
            if (band.contains(event.target)) return;
            event.stopPropagation();
            if (!entry.stack) return toggleSlot(node, entry.name);
            const off = layout.off.includes(entry.name) ? layout.off.filter((slot) => slot !== entry.name)
                : [...layout.off, entry.name];
            setWidgetValue(node, LAYOUT, JSON.stringify({ ...layout, off }));
        };
        strip.appendChild(chip);
    }
}

function redraw(node) {
    if (!node[STATE]) return;
    hideWidget(widgetNamed(node, SWITCHES));
    applyTab(node);
    renderStackStrip(node);
    renderTabs(node);
    renderTasks(node);
    node[STATE].renderModes?.(node[STATE].entries, node[STATE].strip);
    renderRatios(node, node[STATE].ratios, RESOLUTION);
    node.setDirtyCanvas?.(true, true);
}

function build(node) {
    installBaseStyle();
    installStripStyle();

    const tabs = document.createElement("div");
    const tasks = document.createElement("div");
    const ratios = document.createElement("div");
    ratios.className = "mmx-ratios";
    const strip = document.createElement("div");
    strip.className = "mmx-strip";

    node[STATE] = { tabs, tasks, ratios, strip, count: 0, stripVisible: false };
    onRefresh(node, () => redraw(node));

    const references = replaceWithDom(node, LAYOUT, "minimaxh3_rewriter_references", strip,
        () => node[STATE].stripVisible ? stripHeight(node, node[STATE].count, 0, 0, 10) : 0);
    if (references) {
        node.widgets.splice(node.widgets.indexOf(references), 1);
        node.widgets.unshift(references);
    }
    showWidget(node, INSTRUCTIONS, false);
    replaceWithDom(node, LORA, "minimaxh3_lora", tabs, () => TABS_H);
    node[STATE].renderModes = installTaskRows(node, "minimaxh3_task", tasks);
    replaceWithDom(node, RESOLUTION, "minimaxh3_ratio", ratios, () => ratiosHeight(node, RESOLUTION));

    redraw(node);
}

function restoreWidgetValues(node, info) {
    if (!Array.isArray(info?.widgets_values)) return info;
    const values = info.widgets_values;
    const legacy = LORAS.includes(values[0]) && typeof values[1] === "string"
        && (values[1] === REF_TASK || Object.hasOwn(FRAME_FOR_TASK, values[1]));
    const order = !legacy && (info.properties?.[STRIP_FIRST] || LORAS.includes(values[1]))
        ? [LAYOUT, ...LEGACY_WIDGET_ORDER, INSTRUCTIONS, "edit_mode"]
        : [...LEGACY_WIDGET_ORDER, LAYOUT, INSTRUCTIONS, "edit_mode"];
    const saved = new Map(values.slice(0, order.length).map((value, index) => [order[index], value]));
    const named = info.widgets_values_named;
    if (named && typeof named === "object" && !LORAS.includes(named[LAYOUT])) {
        for (const [name, value] of Object.entries(named)) saved.set(name, value);
    }
    const widgets = (node.widgets ?? []).filter((widget) => widget.serialize !== false);
    const restored = widgets.map((widget) => saved.has(widget.name) ? saved.get(widget.name) : widget.value);
    return {
        ...info,
        widgets_values: restored,
        widgets_values_named: Object.fromEntries(widgets.map((widget, index) => [widget.name, restored[index]])),
    };
}

function addControls(nodeType) {
    repaintOn(nodeType, build);
    const configure = nodeType.prototype.configure;
    nodeType.prototype.configure = function (info, ...rest) {
        return configure.call(this, restoreWidgetValues(this, info), ...rest);
    };
    const serialize = nodeType.prototype.onSerialize;
    nodeType.prototype.onSerialize = function (info) {
        const result = serialize?.apply(this, arguments);
        info.properties = { ...info.properties, [STRIP_FIRST]: true };
        return result;
    };
    const removed = nodeType.prototype.onRemoved;
    nodeType.prototype.onRemoved = function () {
        if (this[STATE]?.strip) releasePreviews(this[STATE].strip);
        return removed?.apply(this, arguments);
    };

    addSlotSwitches(nodeType, {
        prefixes: [...PREFIXES, STACK],
        enabled: (node, name) => name === STACK ? !stackLayout(node).off.includes(STACK) : isSlotEnabled(node, name),
        toggle: (node, name) => name === STACK ? toggleStack(node) : toggleSlot(node, name),
        sound: { names: SOUND_ROWS, enabled: isSoundOn, toggle: toggleSound },
    });
}

app.registerExtension({
    name: "minimax_h3_rewriter.universal_rewriter_widgets",
    async beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name === NODE) addControls(nodeType);
    },
});
