import { app } from "../../scripts/app.js";
import { installBaseStyle, installStyle, onRefresh, repaintOn, replaceWithDom,
    setWidgetValue, showWidget, widgetNamed, widgetValues } from "./mmx_controls.js";
import { subjectControl } from "./ref_subjects.js";

const FIELD = "edit_mode";
const REPLACE = "Character Replacement";
const KEEP_CLOTHING = "Character Replacement (clothing from video)";
const HEIGHT = 26;
const HELP = {
    Standard: "Use the regular Ref2VA guide.",
    "Motion Transfer": "Keep the people and setting from the images. Follow the movement in Video 1.",
    [REPLACE]: "Replace selected performers and their clothing from the pictures. Keep Video 1's scene, camera and actions.",
    [KEEP_CLOTHING]: "Replace selected performers with the pictured characters. Keep each outfit from Video 1.",
    "Subject Replacement": "Replace only the selected objects, outfits, people or places. Preserve all other details of Video 1.",
    "Creative Remake": "Restage Video 1 with the new subjects and set. Follow its camera, pace and transitions.",
};

function visible(node) {
    const task = widgetNamed(node, "task")?.value;
    const tab = widgetNamed(node, "lora")?.value;
    return (task === "Ref2VA" || task === "REF2AV") && (!tab || tab === "Omni LoRA");
}

function renderModes(node, row, entries = [], strip) {
    installStyle("mmx-ref-edits", `
.mmx-ref-edits { container: mmx-edits / inline-size; display: flex; align-items: stretch; gap: 5px; width: 100%; }
.mmx-ref-edits select, .mmx-ref-edits button { box-sizing: border-box; height: 26px; padding: 2px 7px;
    background: var(--comfy-input-bg, #303030); color: var(--input-text, #ddd); font: 11px system-ui;
    border: 1px solid var(--border-color, #555); border-radius: 5px; cursor: pointer; }
.mmx-ref-edits select { flex: 1 1 0; min-width: 0; }
.mmx-ref-edits .mmx-clothing { display: flex; align-items: center; gap: 4px; font: 11px system-ui;
    color: var(--input-text, #ddd); flex: 0 0 auto; }
.mmx-ref-edits .mmx-clothing[hidden] { display: none; }
.mmx-ref-edits .mmx-clothing select { flex: none; }
@container mmx-edits (max-width: 398px) {
    .mmx-clothing span { display: none; }
    .mmx-ref-edits select, .mmx-ref-edits button { padding-inline: 3px; }
}
@container mmx-edits (max-width: 318px) {
    .mmx-ref-edits select, .mmx-ref-edits button { font-size: 10px; padding-inline: 1px; }
}
.mmx-ref-edits select.mmx-edit-active { border-color: #4285d4; }
.mmx-ref-edits button { flex: 0 0 auto; }
.mmx-ref-edits button:hover { border-color: #4285d4; }
.mmx-subject-mark { margin-left: 3px; padding: 0 2px; background: #d3ecff; color: #193753;
    font: bold 9px system-ui; border-radius: 3px; }
`);
    row.className = "mmx-ref-edits";
    if (!row.children.length) {
        const select = document.createElement("select");
        select.setAttribute("aria-label", "Ref2VA edit mode");
        const values = widgetValues(node, FIELD);
        for (const label of values) {
            if (label === KEEP_CLOTHING) continue;
            const option = new Option(label, label);
            option.title = HELP[label] || label;
            select.add(option);
        }
        const clothing = document.createElement("label");
        clothing.className = "mmx-clothing";
        const label = document.createElement("span");
        label.textContent = "Clothes";
        const source = document.createElement("select");
        source.setAttribute("aria-label", "Clothing source");
        source.add(new Option("From picture", REPLACE));
        source.add(new Option("From video", KEEP_CLOTHING));
        clothing.append(label, source);
        select.onchange = () => setWidgetValue(node, FIELD, select.value === REPLACE ? source.value : select.value);
        source.onchange = () => setWidgetValue(node, FIELD, source.value);
        const button = document.createElement("button");
        button.type = "button";
        row.append(select, clothing, button);
    }
    const [select, clothing, button] = row.children;
    const selected = widgetNamed(node, FIELD)?.value;
    select.value = selected === KEEP_CLOTHING ? REPLACE : selected;
    clothing.hidden = select.value !== REPLACE || !widgetValues(node, FIELD).includes(KEEP_CLOTHING);
    if (!clothing.hidden) {
        clothing.querySelector("select").value = selected;
        clothing.title = "Clothing source. " + HELP[selected];
    }
    select.title = HELP[selected] || selected;
    select.classList.toggle("mmx-edit-active", selected !== "Standard");
    subjectControl(node, button, entries, strip);
}

function editing(node) {
    const mode = widgetNamed(node, FIELD)?.value;
    return visible(node) && mode !== "Standard" && Object.hasOwn(HELP, mode);
}

export function installTaskRows(node, type, tasks) {
    const holder = document.createElement("div");
    holder.style.cssText = "display:flex;flex-direction:column;gap:4px;width:100%;height:100%";
    const modes = document.createElement("div");
    for (const row of [tasks, modes]) {
        row.style.cssText = `box-sizing:border-box;flex:0 0 ${HEIGHT}px`;
        holder.appendChild(row);
    }
    showWidget(node, FIELD, false);
    replaceWithDom(node, "task", type, holder, () => visible(node) ? 2 * HEIGHT + 4 : HEIGHT);
    return (entries, strip) => {
        const shown = visible(node);
        modes.style.display = shown ? "flex" : "none";
        if (shown) renderModes(node, modes, entries, strip);
    };
}

export function editHint(node, entry, chip) {
    if (!entry.on || !editing(node)) return;
    const mode = widgetNamed(node, FIELD).value;
    let hint;
    if (entry.role === "Video") {
        hint = entry.number === 1 ? HELP[mode] : "Video 1 drives the edit. Drag this clip first to use it instead.";
    } else if (entry.role === "Picture" || entry.role === "Subject") {
        hint = HELP[mode] + (entry.role === "Picture" ? " Use Subjects to group views of the same subject." : "");
    }
    if (hint) {
        chip.title = [hint, chip.title].filter(Boolean).join("\n");
        for (const part of chip.querySelectorAll(".mmx-chip-media[title], .mmx-chip-slot[title]")) {
            part.title = chip.title;
        }
    }
}

app.registerExtension({
    name: "minimax_h3_rewriter.ref_edit",
    beforeRegisterNodeDef(nodeType, nodeData) {
        if (nodeData.name !== "MiniMaxH3GuidedWriterRef") return;
        repaintOn(nodeType, (node) => {
            installBaseStyle();
            showWidget(node, "reference_layout", false);
            const modes = document.createElement("div");
            replaceWithDom(node, FIELD, "minimaxh3_ref_edit", modes, () => HEIGHT);
            onRefresh(node, () => renderModes(node, modes));
            renderModes(node, modes);
        });
    },
});
