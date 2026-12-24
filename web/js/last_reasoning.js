import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";
import { installStyle } from "./mmx_controls.js";
import { copy, element, frame } from "./mmx_window.js";

const TYPES = new Set(["MiniMaxH3QwenRewriter", "MiniMaxH3ApiUniversalWriter"]);
const STATUS = {
    completed: "Completed",
    limit: "Token limit reached",
    interrupted: "Interrupted",
    repetition: "Repetition detected",
    failed: "Failed",
};

// Only this tab receives the event. Keep text out of widgets and graph data,
// and bound retention when users switch workflows without reloading the tab.
const records = new Map();
const key = (workflow, type, id) => JSON.stringify([workflow || "", type, String(id)]);
const MAX_RECORDS = 16;
let viewer;

api.addEventListener("minimax_h3_rewriter.reasoning", ({ detail }) => {
    if (!TYPES.has(detail?.type) || typeof detail.text !== "string") return;
    const id = key(detail.workflow || app.graph?.id, detail.type, detail.node);
    records.delete(id);
    records.set(id, { ...detail, time: new Date().toLocaleTimeString() });
    if (records.size > MAX_RECORDS) records.delete(records.keys().next().value);
    if (viewer?.id === id) viewer.paint();
});

// A node inside a subgraph runs as e.g. "12:7", never as root node "7".
function executionId(node, graph = app.graph, seen = new Set()) {
    if (!graph || seen.has(graph)) return null;
    if (node.graph === graph) return String(node.id);
    seen.add(graph);
    for (const host of graph.nodes || []) {
        if (!host.isSubgraphNode?.()) continue;
        const path = executionId(node, host.subgraph, seen);
        if (path !== null) return host.id + ":" + path;
    }
    return null;
}

function openReasoning(node) {
    installStyle("mmx-reasoning-style", `
        .mmxlib-panel.mmx-reasoning { height: min(580px, 80vh); overflow: auto; }
        .mmx-reasoning .mmxlib-sub { overflow-wrap: anywhere; }
        .mmx-reasoning .mmxlib-head { flex-wrap: wrap; margin: 8px 0; font-size: 12px; }
        .mmx-reasoning strong { color: #82ce9c; }
        .mmx-reasoning strong.mmx-incomplete { color: #e7af60; }
        .mmxlib-panel.mmx-reasoning textarea { resize: none; flex: 1 1 auto; line-height: 1.5; }
    `);
    const id = key(app.graph?.id, node.type, executionId(node) ?? node.id);
    const { panel, close } = frame(true, { size: "reasoning", onClose: () => { viewer = null; } });
    panel.classList.add("mmx-reasoning");
    const status = element("strong");
    const meta = element("span");
    const head = element("div", "mmxlib-head");
    head.setAttribute("role", "status");
    head.append(status, meta);
    const model = element("div", "mmxlib-sub");
    const text = element("textarea");
    text.readOnly = true;
    text.spellcheck = false;
    text.setAttribute("aria-label", "Reasoning");
    const buttons = element("div", "mmxlib-row");
    const note = element("span", "mmxlib-problem mmxlib-calm");
    const clear = element("button", "", "Clear");
    const done = element("button", "", "Close");
    const hand = element("button", "mmxlib-go", "Copy");
    clear.onclick = () => { records.delete(id); paint(); };
    done.onclick = close;
    hand.onclick = () => copy(text.value, hand);
    buttons.append(note, clear, done, hand);
    panel.append(element("h3", "mmxlib-title", "Last reasoning"), head, model, text, buttons);

    function paint() {
        const last = records.get(id);
        status.textContent = last ? STATUS[last.status] || "Failed" : "No attempt yet";
        status.classList.toggle("mmx-incomplete", !!last && last.status !== "completed");
        meta.textContent = last ? [
            last.tokens != null ? last.tokens.toLocaleString() + " output tokens" : "",
            last.time,
        ].filter(Boolean).join("  /  ") : "";
        model.textContent = last?.model?.split(" \u00b7 ")[0] || "Run this node to see the reasoning returned by the model.";
        text.value = last?.text || "";
        text.scrollTop = 0;
        text.placeholder = last ? "No separate reasoning was available for this attempt." : "";
        note.textContent = last?.truncated ? "Only the last 1,048,576 characters are shown." :
            "Kept in this tab until reload.";
        clear.disabled = !last;
        hand.disabled = !text.value;
    }
    viewer = { id, paint };
    paint();
    panel.focus();
}

export function reasoningButtons(node) {
    if (!TYPES.has(node.type)) return [];
    return [{
        label: "Last reasoning",
        tooltip: "Read or copy the last model attempt, including partial reasoning after a failure.",
        onClick: () => openReasoning(node),
    }];
}
