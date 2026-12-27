import { element, frame, mayClose } from "./mmx_window.js";
import { installStyle, setWidgetValue, widgetNamed } from "./mmx_controls.js";

const LAYOUT = "reference_layout";
const MAX_NAME = 120;

function layout(node) {
    try {
        const value = JSON.parse(widgetNamed(node, LAYOUT)?.value || "{}");
        if (value && typeof value === "object" && !Array.isArray(value)) return value;
    } catch { /* Older workflows may have no layout. */ }
    return {};
}

function pictures(node, entries, strip) {
    const field = node.type === "MiniMaxH3GuidedWriterRef" ? "reference_assets" : "previous";
    const linked = node.inputs?.some(slot => slot.name === field && slot.link != null);
    const text = linked ? "" : widgetNamed(node, field)?.value || "";
    const typed = new Set();
    let reserved = 0;
    const pattern = /^[ \t]*(?:(?:[-*]|\d+[.)])[ \t]+)?<?(Subject|Picture)[ \t]*(\d+)\b/gim;
    for (const [, role, index] of String(text).matchAll(pattern)) {
        if (role.toLowerCase() === "picture") typed.add(Number(index));
        else reserved = Math.max(reserved, Number(index));
    }
    const manual = linked && field === "reference_assets";
    if (manual) for (let i = 1; i <= 9; i++) typed.add(i);
    const items = [...typed].sort((a, b) => a - b).map(number => ({
        slot: "picture_" + number, label: field, number,
    }));
    let number = Math.max(0, ...typed);
    const chips = new Map(Array.from(strip?.children || [], chip => [chip.dataset.slot, chip]));
    for (const entry of entries) {
        if (!entry.on) continue;
        if (entry.role === "Subject") reserved++;
        if (entry.role !== "Picture") continue;
        items.push({ slot: entry.name, label: entry.displayName || entry.name,
            number: ++number, chip: chips.get(entry.name) });
    }
    return { items, reserved, linked, manual };
}

function assigned({ items, reserved }, names) {
    const groups = new Map();
    const numbers = new Map();
    for (const item of items) {
        const name = names[item.slot]?.trim();
        if (!name) continue;
        if (!groups.has(name)) groups.set(name, reserved + groups.size + 1);
        numbers.set(item.slot, groups.get(name));
    }
    return numbers;
}

function savedNames(node) {
    const names = layout(node).subjects;
    if (!names || typeof names !== "object" || Array.isArray(names)) return {};
    return Object.fromEntries(Object.entries(names).filter(([, value]) => typeof value === "string" && value.trim()));
}

export function subjectControl(node, button, entries, strip) {
    const data = pictures(node, entries, strip);
    const names = savedNames(node);
    const numbers = assigned(data, names);
    const count = new Set(numbers.values()).size;
    button.textContent = count ? "Subjects (" + count + ")" : "Subjects...";
    button.title = "Assign several pictures to the same person, object or location.";
    button.onclick = () => openSubjects(node, pictures(node, entries, strip), savedNames(node));
    for (const { slot, chip } of data.items) {
        chip?.querySelector(".mmx-subject-mark")?.remove();
        const number = numbers.get(slot);
        if (!number || !chip) continue;
        const role = chip.querySelector(".mmx-chip-role");
        const badge = element("span", "mmx-subject-mark", (data.linked ? "G" : "S") + number);
        badge.title = names[slot];
        role?.appendChild(badge);
    }
}

function openSubjects(node, data, initial) {
    installStyle("mmx-ref-subjects", `
.mmx-subject-list .mmxlib-card { display: grid; align-items: center; gap: 10px;
    grid-template-columns: 44px 100px minmax(110px, 1fr) 126px 84px;
    padding: 10px 0; border-bottom: 1px solid var(--border-color, #494949); }
.mmx-subject-list .mmxlib-card > * { min-width: 0; }
.mmx-subject-list img, .mmx-subject-thumb { width: 44px; height: 44px; border-radius: 6px;
    object-fit: cover; background: #315581; display: grid; place-items: center; font-weight: 600; }
.mmx-subject-list small { display: block; opacity: .75; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.mmx-subject-list .mmx-assigned { background: #21456e; color: #e6f3ff; border-radius: 5px; }
.mmx-subject-list output { font-size: 12px; padding: 5px; text-align: center; }
@media (max-width: 640px) {
    .mmx-subject-list .mmxlib-card { grid-template-columns: 44px 1fr 90px; }
    .mmx-subject-list input { grid-column: 1 / 3; grid-row: 2; }
}
`);
    const { panel, handle, close } = frame(true, { sticky: true, size: "ref-subjects" });
    const title = "Assign pictures to subjects";
    panel.setAttribute("aria-label", title);
    const names = { ...initial };
    const list = element("div", "mmxlib-list mmx-subject-list");
    const help = "Give all views of one subject the same name. Use Reuse name to copy it. Leave blank for automatic assignment.";
    panel.append(element("div", "mmxlib-title", title), element("div", "mmxlib-sub", help));
    if (data.linked) panel.append(element("div", "mmxlib-sub", data.manual
        ? "Match the picture numbers in reference_assets. Only supplied pictures count at run time."
        : "Group numbers are provisional. The connected caption block is counted first at run time."));
    const rows = [];
    const problem = element("span", "mmxlib-problem");
    const reset = element("button", "", "Clear all");
    const cancel = element("button", "", "Cancel");
    const apply = element("button", "mmxlib-go", "Apply");
    const footer = element("div", "mmxlib-row");
    footer.append(reset, problem, cancel, apply);
    panel.append(list, footer);
    const dismiss = async () => { if (await mayClose(JSON.stringify(names) !== JSON.stringify(initial))) close(); };
    cancel.onclick = handle.onEscape = dismiss;
    function update() {
        const numbers = assigned(data, names);
        const available = [...new Set(data.items.map(item => names[item.slot]).filter(Boolean))];
        for (const { slot, reuse, result } of rows) {
            const number = numbers.get(slot);
            result.textContent = number ? (data.linked ? "Group " : "Subject ") + number : "Auto";
            result.classList.toggle("mmx-assigned", !!number);
            reuse.replaceChildren(new Option("Reuse name", ""));
            for (const name of available) if (name !== names[slot]) reuse.add(new Option(name, name));
            reuse.disabled = reuse.length === 1;
        }
        const invalid = available.some(name => /[<>\r\n\0]/.test(name) || name.length > MAX_NAME);
        problem.textContent = invalid ? "Use plain names without tags, up to 120 characters." : "";
        reset.disabled = !Object.keys(names).length;
        apply.disabled = invalid;
    }
    if (!data.items.length) list.append(element("div", "mmxlib-none",
        "Enable a Picture reference first. If the chip says subj, switch it to pic. For text input use Picture 1: on its own line."));
    for (const { slot, label, chip, number } of data.items) {
        const row = element("div", "mmxlib-card");
        const caption = "Picture " + number;
        const info = element("div", "", caption);
        info.append(element("small", "", label));
        info.title = label;
        const image = chip?.querySelector(".mmx-chip-media img");
        const preview = image?.src ? image.cloneNode(false) : element("span", "mmx-subject-thumb", "P" + number);
        const input = element("input");
        input.type = "text";
        input.maxLength = MAX_NAME;
        input.value = names[slot] || "";
        input.placeholder = "Subject name, e.g. green bag";
        input.setAttribute("aria-label", caption + " subject");
        input.oninput = () => {
            if (input.value.trim()) names[slot] = input.value.trim();
            else delete names[slot];
            update();
        };
        const reuse = element("select");
        reuse.setAttribute("aria-label", "Reuse name for " + caption);
        reuse.onchange = () => {
            if (!reuse.value) return;
            input.value = reuse.value;
            input.oninput();
        };
        const result = element("output");
        rows.push({ slot, input, reuse, result });
        row.append(preview, info, input, reuse, result);
        list.append(row);
    }
    reset.onclick = () => {
        for (const key of Object.keys(names)) delete names[key];
        for (const row of rows) row.input.value = "";
        update();
    };
    apply.onclick = () => {
        const state = layout(node);
        if (Object.keys(names).length) state.subjects = names;
        else delete state.subjects;
        setWidgetValue(node, LAYOUT, JSON.stringify(state));
        close();
    };
    update();
    rows[0]?.input.focus();
}
