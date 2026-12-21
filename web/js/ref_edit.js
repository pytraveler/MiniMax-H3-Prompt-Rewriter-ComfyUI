import { app } from "../../scripts/app.js";
import { installBaseStyle, onRefresh, renderSegments, repaintOn, replaceWithDom,
    setWidgetValue, showWidget, widgetNamed, widgetValues } from "./mmx_controls.js";

const FIELD = "edit_mode";
const HEIGHT = 26;
const HELP = {
    Standard: "Use the regular Ref2VA guide.",
    "Motion Transfer": "Keep the people and setting from the images. Follow the movement in Video 1.",
    "Character Replacement": "Replace selected performers with the pictured characters. Keep Video 1's scene, camera and actions.",
};

function visible(node) {
    const task = widgetNamed(node, "task")?.value;
    const tab = widgetNamed(node, "lora")?.value;
    return (task === "Ref2VA" || task === "REF2AV") && (!tab || tab === "Omni LoRA");
}

function renderModes(node, row) {
    const selected = widgetNamed(node, FIELD)?.value;
    renderSegments(row, widgetValues(node, FIELD).map((label) => ({
        label, on: selected === label, title: HELP[label],
        pick: () => setWidgetValue(node, FIELD, label),
    })), "mmx-ref-edits");
}

export function editing(node) {
    const mode = widgetNamed(node, FIELD)?.value;
    return visible(node) && (mode === "Motion Transfer" || mode === "Character Replacement");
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
    return () => {
        const shown = visible(node);
        modes.style.display = shown ? "flex" : "none";
        if (shown) renderModes(node, modes);
    };
}

export function editHint(node, entry, chip) {
    if (!entry.on || !editing(node)) return;
    const mode = widgetNamed(node, FIELD).value;
    let hint;
    if (entry.role === "Video") {
        hint = entry.number === 1 ? HELP[mode] : "Video 1 drives the edit. Drag this clip first to use it instead.";
    } else if (entry.role === "Picture" || entry.role === "Subject") {
        hint = mode === "Motion Transfer" ? "Target character or setting. Specify the role with + instr."
            : "Replacement character. Use + instr to identify the performer in Video 1.";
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
            const modes = document.createElement("div");
            replaceWithDom(node, FIELD, "minimaxh3_ref_edit", modes, () => HEIGHT);
            onRefresh(node, () => renderModes(node, modes));
            renderModes(node, modes);
        });
    },
});
