import { installStyle, setWidgetValue, showWidget, widgetNamed } from "./mmx_controls.js";
import { confirmed, copy, element, frame, mayClose, warned } from "./mmx_window.js";

const FIELD = "candidate_lab";
const STYLE = [
    ".mmxlib-panel.mmxlib-wide.mmx-lab { width:min(1090px,94vw); height:min(850px,87vh); }",
    ".mmxlib-panel.mmxlib-wide.mmx-lab.mmx-lab-three { width:min(1450px,95vw); }",
    ".mmx-lab-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(min(100%,max(390px,48%)),1fr));",
    "  grid-auto-rows:minmax(255px,1fr); overflow:auto; flex:1; gap:12px; padding:2px; }",
    ".mmx-lab-three .mmx-lab-grid { grid-template-columns:repeat(auto-fit,minmax(min(100%,max(390px,31%)),1fr)); }",
    ".mmx-lab-card { display:flex; flex-direction:column; gap:9px; padding:12px; min-width:0;",
    "  border:1px solid var(--border-color,#555); border-radius:8px; }",
    ".mmx-lab-card[data-active=true] { border-color:#4c94ea; }",
    ".mmx-lab-card header { display:flex; align-items:center; gap:8px; font-size:13px; font-weight:600; }",
    ".mmx-lab-card header span { margin-left:auto; font-size:11px; font-weight:400; opacity:.72; }",
    ".mmx-lab .mmx-lab-card textarea { flex:1; line-height:1.55; padding:10px; resize:none; }",
    ".mmx-lab .mmxlib-row { flex-wrap:wrap; }",
    ".mmx-lab-card .mmxlib-row { margin:0; gap:6px; }",
    ".mmx-lab .mmxlib-row button:first-child { margin-right:auto; }",
    ".mmx-lab-setup .mmxlib-row { flex-wrap:wrap; }",
    ".mmx-lab-setup .mmxlib-row:first-of-type { justify-content:flex-start; margin:4px 0 12px; }",
    ".mmx-lab-setup .mmxlib-row [aria-pressed] { min-width:46px; }",
    ".mmx-lab-setup .mmxlib-row span { font-size:13px; margin-right:4px; }",
].join("\n");

function read(node) {
    try { return JSON.parse(widgetNamed(node, FIELD).value) || {}; }
    catch { return {}; }
}

function button(label, action, primary = false) {
    const b = element("button", primary ? "mmxlib-go" : "", label);
    b.type = "button";
    b.addEventListener("click", action);
    return b;
}

function ticket() {
    return Date.now().toString(36) + "-" + Math.random().toString(36).slice(2);
}

function store(node, data) {
    if (data && data.mode !== "review") {
        setWidgetValue(node, "repeat_last", false);
        setWidgetValue(node, "bypass", false);
    }
    setWidgetValue(node, FIELD, data ? JSON.stringify(data) : "");
    refreshLab(node);
}

function guidance(value = "") {
    const input = element("input");
    input.type = "text";
    input.maxLength = 2000;
    input.placeholder = "Optional direction, e.g. vary camera movement and lighting";
    input.value = value;
    return input;
}

function setup(node, state) {
    const { panel, handle, close } = frame(false, { sticky: true });
    panel.classList.add("mmx-lab-setup");
    const pending = state.mode === "generate";
    const direction = guidance(state.direction);
    let count = state.count || 2;
    const choices = element("div", "mmxlib-row");
    choices.append(element("span", "", "Alternatives"));
    const buttons = [2, 3, 4].map(n => button(String(n), () => choose(n)));
    function choose(n) {
        count = n;
        buttons.forEach((b, i) => {
            b.classList.toggle("mmxlib-go", i + 2 === n);
            b.setAttribute("aria-pressed", String(i + 2 === n));
        });
    }
    choose(count);
    choices.append(...buttons);
    const actions = element("div", "mmxlib-row");
    if (pending) actions.append(button("Cancel generation", () => { store(node, null); close(); }));
    const leave = async () => {
        if (await mayClose(count !== (state.count || 2) || direction.value !== (state.direction || ""))) close();
    };
    handle.onEscape = leave;
    actions.append(button("Close", leave), button(pending ? "Update next run" : "Generate on next run", async () => {
        if (state.items && !await confirmed("Replace this set on the next run? Save any cards you want to keep in the Prompt library first.")) return;
        store(node, { mode: "generate", count, ticket: ticket(), direction: direction.value });
        close();
    }, true));
    panel.append(element("h3", "mmxlib-title", "Creative Candidate Lab"),
        element("p", "mmxlib-sub", "Run once to compare alternatives. All cards share one writer response and its token limit. Choose a card and run again to continue this branch. Cards are stored in the workflow."),
        choices, direction, actions);
    direction.focus();
}

const viewing = new WeakSet();

function review(node, state, openSave) {
    if (viewing.has(node)) return;
    const { panel, handle, close } = frame(true, {
        sticky: true, size: "candidate-lab", onClose: () => viewing.delete(node),
    });
    viewing.add(node);
    panel.classList.add("mmx-lab");
    panel.classList.toggle("mmx-lab-three", state.count === 3);
    const grid = element("div", "mmx-lab-grid");
    const direction = guidance(state.direction);
    const fields = [];
    const replacing = state.mode === "replace";
    const changed = () => fields.some((field, i) => field.value !== state.items[i]) ||
        direction.value !== (state.direction || "");
    const leave = async () => { if (await mayClose(changed())) close(); };
    handle.onEscape = leave;
    function apply(mode, index = state.index) {
        const empty = fields.find(f => !f.value.trim());
        if (empty) {
            empty.focus();
            return warned("Each candidate needs a prompt.");
        }
        store(node, { ...state, items: fields.map(f => f.value), index, mode,
            direction: direction.value, ticket: mode === "replace" ? ticket() : state.ticket });
        close();
    }
    state.items.forEach((text, i) => {
        const card = element("article", "mmx-lab-card");
        const selected = state.mode === "use" && state.index === i;
        card.dataset.active = String(selected);
        const title = "Candidate " + (i + 1);
        const header = element("header", "", title + (selected ? "  /  Selected" : ""));
        const length = element("span");
        const field = element("textarea");
        fields.push(field);
        field.setAttribute("aria-label", title);
        field.spellcheck = false;
        field.maxLength = 128000;
        field.value = text;
        const update = () => { length.textContent = field.value.length.toLocaleString() + " characters"; };
        field.addEventListener("input", update);
        update();
        header.append(length);
        const actions = element("div", "mmxlib-row");
        actions.append(button("Regenerate on run", () => apply("replace", i)),
            button("Copy", e => copy(field.value, e.currentTarget)),
            button("Save", e => field.value.trim() ? openSave(node, e.currentTarget,
                { text: field.value, task: state.task, references: state.references, node_class: node.type })
                : warned("Enter a prompt before saving.")),
            button("Use this", () => apply("use", i), true));
        card.append(header, field, actions);
        grid.append(card);
    });
    const footer = element("div", "mmxlib-row");
    footer.append(button("Clear set", async () => {
        if (await confirmed("Remove all cards from this workflow and return to normal writing?")) {
            store(node, null);
            close();
        }
    }), button("New set", async () => {
        if (!await mayClose(changed())) return;
        close();
        setup(node, state);
    }), button("Close", leave), button(replacing ? "Cancel regeneration" : "Keep edits",
        () => apply(replacing ? "review" : state.mode)));
    panel.append(element("h3", "mmxlib-title", "Creative Candidate Lab"),
        element("p", "mmxlib-sub", replacing ? "Run to regenerate candidate " + (state.index + 1) + " only."
            : "Use this sends the edited prompt on the next run. It stays selected until you clear the set or choose another card."),
        grid, element("label", "mmxlib-field", "Direction for regeneration"), direction, footer);
    panel.focus();
}

export function labButtons(node, openSave) {
    if (!widgetNamed(node, FIELD)) return [];
    function open() {
        installStyle("mmx-lab-style", STYLE);
        const state = read(node);
        if (Array.isArray(state.items) && state.items.length >= 2 && state.items.length <= 4) review(node, state, openSave);
        else setup(node, state);
    }
    const executed = node.onExecuted;
    node.onExecuted = function (message) {
        const result = executed?.apply(this, arguments);
        const data = message?.mmx_candidates?.[0];
        if (!data) return result;
        const pending = read(node);
        if (pending.ticket !== data.ticket) return result;
        if (pending.mode === "generate" || pending.mode === "replace") {
            store(node, data);
            open();
        } else if (pending.mode === "review") open();
        return result;
    };
    return [{ label: "Candidate Lab", tooltip: "Compare and edit 2-4 alternative prompts", onClick: open }];
}

export function refreshLab(node) {
    if (!node.mmxLabButton) return;
    showWidget(node, FIELD, false);
    const { mode, count, index } = read(node);
    const status = mode === "use" ? " #" + (index + 1) : mode === "review" ? " (choose)"
        : mode === "generate" ? " (run x" + count + ")" : mode === "replace" ? " (redo #" + (index + 1) + ")" : "";
    node.mmxLabButton.textContent = "Candidate Lab" + status;
}
