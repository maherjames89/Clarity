// Main Street Helper web page. Talks to web/server.py; every value from the server is set with
// textContent, never innerHTML, so text from search results cannot inject markup.
"use strict";

const TABS = ["events", "outreach", "competitors", "ask"];
const SEARCH_DETAIL = {
  events: "Checking event listings for dates, locations, and organizers.",
  outreach: "Looking up the organizer, how vendors apply, and where to send it.",
  competitors: "Checking nearby businesses, their prices and what customers say.",
  ask: "Searching the web for sources you can check.",
};
const NOT_FOUND = "not found";
const COPIED_MS = 1500;

const state = { event: null, chat: [] };
const $ = (selector, root = document) => root.querySelector(selector);
const panel = (name) => $(`#panel-${name}`);
const results = (name) => $(".results", panel(name));

// ---------- small DOM helpers ----------

function el(tag, attrs = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attrs)) {
    if (key === "class") node.className = value;
    else if (key === "text") node.textContent = value;
    else node.setAttribute(key, value);
  }
  node.append(...children.filter((c) => c !== null && c !== undefined));
  return node;
}

const icon = (name, size) => el("img", { src: `icons/${name}.svg`, width: size, height: size, alt: "" });

function safeUrl(url) {
  const text = String(url || "").trim();
  return /^https?:\/\//i.test(text) ? text : null;
}

const isKnown = (value) => value && String(value).trim().toLowerCase() !== NOT_FOUND;

function sourceLink(url, label) {
  const href = safeUrl(url);
  if (!href) return null;
  const text = label || new URL(href).hostname.replace(/^www\./, "");
  return el("a", { class: "link-source", href, target: "_blank", rel: "noopener noreferrer" },
    el("span", { text }), icon("external", 13));
}

function statusLine(text, kind = "ok") {
  return el("p", { class: `status ${kind}`, role: kind === "error" ? "alert" : "status" },
    kind === "ok" ? icon("check", 17) : null, el("span", { text }));
}

function sourcesBlock(sources) {
  const unique = [...new Map(sources.filter((s) => safeUrl(s.url)).map((s) => [s.url, s])).values()];
  if (!unique.length) return null;
  const list = el("ul", {}, ...unique.map((s) => el("li", {}, sourceLink(s.url, s.title || s.url))));
  return el("details", { class: "sources" },
    el("summary", {}, el("span", { text: `Sources (${unique.length})` }), icon("down", 17)), list);
}

// ---------- tabs ----------

function showTab(name) {
  for (const tab of TABS) {
    const button = $(`#tab-${tab}`);
    const selected = tab === name;
    button.setAttribute("aria-selected", String(selected));
    button.tabIndex = selected ? 0 : -1;
    $("img", button).src = `icons/tab-${tab}-${selected ? "on" : "off"}.svg`;
    panel(tab).hidden = !selected;
  }
}

function onTabKey(event) {
  const step = { ArrowRight: 1, ArrowLeft: -1 }[event.key];
  if (!step) return;
  const index = TABS.indexOf(event.target.dataset.tab);
  const next = TABS[(index + step + TABS.length) % TABS.length];
  showTab(next);
  $(`#tab-${next}`).focus();
}

// ---------- talking to the server ----------

async function stream(url, body, onEvent) {
  const response = await fetch(url, {
    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body),
  });
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    throw new Error(payload.error || `The server answered ${response.status}.`);
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { value, done } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const lines = buffer.split("\n");
    buffer = lines.pop();
    for (const line of lines) if (line.trim()) onEvent(JSON.parse(line));
  }
}

function profile() {
  return { business: $("#business").value.trim(), area: $("#area").value.trim() };
}

function setBusy(button, busy) {
  const label = $("span", button);
  if (busy) button.dataset.label = label.textContent;
  label.textContent = busy ? "Searching…" : button.dataset.label;
  button.classList.toggle("is-busy", busy);
  button.disabled = busy;
  $("img", button).hidden = busy;
}

function progressCard(firstLabel, detail) {
  const label = el("span", { text: firstLabel });
  const card = el("div", { class: "progress" },
    el("p", { class: "status", role: "status" }, icon("search-status", 17), label),
    el("p", { class: "detail", text: detail }));
  return { card, setLabel: (text) => { label.textContent = text; } };
}

/** Run one job: show progress, then hand the report and sources to render(). */
async function runJob(name, button, url, body, render) {
  const out = results(name);
  const progress = progressCard("Starting…", SEARCH_DETAIL[name]);
  out.replaceChildren(progress.card);
  setBusy(button, true);
  let report = null;
  try {
    await stream(url, body, ({ event, data }) => {
      if (event === "search_start") progress.setLabel(`Searching: ${data}…`);
      else if (event === "search_done") progress.setLabel(`Read ${data.count} results for “${data.query}”`);
      else if (event === "report") report = data;
      else if (event === "error") throw new Error(data);
      else if (event === "done") out.replaceChildren(...render(report, data).filter(Boolean));
    });
  } catch (error) {
    out.replaceChildren(statusLine(error.message || "Search failed. Check your internet and try again.", "error"));
  } finally {
    setBusy(button, false);
  }
}

function runFeature(name, button, extra = "") {
  const { business, area } = profile();
  if (!business || !area) {
    results(name).replaceChildren(statusLine("Fill in your business and neighborhood first.", "error"));
    $(business ? "#area" : "#business").focus();
    return;
  }
  const render = { events: renderEvents, outreach: renderDraft, competitors: renderCompetitors }[name];
  runJob(name, button, "/api/run", { feature: name, business, area, extra }, (report, done) =>
    report ? render(report, done.sources, area) : [statusLine(done.answer, "error")]);
}

// ---------- Events ----------

function renderEvents(report, sources, area) {
  const events = report.events || [];
  const count = `Found ${events.length} event${events.length === 1 ? "" : "s"} in ${area}`;
  const pick = isKnown(report.top_pick) ? el("p", { class: "empty-hint", text: `Start here: ${report.top_pick}` }) : null;
  const cards = events.length ? events.map(eventCard) : [el("p", { class: "empty-hint", text: "No upcoming events found." })];
  return [statusLine(count), pick, ...cards, sourcesBlock(sources)];
}

function eventCard(event) {
  const row = (label, value) => el("div", {}, el("dt", { text: label }), el("dd", { text: value || NOT_FOUND }));
  const chip = isKnown(event.deadline) ? el("span", { class: "chip" }, icon("calendar", 14), el("span", { text: `Apply by ${event.deadline}` })) : null;
  const draft = el("button", { class: "btn-secondary", type: "button" }, icon("mail", 16), el("span", { text: "Draft message to organizer" }));
  draft.addEventListener("click", () => selectEvent(event));
  return el("article", { class: "card-sand" },
    el("div", { class: "event-heading" }, el("h3", { text: event.name }), chip),
    el("div", { class: "divider" }),
    el("dl", { class: "details" },
      row("When:", event.date), row("Where:", event.place), row("Apply:", event.how_to_apply), row("Fee:", event.fee)),
    el("div", { class: "event-actions" },
      el("div", { class: "link-wrap" }, sourceLink(event.url, `View the ${event.name} listing`)), draft));
}

// ---------- Outreach ----------

function outreachRequest(event) {
  // Same wording as frontend/events.py, so both front ends ask the Outreach agent the same thing.
  return `The organizer of ${event.name} (${event.date}, ${event.place}), asking for a vendor spot. Event page: ${event.url}`;
}

function selectEvent(event) {
  state.event = event;
  $("#added-text").textContent = `Added ${event.name} to your Outreach tab. Select Outreach above to generate your message.`;
  $("#added").hidden = false;
  $("#outreach-empty").hidden = true;
  $("#go-events").hidden = true;
  $('[data-run="outreach"]').hidden = false;
  $("#outreach-intro").textContent = "Turn the event you picked into a short, personal message.";
  results("outreach").replaceChildren(statusLine("Event details carried over from Events"), eventContext(event));
}

function eventContext(event) {
  const lines = [event.date, event.place, `How to apply: ${event.how_to_apply}`].filter(isKnown).join("\n");
  return el("div", { class: "card-sand" },
    el("p", { class: "context-title", text: "Event context" }),
    el("div", { class: "context-box" },
      el("p", { class: "name", text: event.name }),
      el("p", { class: "lines", text: lines }),
      sourceLink(event.url, `View the ${event.name} listing`)));
}

function copyButton(label, getText) {
  const text = el("span", { text: label });
  const button = el("button", { class: "btn-secondary", type: "button" }, icon("copy", 16), text);
  button.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(getText());
      text.textContent = "Copied";
    } catch {
      text.textContent = "Copy failed: select the text instead";
    }
    setTimeout(() => { text.textContent = label; }, COPIED_MS);
  });
  return button;
}

function editableBlock(value, cssClass) {
  const view = el("p", { class: `draft-text ${cssClass}`, text: value });
  const editor = el("textarea", { class: `draft-text ${cssClass}`, rows: 9, name: "message", "aria-label": "Edit message" });
  editor.value = value;
  editor.hidden = true;
  editor.addEventListener("input", () => { view.textContent = editor.value; });
  return { view, editor, current: () => editor.value };
}

function renderDraft(report, sources) {
  const subject = report.subject || "";
  const message = editableBlock(report.message || "", "message");
  const editLabel = el("span", { text: "Preview edit" });
  const edit = el("button", { class: "btn-secondary", type: "button" }, icon("edit", 16), editLabel);
  edit.addEventListener("click", () => {
    const editing = message.editor.hidden;
    message.editor.hidden = !editing;
    message.view.hidden = editing;
    editLabel.textContent = editing ? "Done editing" : "Preview edit";
    if (editing) message.editor.focus();
  });
  const draft = el("div", { class: "card-white" },
    el("div", { class: "draft-row" }, el("p", { class: "label", text: "SUBJECT" }), copyButton("Copy subject", () => subject)),
    el("p", { class: "draft-text subject", text: subject }),
    el("div", { class: "draft-row" }, el("p", { class: "label", text: "MESSAGE" }), edit, copyButton("Copy message", message.current)),
    message.view, message.editor,
    sendTo(report.send_to, subject, message.current));
  return [statusLine("Draft ready"), draft, reminder(report), sourcesBlock(sources)];
}

function sendTo(target, subject, getMessage) {
  const value = String(target || "").trim();
  const line = el("p", { class: "send-to" }, el("strong", { text: "Send to: " }));
  if (/^[^@\s]+@[^@\s]+\.[a-z]{2,}$/i.test(value)) {
    const mail = el("a", { href: "#", text: value });
    mail.addEventListener("click", (e) => {
      e.preventDefault();
      window.location.href = `mailto:${value}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(getMessage())}`;
    });
    line.append(mail, " (opens your email app; nothing is sent from here)");
  } else {
    line.append(safeUrl(value) ? sourceLink(value) : (isKnown(value) ? value : "Not found in the sources. Check the organizer's website."));
  }
  return line;
}

function reminder(report) {
  const brackets = [...new Set(`${report.subject} ${report.message}`.match(/\[[^\]]+\]/g) || [])];
  const tips = (report.tips || []).filter(Boolean);
  if (!brackets.length && !tips.length) return null;
  const head = brackets.length ? `Fill these in before sending: ${brackets.join(", ")}` : "Check before sending";
  return el("div", { class: "reminder", role: "note" }, icon("info", 17),
    el("div", {},
      el("p", { class: "head", text: head }),
      brackets.length ? el("p", { class: "sub", text: "Anything in [brackets] wasn't in a source. Fill it in yourself." }) : null,
      tips.length ? el("ul", {}, ...tips.map((t) => el("li", { text: t }))) : null));
}

// ---------- Competitors ----------

function renderCompetitors(report, sources) {
  const rows = report.competitors || [];
  const table = el("div", { class: "table" }, el("table", {},
    el("thead", {}, el("tr", {}, ...["Name", "Sells", "Price", "Source"].map((h) => el("th", { scope: "col", text: h })))),
    el("tbody", {}, ...rows.map((c) => el("tr", {},
      el("td", { class: "name", text: c.name }), el("td", { text: c.sells }),
      el("td", { text: isKnown(c.price) ? c.price : "Price not found" }),
      el("td", {}, sourceLink(c.url) || NOT_FOUND))))));
  const gaps = report.gaps || [];
  const gapCard = gaps.length ? el("div", { class: "card-sand gaps" },
    el("h3", { text: `${gaps.length} gap${gaps.length === 1 ? "" : "s"} you could fill` }),
    el("p", { class: "sub", text: "Ideas to test, not claims about what competitors don’t offer." }),
    ...gaps.map((g, i) => el("div", { class: "gap" },
      el("span", { class: "num", text: String(i + 1) }),
      el("p", { class: "text" }, g.gap, el("small", { text: g.evidence })),
      sourceLink(g.url)))) : null;
  const next = isKnown(report.next_step) ? el("p", { class: "next-step" }, el("strong", { text: "This week: " }), report.next_step) : null;
  const summary = isKnown(report.summary) ? el("p", { class: "empty-hint", text: report.summary }) : null;
  return [statusLine(`Found ${rows.length} nearby business${rows.length === 1 ? "" : "es"}`), summary,
    rows.length ? table : null, gapCard, next, sourcesBlock(sources)];
}

// ---------- Ask anything ----------

function plainText(markdown) {
  return String(markdown).replace(/^#+\s*/gm, "").replace(/\*\*(.+?)\*\*/g, "$1").replace(/\[([^\]]+)\]\((https?:[^)]+)\)/g, "$1 ($2)");
}

function runAsk(button) {
  const question = $("#question").value.trim();
  if (!question) {
    results("ask").replaceChildren(statusLine("Type a question first.", "error"));
    $("#question").focus();
    return;
  }
  runJob("ask", button, "/api/ask", { question, history: state.chat }, (_report, done) => {
    state.chat.push({ role: "user", content: question }, { role: "assistant", content: done.answer });
    return [statusLine("Answer ready"),
      el("div", { class: "card-white answer" }, el("p", { text: plainText(done.answer) })),
      sourcesBlock(done.sources)];
  });
}

// ---------- wiring ----------

function remember(id) {
  const input = $(`#${id}`);
  input.value = localStorage.getItem(id) || "";
  input.addEventListener("input", () => localStorage.setItem(id, input.value));
}

function init() {
  remember("business");
  remember("area");
  for (const tab of TABS) $(`#tab-${tab}`).addEventListener("click", () => showTab(tab));
  $(".tabs").addEventListener("keydown", onTabKey);
  $("#go-events").addEventListener("click", () => showTab("events"));
  document.querySelectorAll("[data-run]").forEach((button) => button.addEventListener("click", () => {
    const name = button.dataset.run;
    if (name === "ask") runAsk(button);
    else if (name === "outreach") runFeature(name, button, state.event ? outreachRequest(state.event) : "");
    else runFeature(name, button);
  }));
  showTab("events");
  fetch("/api/status").then((r) => r.json()).then(({ ready }) => {
    if (!ready) results("events").replaceChildren(statusLine("Add TAVILY_API_KEY and ANTHROPIC_API_KEY to .env, then restart the server.", "error"));
  }).catch(() => {});
}

init();
