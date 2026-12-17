const $ = id => document.getElementById(id);
const screen_ = $("screen"), sheet = $("sheet"), text = $("text");
const participant = new URLSearchParams(location.search).get("p") || "";
const session = crypto.randomUUID ? crypto.randomUUID() : String(Math.random()).slice(2) + Date.now();
let busy = false, shownAt = performance.now(), running = null;

// Participants, and everyone on a small screen, get only the phone, with the input inside it
const narrow = matchMedia("(max-width: 899px)");
function layout() {
  const solo = Boolean(participant) || narrow.matches;
  document.body.classList.toggle("solo", solo);
  if (solo) $("phone").append($("ask"));
  else $("examples").before($("ask"));
  $("ask").querySelector("button").textContent = solo ? "보내기" : "만들기";
}
layout();
narrow.addEventListener("change", layout);

function toast(message) {
  $("toast").textContent = message;
  $("toast").hidden = false;
  setTimeout(() => { $("toast").hidden = true; }, 2500);
}

const row = step => document.querySelector(`#steps [data-step="${step}"]`);
const seconds = ms => (ms / 1000).toFixed(1) + "초";
function startSteps(isConfirm) {
  $("steps").hidden = false;
  for (const li of document.querySelectorAll("#steps li")) {
    li.className = "";
    li.hidden = isConfirm && li.dataset.step !== "ui";
    li.querySelector("time").textContent = "";
    li.querySelector("div").replaceChildren();
  }
}
function step(e) {
  const li = row(e.step);
  if (!li) return;
  if (!e.done) {
    li.className = "on";
    running = { li, from: performance.now() };
    return;
  }
  li.className = "ok";
  li.querySelector("time").textContent = seconds(e.ms);
  li.querySelector("div").replaceChildren(...(e.step === "plan" ? e.done.map(c => Object.assign(document.createElement("code"), { textContent: c })) : [e.done.join(", ")]));
  running = null;
}
setInterval(() => { if (running) running.li.querySelector("time").textContent = seconds(performance.now() - running.from); }, 100);

function finish(out) {
  screen_.innerHTML = out.html;
  if (out.ms.ui) step({ step: "ui", done: ["전체 " + seconds(out.ms.total)], ms: out.ms.ui });
  if (!out.confirm) return;
  $("sheet-app").textContent = out.confirm.app_title;
  $("sheet-title").textContent = out.confirm.summary;
  $("sheet-note").textContent = out.confirm.handoff ? "확인하면 앱의 결제·승인 화면으로 이어져요. 데모에서는 자동으로 승인돼요." : "확인을 눌러야 실행돼요.";
  sheet.hidden = false;
  $("sheet-title").focus();  // not the confirm button: a second Enter must not pay
}

async function post(path, body) {
  if (busy) return;
  busy = true;
  const sent = performance.now();
  screen_.classList.add("busy");
  screen_.setAttribute("aria-busy", "true");
  sheet.hidden = true;
  startSteps(path === "/api/confirm");
  try {
    const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ session, participant, think_ms: Math.round(sent - shownAt), ...body }) });
    if (!r.ok) throw new Error(r.status);
    const reader = r.body.pipeThrough(new TextDecoderStream()).getReader();
    let rest = "", done = false;
    for (;;) {
      const part = await reader.read();
      if (part.done) break;
      const lines = (rest + part.value).split("\n");
      rest = lines.pop();
      for (const e of lines.map(JSON.parse)) {  // all HTML here was sanitized by the server; CSP blocks inline scripts as well
        if (e.done === true) { done = true; finish(e); }
        else if (e.html) {
          if (!screen_.classList.contains("writing")) screen_.scrollTop = 0;
          screen_.classList.add("writing");
          screen_.innerHTML = e.html;
        } else step(e);
      }
    }
    if (!done) throw new Error("stopped");
  } catch (e) {
    toast("연결이 끊겼어요. 다시 시도해 주세요.");
    sheet.hidden = true;
  } finally {
    if (running) running.li.className = "";
    running = null;
    busy = false;
    shownAt = performance.now();
    screen_.classList.remove("busy", "writing");
    screen_.removeAttribute("aria-busy");
  }
}

// What the user filled in near the button: its form, or the whole screen
function values(button) {
  const out = {};
  for (const el of (button.closest("form") || screen_).querySelectorAll("input, select, textarea")) {
    if (!el.name || ((el.type === "radio" || el.type === "checkbox") && !el.checked)) continue;
    out[el.name] = out[el.name] ? out[el.name] + ", " + el.value : el.value;
  }
  return out;
}

screen_.addEventListener("click", e => {
  const b = e.target.closest("button");
  if (!b) return;
  if (b.name === "open") return toast("실제 서비스에서는 앱이 열려요.");
  if (b.name === "request") return post("/api/turn", { text: b.value });
  const find = box => box && box.querySelector("h1, h2, h3, strong");
  const title = find(b.closest("li")) || find(b.closest("form")) || find(screen_);
  post("/api/turn", { tap: { label: b.textContent.trim(), name: b.name, value: b.value, near: title ? title.textContent.trim() : "", values: values(b) } });
});
screen_.addEventListener("submit", e => {
  e.preventDefault();
  const b = e.target.querySelector("button");
  if (b) b.click();
});
$("ask").addEventListener("submit", e => {
  e.preventDefault();
  const request = text.value.trim();
  if (!request || busy) return;
  if (document.body.classList.contains("solo")) text.value = "";
  post("/api/turn", { text: request });
});
text.addEventListener("keydown", e => {
  if (e.key !== "Enter" || e.shiftKey || e.isComposing || e.keyCode === 229) return;  // Enter that only finishes a Korean syllable
  e.preventDefault();
  $("ask").requestSubmit();
});
$("examples").addEventListener("click", e => {
  if (e.target.tagName !== "BUTTON" || busy) return;
  text.value = e.target.textContent;
  $("ask").requestSubmit();
});
$("yes").addEventListener("click", () => post("/api/confirm", { yes: true }));
$("no").addEventListener("click", () => post("/api/confirm", { yes: false }));
