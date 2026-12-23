import { ask, element, frame, mayClose, warned } from "./mmx_window.js";
import { installStyle, refresh, setWidgetValue, showWidget, widgetNamed } from "./mmx_controls.js";

export const MULTICLIP = "MiniMaxH3MultiClipWriter";
const WINDOWS = "LightX2V Windows";
const value = (node, name) => widgetNamed(node, name)?.value;
const set = (node, name, next) => setWidgetValue(node, name, next);

function button(label, click, primary = false) {
    const b = element("button", primary ? "mmxlib-go" : "", label);
    b.type = "button";
    b.onclick = click;
    return b;
}

async function edit(node) {
    let raw = value(node, "board");
    if (value(node, "action") === "Generate" || value(node, "repeat_last") || !raw) {
        const { ok, payload } = node.mmxLastStoryboard ? { ok: true, payload: {} } : await ask("/minimax_h3_rewriter/memory/text?node=" + encodeURIComponent(node.id));
        if (!ok) return warned(payload.error || "Could not read the last storyboard.");
        raw = node.mmxLastStoryboard || payload.text || raw;
    }
    let board;
    try {
        board = JSON.parse(raw);
        if (board.version !== 1 || typeof board.global_prompt !== "string" ||
            !Array.isArray(board.clips) || !board.clips.length || board.clips.length > 121 ||
            board.clips.some(c => !c || typeof c.prompt !== "string" || typeof c.beat !== "string" ||
                !Number.isFinite(c.duration))) throw new Error();
    } catch {
        return warned("Run MultiClip Writer once with Generate, then open the storyboard to edit its clips.",
            { title: "No storyboard yet" });
    }
    const fixed = value(node, "target") === WINDOWS;
    const { panel, handle, close } = frame(true, { size: "storyboard", sticky: true });
    panel.classList.add("mmx-story");
    let dirty = false;
    const cancel = async () => { if (await mayClose(dirty)) close(); };
    handle.onEscape = cancel;
    const summary = element("div", "mmxlib-sub");
    const global = element("textarea");
    global.value = board.global_prompt;
    global.setAttribute("aria-label", "Global prompt");
    global.oninput = () => { board.global_prompt = global.value; dirty = true; };
    const list = element("div", "mmxlib-list");
    const issue = element("span", "mmxlib-problem");
    const rows = [];
    function timing() {
        let start = 0;
        board.clips.forEach((clip, i) => {
            if (i && fixed) start -= 5 / 24;
            const end = start + clip.duration;
            rows[i].label.textContent = (fixed ? "Window " : "Clip ") + (i + 1);
            rows[i].range.textContent = start.toFixed(3) + " - " + end.toFixed(3) + " s";
            start = end;
        });
        summary.textContent = board.clips.length + (fixed ? " windows at 24 fps, 5-frame overlap" : " clips") +
            "  /  " + start.toFixed(2) + " s  /  " + (fixed ? "Timing follows Video 1." :
            "Connect LongMedia Plan to pass these durations. Planner text import keeps its card timings.");
    }
    function apply(index) {
        const bad = board.clips.findIndex((clip, i) => !clip.beat.trim() ||
            (i + 1 !== index && !clip.prompt.trim()) || !(clip.duration >= 1 / 24 && clip.duration <= 150));
        if (bad >= 0) {
            issue.textContent = "Check duration, beat and prompt for clip " + (bad + 1) + ".";
            rows[bad].card.scrollIntoView({ block: "nearest" });
            return;
        }
        set(node, "board", JSON.stringify(board));
        set(node, "repeat_last", false);
        set(node, "bypass", false);
        set(node, "library_pick", "");
        set(node, "clip_index", index || 1);
        set(node, "action", index ? "Regenerate clip" : "Use edited");
        close();
    }
    board.clips.forEach((clip, i) => {
        const card = element("section", "mmxlib-card");
        const head = element("div", "mmxlib-head");
        const label = element("strong");
        const range = element("span");
        const duration = element("input");
        Object.assign(duration, { type: "number", min: "0.042", max: "150", step: "any",
            value: String(Number(clip.duration.toFixed(4))), disabled: fixed });
        duration.setAttribute("aria-label", "Seconds for clip " + (i + 1));
        duration.oninput = () => { clip.duration = Number(duration.value); dirty = true; timing(); };
        head.append(label, range, duration, element("span", "", "s"),
            button("Regenerate this clip on run", () => apply(i + 1)));
        card.append(head);
        for (const [key, title] of [["beat", "Action"], ["prompt", "H3 prompt"]]) {
            const field = element("textarea");
            field.rows = key === "beat" ? 2 : 7;
            field.value = clip[key];
            field.setAttribute("aria-label", title + " " + (i + 1));
            field.oninput = () => { clip[key] = field.value; dirty = true; };
            card.append(element("div", "mmxlib-field", title), field);
        }
        rows.push({ card, label, range });
        list.append(card);
    });
    timing();
    const actions = element("div", "mmxlib-row");
    actions.append(issue, button("Cancel", cancel), button("Use edited on run", () => apply(0), true));
    panel.append(element("h3", "mmxlib-title", "Edit storyboard"), summary,
        element("div", "mmxlib-field", "Global prompt"), global, list,
        element("div", "mmxlib-field", "Apply stores these edits in the workflow. Run to export or rewrite. Other clip prompts stay unchanged."),
        actions);
    panel.focus();
}

export function buildStory(node) {
    installStyle("mmx-story-style", `
.mmx-story .mmxlib-list { min-height: 120px; }
.mmx-story .mmxlib-card { padding: 14px 8px; border-bottom: 1px solid var(--border-color, #555); }
.mmx-story .mmxlib-head { font-size: 12px; flex-wrap: wrap; }
.mmx-story .mmxlib-head strong { color: #80b7fc; }
.mmx-story .mmxlib-head input { width: 76px; padding: 4px; background: var(--comfy-input-bg,#333); color: inherit; }
.mmx-story .mmxlib-head button { margin-left: auto; }
.mmx-story .mmxlib-sub { margin-bottom: 0; }
.mmx-story-bar { display: flex; width: 100%; gap: 8px; align-items: center; font: 11px system-ui; color: var(--input-text,#ddd); }
.mmx-story-bar button { padding: 5px 12px; color: white; background: #326eb7; border-radius: 5px; cursor: pointer; }
`);
    const bar = element("div", "mmx-story-bar");
    const count = element("span");
    bar.append(button("Edit storyboard", () => edit(node)), count);
    node.addDOMWidget("story_editor", "mmx_story_editor", bar, {
        serialize: false, hideOnZoom: false, getMinHeight: () => 34, getMaxHeight: () => 34,
    });
    showWidget(node, "board", false);
    const order = ["reference_layout", "task", "resolution", "target", "duration", "clips", "action", "clip_index",
        "story_editor", "backend", "profile_id", "model", "writer_model", "caption_model", "prompt", "system_prompt"];
    const first = order.map(name => widgetNamed(node, name)).filter(Boolean);
    node.widgets.splice(0, node.widgets.length, ...first, ...node.widgets.filter(w => !first.includes(w)));
    const executed = node.onExecuted;
    node.onExecuted = function (message) {
        executed?.apply(this, arguments);
        const text = message?.mmx_storyboard?.[0];
        if (!text) return;
        node.mmxLastStoryboard = text;
        if (message.mmx_redone?.[0] && value(node, "action") === "Regenerate clip") {
            set(node, "board", text);
            set(node, "action", "Use edited");
        }
        refresh(node);
    };
    return () => {
        const api = value(node, "backend") === "API Writer";
        const windows = value(node, "target") === WINDOWS;
        const generate = value(node, "action") === "Generate";
        const redo = value(node, "action") === "Regenerate clip";
        const vision = value(node, "media_mode") === "native" && value(node, "task") !== "T2VA";
        for (const name of ["duration", "clips"]) showWidget(node, name, generate && !windows);
        showWidget(node, "clip_index", redo);
        showWidget(node, "profile_id", api);
        showWidget(node, "model", api);
        showWidget(node, "writer_model", !api && (!vision || value(node, "task") === "Ref2VA"));
        showWidget(node, "caption_model", !api && vision);
        showWidget(node, "keep_model_loaded", !api);
        showWidget(node, "audio_max_seconds", api);
        showWidget(node, "batch_video_fps", !api);
        count.textContent = redo ? "Rewrite clip " + value(node, "clip_index") : !generate ? "Export edited prompts" :
            windows ? "Count and timing from Video 1" : value(node, "clips") + " clips / " + value(node, "duration") + " s";
    };
}
