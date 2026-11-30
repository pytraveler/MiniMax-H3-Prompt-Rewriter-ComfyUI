import { app } from "../../scripts/app.js";
import { api } from "../../scripts/api.js";
import { refresh, setWidgetValue, widgetNamed } from "./mmx_controls.js";
import { origin, refreshAll, watch } from "./refmods.js";
import { apiInputSwitches } from "./api_writer_slots.js";

export const STACK = "refmod_stack";
export const STACK_NODE = "MiniMaxH3RewriterRefModStack";
export const STACK_STATE = "stack_state";
export const STACK_PREVIEWS = "/minimax_h3_rewriter/refmods/preview";
const UI_KEY = "minimax_h3_refmod_stack";
const ADAPTER = "MiniMaxH3ReferenceAdapter";
const inventory = new WeakMap();
const recent = new Map();
const knownSources = [STACK_NODE, ADAPTER];
const v3Writers = new Set(["MiniMaxH3UniversalWriter", "MiniMaxH3UniversalRewriter", "MiniMaxH3PromptWriterOmni"]);

function stackOrigin(node) {
    return origin(node, node.inputs?.find((input) => input.name === STACK)?.link);
}

export function stackConnected(node) {
    return node.inputs?.some((input) => input.name === STACK && input.link != null) ?? false;
}

export function stackAvailable(node, off) {
    return stackConnected(node) && !off.includes(STACK);
}

function readLayout(node) {
    try { return JSON.parse(widgetNamed(node, "reference_layout")?.value || "{}") ?? {}; }
    catch { return {}; }
}

export function toggleStack(node) {
    const layout = readLayout(node);
    const off = new Set(Array.isArray(layout.off) ? layout.off : []);
    if (off.has(STACK)) off.delete(STACK);
    else off.add(STACK);
    setWidgetValue(node, "reference_layout", JSON.stringify({ ...layout, off: [...off] }));
}

function sourceStamp(node) {
    const parent = node.inputs?.find((input) => input.name === (node.type === ADAPTER ? "mods" : STACK));
    const upstream = parent?.link == null ? null : origin(node, parent.link)?.source;
    const owner = node.type === ADAPTER ? upstream : node;
    const widget = owner && widgetNamed(owner, STACK_STATE);
    watch(widget);
    const vaes = node.inputs?.filter((input) => input.name === "vae" || input.name === "audio_vae")
        .map((input) => [input.name, input.link]);
    const stamp = JSON.stringify([
        node.type, String(node.id), String(parent?.link ?? ""), upstream?.type,
        String(upstream?.id ?? ""), widget?.value, vaes,
    ]);
    const reusable = typeof widget?.value === "string" && (node.type === ADAPTER || !upstream);
    return { stamp, reusable, raw: widget?.value };
}

export function stackInventory(node) {
    const { stamp, reusable, raw } = sourceStamp(node);
    const own = inventory.get(node);
    let manifest = own?.stamp === stamp ? own.manifest : null;
    if (!manifest && reusable) manifest = recent.get(stamp);
    if (manifest?.state != null && manifest.state !== raw) return null;
    return manifest ?? null;
}

export function stackSlots(node, off = []) {
    const origin = stackOrigin(node);
    const known = origin && stackInventory(origin.source);
    return (known?.entries ?? []).map((one) => ({
        name: one.slot, displayName: one.name, connected: true, kind: one.kind, stack: true,
        refmod: { name: one.name, channel: one.kind === "audio" ? "audio" : "visual" },
        stackEnabled: !off.includes(STACK),
        detail: [
            `${one.name} · ${one.strength.toFixed(2)} · #${one.copy}`,
            ...(!one.has_view ? [
                `Connect the H3 ${one.kind === "audio" ? "audio_vae" : "vae"} to preview this component.`,
            ] : []),
        ].join("\n"),
    }));
}

export function stackPreviewUrl(name) {
    return api.apiURL(`${STACK_PREVIEWS}?${new URLSearchParams({ name, members: "1" })}`);
}

export function stackPreview(node, slot, kind) {
    if (!slot.startsWith("mod_")) return null;
    const source = stackOrigin(node)?.source;
    const known = source && stackInventory(source);
    const one = known?.entries.find((entry) => entry.slot === slot);
    if (!one) return null;
    const held = known.previews?.[one.source];
    const data = held?.kind === kind ? held : null;
    const file = kind !== "audio" && !data?.thumb && one.library_name ? {
        filename: one.name, kind: "image", url: stackPreviewUrl(one.library_name), type: "refmod",
        key: `${source.id}:${slot}`,
    } : null;
    return { data, file };
}

app.registerExtension({
    name: "minimax_h3_rewriter.refmod_stack",
    setup() {
        apiInputSwitches(
            { has: (node) => v3Writers.has(node?.type) },
            (node) => {
                const off = readLayout(node).off;
                return !Array.isArray(off) || !off.includes(STACK);
            },
            toggleStack,
            (name) => name === STACK ? name : null,
        )();
    },
    beforeRegisterNodeDef(nodeType, nodeData) {
        if (!knownSources.includes(nodeData.name)) return;
        const onExecuted = nodeType.prototype.onExecuted;
        nodeType.prototype.onExecuted = function (output) {
            const result = onExecuted?.apply(this, arguments);
            const manifest = output?.[UI_KEY]?.[0];
            if (manifest?.version === 1 && Array.isArray(manifest.entries)) {
                const { stamp, reusable, raw } = sourceStamp(this);
                if (manifest.state != null && manifest.state !== raw) return result;
                inventory.set(this, { stamp, manifest });
                // ComfyUI can reuse an intermediate without replaying its execution UI.
                // Reuse our last preview only for the same serialized source settings.
                if (reusable) {
                    recent.delete(stamp);
                    recent.set(stamp, manifest);
                    if (recent.size > 8) recent.delete(recent.keys().next().value);
                }
                refresh(this);
                refreshAll(this.graph);
            }
            return result;
        };
    },
});
