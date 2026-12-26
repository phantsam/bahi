"use strict";
const FIELDS = ["supplier_gstin", "buyer_gstin", "invoice_no", "invoice_date", "taxable_value", "cgst", "sgst", "igst", "grand_total"];
const MONEY = new Set(FIELDS.slice(4)), TAX = new Set(["cgst", "sgst", "igst"]);
const $ = s => document.querySelector(s);
let lang = localStorage.bahi_lang || "en", view = location.hash.slice(1) || "check", state = null, bill = null, now = null, portal = null, seen = "";

const t = (k, ...a) => { const w = WORDS[lang][k] ?? WORDS.en[k] ?? k; return typeof w === "function" ? w(...a) : w; };
const why = s => { if (lang !== "hi") return s[0].toUpperCase() + s.slice(1); for (const [r, w] of REASONS_HI) if (r.test(s)) return s.replace(r, w); return s; };
const rupees = v => v == null || v === "" ? "" : new Intl.NumberFormat("en-IN", { minimumFractionDigits: 2, maximumFractionDigits: 2 }).format(v);
const show = (f, v) => v == null ? (TAX.has(f) ? "0.00" : t("none")) : MONEY.has(f) ? rupees(v) : v;

function el(tag, attrs = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (v === true) e.setAttribute(k, "");
    else if (v !== false && v != null) e.setAttribute(k, v);
  }
  e.append(...kids.flat().filter(x => x != null && x !== false));
  return e;
}
function say(text) { const m = $("#message"); m.textContent = text || ""; m.hidden = !text; }

async function api(path, options = {}) {
  let r;
  try { r = await fetch(path, { ...options, headers: { "X-Bahi": "1", ...options.headers } }); }
  catch { say(t("lost")); throw new Error("offline"); }
  const data = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(data.error || r.statusText);
  return data;
}
const at = path => window.bahiUrl ? bahiUrl(path) : path; // the online demo has no server: the pictures come from the program in the page
const post = (path, body) => api(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

/* ---- frame ---- */
function frame() {
  document.documentElement.lang = lang;
  for (const e of document.querySelectorAll("[data-t]")) if (e.dataset.view !== "check") e.textContent = t(e.dataset.t);
  const open = state.bills.filter(b => b.state === "check").length;
  $("[data-view=check]").replaceChildren(t("tab_check"), open ? el("b", {}, String(open)) : "");
  for (const b of document.querySelectorAll("nav button")) b.setAttribute("aria-selected", b.dataset.view === view);
  for (const m of document.querySelectorAll("main")) m.hidden = m.id !== view;
  $("#language").textContent = t("language");
  $("#firm").textContent = state.firm || state.own || t("firm_none");
  const r = state.reader;
  $("#reader").textContent = [r.now ? t("reader_now", r.now) : t("reader_" + r.state), r.queue ? t("queue", r.queue) : ""].filter(Boolean).join(" · ");
  tryBar();
  if (state.failed?.length) say(state.failed.map(f => `${f.file}: ${f.text}`).join(" "));
}

async function refresh(force) {
  const s = await api("/api/state");
  const mark = JSON.stringify(s);
  if (mark === seen && !force) return;
  seen = mark; state = s;
  frame();
  if (view === "check") await checkView(); else if (view === "register") registerView(); else await creditView();
}

/* ---- checking ---- */
async function checkView() {
  $("#list").replaceChildren(...state.bills.map(b => el("li", {}, el("button", { "aria-current": bill?.id === b.id, onclick: () => openBill(b.id) },
    el("b", {}, b.name || b.supplier_gstin || b.file), el("span", { class: "amount" }, rupees(b.grand_total)),
    el("small", {}, [b.invoice_no, b.invoice_date].filter(Boolean).map((x, i) => el("span", { class: "whole" }, (i ? "· " : "") + x + " "))), stateTag(b)))),
    state.reader.now ? el("li", { class: "reads" }, el("b", {}, state.reader.now), el("small", {}, t("reads"))) : "");
  if (!bill || !state.bills.some(b => b.id === bill.id)) {
    const first = state.bills.find(b => b.state === "check") || state.bills[0];
    if (first) return openBill(first.id);
    bill = null;
    if (state.reader.now) return readingView(state.reader);
    $("#paper").replaceChildren(el("div", { class: "empty" }, el("h2", {}, t("empty_title")), el("p", {}, t("empty_text")), el("label", { class: "button main", for: "files" }, t("add"))));
    $("#values").replaceChildren();
  }
}
/* The first bill: what Patram is doing right now */
function readingView(r) {
  if ($("#sheet_now")?.dataset.file !== r.now + r.began)
    $("#paper").replaceChildren(el("div", { class: "half now", id: "sheet_now", "data-file": r.now + r.began }, el("img", { src: at("/picture/now?" + r.began), alt: "" }), el("i", { class: "beam" })));
  $("#sheet_now").dataset.step = r.step;
  $("#values").replaceChildren(el("header", {}, el("h2", {}, t("reads_title")), el("small", {}, r.now, " · ", el("span", { id: "clock" }))),
    el("ol", { class: "steps" }, ...t("steps").map((s, i) => el("li", { class: i + 1 < r.step ? "done" : i + 1 === Math.max(1, r.step) ? "now" : "" }, s))));
  tick();
}
const tick = () => { const c = $("#clock"); if (c && state?.reader.now) c.textContent = t("so_far", Math.max(0, Math.round((Date.now() - state.reader.began) / 1000))); };
setInterval(tick, 500);
const stateTag = b => el("span", { class: "tag " + (b.open ? "ask" : b.copy_of ? "risk" : "ok") }, b.open ? t("questions", b.open) : b.copy_of ? t("copy_of") : t("ready"));
async function openBill(id) {
  bill = await api("/api/bill/" + id);
  now = FIELDS.find(f => !bill.fields[f].sure) || null;
  drawBill();
  await checkView();
}
function drawBill() {
  $("#paper").replaceChildren(...["top", "low"].map(p => el("div", { class: "half", "data-part": p }, el("img", { src: at(`/picture/${bill.id}/${p}`), alt: "" }))));
  drawValues();
}
function drawValues() {
  const open = FIELDS.filter(f => !bill.fields[f].sure);
  $("#values").replaceChildren(
    el("header", {}, el("h2", {}, open.length ? t("ask", open.length) : t("all_ready")), el("small", {}, bill.file, bill.read_sec ? ` · ${t("secs", Math.round(bill.read_sec))}` : "")),
    ...copyNote(), ...bill.notes.filter(n => n.kind !== "no_supplier_gstin" || bill.fields.supplier_gstin.sure).map(noteBox), ...FIELDS.map(fieldBox),
    el("footer", {}, el("button", { class: "quiet", onclick: removeBill }, t("remove")),
      open.length ? el("button", { onclick: confirmAll }, t("confirm_all")) : state.bills.some(b => b.state === "check" && b.id !== bill.id) ? el("button", { class: "main", onclick: nextBill }, t("next")) : null));
  drawMark();
  $("#values .answer input")?.select();
}
function copyNote() {
  const b = state.bills.find(x => x.id === bill.id), first = b?.copy_of && state.bills.find(x => x.id === b.copy_of);
  return first ? [el("p", { class: "note" }, t("copy_note", first.file), el("div", {}, el("button", { onclick: () => openBill(first.id) }, t("copy_show"))))] : [];
}
function noteBox(n) {
  const values = Object.fromEntries(FIELDS.map(f => [f, bill.fields[f].value ?? ""]));
  return el("p", { class: "note" }, n.rupees ? el("b", {}, `₹ ${rupees(n.rupees)}: `) : null, why(n.text),
    ["no_buyer_gstin", "other_buyer"].includes(n.kind) ? el("div", {}, copyButton(t("ask_gstin", values, state))) : null);
}
function copyButton(text) {
  return el("button", { onclick: async e => { e.stopPropagation(); await navigator.clipboard.writeText(text.trim()); e.target.textContent = t("copied"); }, title: text }, t("copy"));
}
function fieldBox(f) {
  const x = bill.fields[f], here = f === now;
  const box = el("div", { class: `field${x.sure ? "" : " open"}${here ? " now" : ""}` },
    el("button", { "aria-expanded": here, onclick: () => { now = here ? null : f; drawValues(); } },
      el("span", { class: "name" }, t(f)), el("span", { class: "value" + (x.value != null && (f.endsWith("gstin") || f === "invoice_no") ? " code" : "") }, x.value == null && !x.sure ? t("unread") : show(f, x.value)),
      el("span", { class: "state" }, x.sure ? "✓" : "?")));
  if (!here) return box;
  const input = el("input", { value: x.value ?? "", "aria-label": t(f), spellcheck: "false", autocomplete: "off", inputmode: MONEY.has(f) ? "decimal" : "text", class: f.endsWith("gstin") ? "code" : "" });
  const send = v => settle(f, v);
  input.addEventListener("keydown", e => { if (e.key === "Enter") send(input.value); if (e.key === "Escape") { now = null; drawValues(); } });
  box.append(el("ul", { class: "why" }, ...(x.by === "person" ? [t("by_person")].concat(x.was != null && x.was !== x.value ? [`${t("was")} ${show(f, x.was)}`] : []) : x.why).map(w => el("li", {}, why(w)))));
  if (x.choices?.length) box.append(el("p", { class: "choices" }, el("small", {}, t("other")), ...x.choices.map(c => el("button", { onclick: () => send(c) }, show(f, c)))));
  box.append(el("div", { class: "answer" }, input, el("button", { class: x.sure ? "" : "main", onclick: () => send(input.value) }, t("yes")), el("button", { onclick: () => send("") }, t("not_there"))));
  return box;
}
function drawMark() {
  document.querySelectorAll(".mark").forEach(m => m.remove());
  const s = now && bill.fields[now].spot;
  if (!s) return;
  const half = $(`.half[data-part=${s.part}]`), [a, b, c, d] = s.box;
  const m = el("div", { class: "mark" + (bill.fields[now].sure ? " ok" : ""), style: `left:${a / 10 - .5}%;top:${b / 10 - .7}%;width:${(c - a) / 10 + 1}%;height:${(d - b) / 10 + 1.4}%` });
  half.append(m);
  m.scrollIntoView({ block: "center", behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
}
async function settle(f, v) {
  try {
    bill = await post("/api/bill/" + bill.id, { field: f, value: v });
    say("");
  } catch (e) {
    const box = $("#values .field.now");
    box.querySelector(".bad")?.remove();
    box.append(el("p", { class: "bad", role: "alert" }, e.message));
    return;
  }
  now = FIELDS.find(g => !bill.fields[g].sure) || null;
  await refresh();
  if (!now && state.bills.some(b => b.state === "check")) return nextBill();
  drawValues();
}
async function confirmAll() { bill = await post("/api/bill/" + bill.id, { confirm: true }); now = null; await refresh(); if (state.bills.some(b => b.state === "check")) nextBill(); else drawValues(); }
function nextBill() { const i = state.bills.findIndex(b => b.id === bill.id), l = [...state.bills.slice(i + 1), ...state.bills.slice(0, i)]; const n = l.find(b => b.state === "check"); if (n) openBill(n.id); }
async function removeBill() { if (!confirm(t("remove_sure"))) return; await api("/api/bill/" + bill.id, { method: "DELETE" }); bill = null; await refresh(true); }

/* ---- register ---- */
const download = (kind, word, look) => el("a", { class: "button " + look, href: `/export/${kind}`, download: `purchase_register.${kind}`, onclick: e => { e.currentTarget.href = at(`/export/${kind}`); } }, t(word));
function grid(head, rows, foot) {
  const cell = (tag, c) => Array.isArray(c) ? el(tag, { class: c[1] }, c[0]) : el(tag, {}, c ?? "");
  return el("div", { class: "wide" }, el("table", {}, el("thead", {}, el("tr", {}, ...head.map(h => cell("th", h)))),
    el("tbody", {}, ...rows.map(r => el("tr", r.id ? { "data-id": r.id, onclick: () => go("check", r.id) } : {}, ...r.cells.map(c => cell("td", c))))),
    foot ? el("tfoot", {}, el("tr", {}, ...foot.map(c => cell("td", c)))) : null));
}
const supplier = b => el("span", {}, b.name || "", el("small", { class: "code under" }, b.supplier_gstin || ""));
const num = v => [rupees(v), "n"];
function registerView() {
  const s = state.totals, box = el("div", { class: "sheet" });
  box.append(el("div", { class: "bar" }, el("h2", {}, t("tab_register")), download("xlsx", "excel", "main"), download("csv", "csv", "")));
  if (!state.bills.length) { $("#register").replaceChildren(el("div", { class: "sheet" }, el("p", { class: "empty" }, t("no_bills")))); return; }
  if (state.problems?.length) box.append(el("div", { class: "block" }, el("header", {}, el("h3", {}, t("twice")), ...state.problems.map(p => el("p", {}, t(p.kind), " ", ...p.ids.flatMap((i, n) => { const x = state.bills.find(y => y.id === i); return [n ? ", " : "", el("a", { href: "#check", onclick: e => { e.preventDefault(); go("check", i); } }, x ? x.file : i)]; }))))));
  box.append(grid([t("date"), t("supplier"), t("number"), [t("tax"), "n"], [t("total"), "n"], t("state")],
    state.bills.map(b => ({ id: b.id, cells: [[b.invoice_date || "", "day"], supplier(b), b.invoice_no, num(b.tax), num(b.grand_total), b.open ? [stateTag(b), "ask"] : stateTag(b)] })),
    [t("ready") + ": " + s.ready, "", "", num(s.tax), num(s.total), ""]));
  if (state.months?.length) box.append(el("h3", {}, t("by_month")), grid([t("month"), [t("bills"), "n"], [t("taxable_value"), "n"], ["CGST", "n"], ["SGST", "n"], ["IGST", "n"], [t("total"), "n"]],
    state.months.map(m => ({ cells: [m.month, [String(m.bills), "n"], num(m.taxable), num(m.cgst), num(m.sgst), num(m.igst), num(m.total)] }))));
  $("#register").replaceChildren(box);
}

/* ---- tax credit ---- */
async function creditView() {
  portal = await api("/api/gstr2b");
  const s = state.totals, box = el("div", { class: "sheet" }), r = portal.result;
  const risk = r ? r.at_risk : s.at_risk, safe = r ? r.credit_ok : s.credit_safe;
  box.append(el("div", { class: "sums" }, el("div", {}, el("span", {}, t("tax_all")), el("strong", {}, "₹ " + rupees(s.tax))), el("div", { class: "ok" }, el("span", {}, t("tax_safe")), el("strong", {}, "₹ " + rupees(safe))),
    el("div", { class: "risk" }, el("span", {}, t("tax_risk")), el("strong", {}, "₹ " + rupees(risk)))));
  const block = (title, text, head, rows) => rows.length && box.append(el("div", { class: "block" }, el("header", {}, el("h3", {}, title), text ? el("p", {}, text) : null), grid(head, rows)));
  const b = id => state.bills.find(x => x.id === id) || {};
  if (r) {
    box.append(el("p", {}, t("portal_good", r.good.length) + " " + t("hidden")));
    block(t("missing"), t("missing_text"), [t("date"), t("supplier"), t("number"), [t("rupees"), "n"], ""], r.missing.map(m => ({ id: m.bill, cells: [[b(m.bill).invoice_date, "day"], supplier(b(m.bill)),
      el("span", {}, b(m.bill).invoice_no || "", m.near ? el("small", {}, ` ${t("near")} ${m.near.number}`) : ""), num(m.tax), copyButton(t("ask_missing", b(m.bill), state))] })));
    block(t("differs"), "", [t("date"), t("supplier"), t("number"), t("what")], r.differs.map(m => ({ id: m.bill, cells: [[b(m.bill).invoice_date, "day"], supplier(b(m.bill)), b(m.bill).invoice_no, m.what.join(" · ")] })));
    block(t("blocked"), "", [t("date"), t("supplier"), t("number"), t("what"), [t("rupees"), "n"]], r.blocked.map(m => ({ id: m.bill, cells: [[b(m.bill).invoice_date, "day"], supplier(b(m.bill)), b(m.bill).invoice_no, m.reason, num(b(m.bill).tax)] })));
    block(t("no_bill"), t("no_bill_text"), [t("date"), t("supplier"), t("number"), [t("rupees"), "n"]], r.no_bill.map(e => ({ cells: [[e.date, "day"], e.name || e.gstin, e.number, num(+e.cgst + +e.sgst + +e.igst)] })));
  }
  const risky = state.bills.filter(x => x.state === "ready" && x.risk && !x.copy_of);
  block(t("risk_title"), t("risk_text"), [t("date"), t("supplier"), t("number"), t("what"), [t("rupees"), "n"], ""],
    risky.map(x => ({ id: x.id, cells: [[x.invoice_date, "day"], supplier(x), x.invoice_no, t("risk_" + x.risk), num(x.tax), copyButton(t("ask_gstin", x, state))] })));
  if (!risky.length && !r) box.append(el("p", {}, t("risk_none")));
  box.append(el("div", { class: "block" }, el("header", {}, el("h3", {}, t("portal_title")), el("p", {}, t("portal_text"))),
    el("label", { class: "drop" }, t("portal_drop"), el("input", { type: "file", accept: ".json,.xlsx", hidden: true, onchange: e => sendPortal(e.target.files[0]) }))));
  for (const p of portal.problems || []) box.append(el("p", { class: "bad" }, p));
  $("#credit").replaceChildren(box);
}
async function sendPortal(f) { if (!f) return; try { await api("/api/gstr2b?name=" + encodeURIComponent(f.name), { method: "POST", body: f }); say(""); } catch (e) { say(e.message); } await creditView(); }

/* ---- the demo: things to try ---- */
const TRY = [["try_one", "09-navjeevan.jpg"], ["try_two", "10-rewa.jpg"], ["try_portal", "gstr2b.json"]];
const tried = new Set();
function tryBar() {
  const left = state.reader.state === "demo" ? TRY.filter(([, f]) => !tried.has(f) && !state.bills.some(b => b.file === f)) : [];
  $("#try").hidden = !left.length;
  $("#try").replaceChildren(t("try"), ...left.map(([word, f]) => el("button", { onclick: async () => {
    tried.add(f);
    const file = new File([await (await fetch("/demo/" + f)).blob()], f);
    if (f.endsWith(".json")) { await sendPortal(file); await go("credit"); } else { await upload([file]); await go("check"); }
  } }, t(word))));
}

/* ---- actions ---- */
async function go(v, id) { view = v; history.replaceState(null, "", "#" + v); if (id) { bill = await api("/api/bill/" + id); now = null; } frame(); if (v === "check") { if (bill) drawBill(); await checkView(); } else if (v === "register") registerView(); else await creditView(); }
async function upload(files) {
  say("");
  for (const f of files) try { await api("/api/upload?name=" + encodeURIComponent(f.name), { method: "POST", body: f }); } catch (e) { say(`${f.name}: ${e.message}`); }
  await refresh(true);
}
for (const b of document.querySelectorAll("nav button")) b.onclick = () => go(b.dataset.view);
$("#files").onchange = e => { upload(e.target.files); };
$("#language").onclick = async () => { lang = lang === "en" ? "hi" : "en"; localStorage.bahi_lang = lang; frame(); if (view === "check" && bill) drawValues(); await go(view); };
$("#firm").onclick = () => { const f = $("#own form"); f.firm.value = state.firm || ""; f.own.value = state.own || ""; $("#own_error").hidden = true; $("#own").showModal(); };
$("#own form").addEventListener("submit", async e => {
  if (e.submitter?.value !== "yes") return;
  e.preventDefault();
  try { await post("/api/firm", { firm: e.target.firm.value.trim(), own: e.target.own.value.trim() }); $("#own").close(); if (bill) bill = await api("/api/bill/" + bill.id); await refresh(true); if (bill && view === "check") drawValues(); }
  catch (x) { $("#own_error").textContent = x.message; $("#own_error").hidden = false; }
});
addEventListener("dragover", e => { e.preventDefault(); document.body.classList.add("drag"); });
addEventListener("dragleave", e => { if (!e.relatedTarget) document.body.classList.remove("drag"); });
addEventListener("drop", e => { e.preventDefault(); document.body.classList.remove("drag"); const f = [...e.dataTransfer.files]; if (view === "credit" && f[0]) sendPortal(f[0]); else upload(f); });
refresh(true).then(() => setInterval(() => refresh().catch(() => {}), 1500));
