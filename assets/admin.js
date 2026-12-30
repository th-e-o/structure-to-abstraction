// Human checks. The cases come encrypted in review.json; answers leave as a code only the project can read.
(() => {
const fr = document.documentElement.lang === "fr", L = (en, f) => fr ? f : en;
const base = new URL(".", document.currentScript.src), root = document.getElementById("app");
const tx = v => v == null ? "" : typeof v === "string" ? v : v[fr ? "fr" : "en"];
const un64 = s => Uint8Array.from(atob(s), c => c.charCodeAt(0));
const to64 = u => btoa(Array.from(u, c => String.fromCharCode(c)).join(""));
const enc = new TextEncoder(), S = crypto.subtle;
let data;

function el(tag, props = {}, ...kids) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) k in e ? e[k] = v : e.setAttribute(k, v);
  e.append(...kids.filter(k => k != null));
  return e;
}
const store = {
  get(k) { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch { return false; } }
};
const session = {
  get() { try { return sessionStorage.getItem("review:pw"); } catch { return null; } },
  set(v) { try { v ? sessionStorage.setItem("review:pw", v) : sessionStorage.removeItem("review:pw"); } catch {} }
};

async function unlock(pw) {
  const r = await fetch(new URL("review.json", base), { cache: "no-cache" });
  if (!r.ok) throw new Error("load");
  const f = await r.json();
  const clean = pw.toLowerCase().replace(/[^a-z0-9]/g, "");
  const raw = await S.importKey("raw", enc.encode(clean), "PBKDF2", false, ["deriveKey"]);
  const key = await S.deriveKey({ name: "PBKDF2", hash: "SHA-256", salt: un64(f.salt), iterations: f.iter }, raw, { name: "AES-GCM", length: 256 }, false, ["decrypt"]);
  let plain;
  try { plain = await S.decrypt({ name: "AES-GCM", iv: un64(f.iv) }, key, un64(f.ct)); } catch { throw new Error("password"); }
  data = JSON.parse(new TextDecoder().decode(plain));
}

async function seal(obj) {
  const pub = await S.importKey("raw", un64(data.pub), { name: "ECDH", namedCurve: "P-256" }, false, []);
  const eph = await S.generateKey({ name: "ECDH", namedCurve: "P-256" }, false, ["deriveBits"]);
  const ephPub = new Uint8Array(await S.exportKey("raw", eph.publicKey));
  const hk = await S.importKey("raw", await S.deriveBits({ name: "ECDH", public: pub }, eph.privateKey, 256), "HKDF", false, ["deriveKey"]);
  const key = await S.deriveKey({ name: "HKDF", hash: "SHA-256", salt: ephPub, info: enc.encode("review") }, hk, { name: "AES-GCM", length: 256 }, false, ["encrypt"]);
  const iv = crypto.getRandomValues(new Uint8Array(12));
  const ct = new Uint8Array(await S.encrypt({ name: "AES-GCM", iv }, key, enc.encode(JSON.stringify(obj))));
  return "R1." + to64(new Uint8Array([...ephPub, ...iv, ...ct]));
}

const saveKey = (t, who) => `review:${t.id}:${who}`;
const load = (t, who) => store.get(saveKey(t, who)) || { answers: {}, at: 0 };
const isDone = (t, a) => !!a && !!(t.options ? a[0] : a[1].trim());
const count = (t, st) => t.items.filter(i => isDone(t, st.answers[i.id])).length;
function show(...kids) { root.replaceChildren(...kids); }
function top() { root.scrollIntoView(); }

function login(message) {
  const input = el("input", { type: "password", id: "pw", autocomplete: "current-password", autocapitalize: "none", spellcheck: false, required: true });
  const msg = el("p", { className: "note", role: "status" }, message || "");
  const go = el("button", { type: "submit", className: "main" }, L("Open", "Ouvrir"));
  const form = el("form", { className: "login" }, el("label", { htmlFor: "pw" }, L("Password", "Mot de passe")), input, go, msg);
  form.onsubmit = async e => {
    e.preventDefault(); go.disabled = true; msg.textContent = L("Opening…", "Ouverture…");
    try { await unlock(input.value); session.set(input.value); home(); }
    catch (x) {
      go.disabled = false;
      msg.textContent = x.message === "password" ? L("Wrong password.", "Mot de passe incorrect.") : L("The checks could not be loaded. Try again.", "Les vérifications n'ont pas pu être chargées. Réessayez.");
    }
  };
  show(form);
}

const brief = t => [el("h3", {}, L("Why we ask", "Pourquoi on vous le demande")), el("p", {}, tx(t.why)), el("h3", {}, L("What to do", "Ce qu'il y a à faire")), el("p", {}, tx(t.todo))];

function home() {
  const who = store.get("review:who"), known = data.reviewers.some(r => r.id === who);
  const people = el("fieldset", { className: "who" }, el("legend", {}, L("You are", "Vous êtes")), ...data.reviewers.map(r => {
    const i = el("input", { type: "radio", name: "who", checked: r.id === who });
    i.onchange = () => { store.set("review:who", r.id); home(); };
    return el("label", {}, i, " ", tx(r.label));
  }));
  const list = el("ul", { className: "checks" }, ...data.tasks.map(t => {
    const n = known ? count(t, load(t, who)) : 0;
    const b = el("button", { className: "main", disabled: !known }, n === 0 ? L("Start", "Commencer") : n < t.items.length ? L("Continue", "Reprendre") : L("Review and send", "Relire et envoyer"));
    b.onclick = () => { run(t, who); top(); };
    return el("li", {}, el("h2", {}, tx(t.title)), ...brief(t), el("p", { className: "note" }, known ? L(`${n} of ${t.items.length} cases answered`, `${n} cas sur ${t.items.length} remplis`) : L("Say who you are first.", "Dites d'abord qui vous êtes.")), b);
  }));
  const out = el("button", {}, L("Lock", "Verrouiller"));
  out.onclick = () => { session.set(null); data = null; login(); };
  show(people, list, out);
}

function run(t, who) {
  const st = load(t, who), order = (t.orders && t.orders[who] || t.items.map(i => i.id)).map(id => t.items.find(i => i.id === id));
  const first = () => order.findIndex(i => !isDone(t, st.answers[i.id]));
  let at = Math.min(st.at || 0, order.length - 1);
  const save = () => { st.at = at; const ok = store.set(saveKey(t, who), st); warn.hidden = ok; };
  const warn = el("p", { role: "alert", hidden: true }, L("This browser refuses to save. Send your answers before closing the page.", "Ce navigateur refuse de sauvegarder. Envoyez vos réponses avant de fermer la page."));
  const back = () => { const b = el("button", {}, L("All checks", "Toutes les vérifications")); b.onclick = () => { home(); top(); }; return b; };

  const rules = () => (t.intro || []).map(p => el("p", { className: "rule" }, tx(p)));

  function start() {
    const go = el("button", { className: "main" }, L("Go to the first case", "Voir le premier cas"));
    go.onclick = () => { card(); top(); };
    const answers = t.options && el("ul", { className: "key-answers" }, ...t.options.map(o => el("li", {}, el("b", {}, o.id), " ", tx(o.label))));
    show(...[el("h2", {}, tx(t.title)), ...brief(t), el("h3", {}, L("The question for each case", "La question pour chaque cas")), el("p", {}, tx(t.question)), answers, t.intro && el("h3", {}, L("Rules and example", "Règles et exemple")), ...rules(), el("div", { className: "row more" }, back(), go)].filter(Boolean));
  }

  function card() {
    const it = order[at], a = st.answers[it.id] || ["", ""];
    const set = (k, v) => { a[k] = v; st.answers[it.id] = a; save(); progress(); };
    const status = el("p", { className: "note" }), bar = el("progress", { max: order.length, "aria-label": L("Progress", "Avancement") });
    const progress = () => { const n = count(t, st); bar.value = n; status.textContent = L(`Case ${at + 1} of ${order.length}, ${n} answered`, `Cas ${at + 1} sur ${order.length}, ${n} remplis`); };
    const help = el("details", {}, el("summary", {}, L("Why, what to do, and rules", "Pourquoi, quoi faire et règles")), ...brief(t), ...rules());
    const blocks = it.blocks.flatMap(b => [el("h3", {}, tx(b.label)), b.list ? el("ul", {}, ...b.list.map(x => el("li", {}, tx(x)))) : el("p", { className: "said" }, tx(b.text))]);
    const choice = t.options && el("fieldset", { className: "options" }, el("legend", {}, tx(t.question)), ...t.options.map(o => {
      const i = el("input", { type: "radio", name: "answer", checked: a[0] === o.id });
      i.onchange = () => set(0, o.id);
      return el("label", {}, i, el("b", {}, o.id), el("span", {}, tx(o.label)));
    }));
    const note = el("textarea", { id: "note", rows: t.options ? 2 : 5, value: a[1] });
    note.oninput = () => set(1, note.value);
    const label = el("label", { htmlFor: "note" }, t.options ? L("Comment (optional)", "Remarque (facultative)") : tx(t.question));
    const prev = el("button", { disabled: at === 0 }, L("Previous", "Précédent"));
    prev.onclick = () => { at--; save(); card(); top(); };
    const last = at === order.length - 1, next = el("button", { className: "main" }, last ? L("Finish", "Terminer") : L("Next", "Suivant"));
    next.onclick = () => { if (last) return finish(); at++; save(); card(); top(); };
    const send = el("button", {}, L("Send my answers", "Envoyer mes réponses"));
    send.onclick = finish;
    progress();
    show(bar, status, warn, help, ...blocks, ...[choice, label, note].filter(Boolean), el("div", { className: "row" }, prev, next), el("div", { className: "row more" }, back(), send));
  }

  async function finish() {
    save();
    const n = count(t, st), missing = order.length - n;
    const code = await seal({ v: 1, task: t.id, who, at: new Date().toISOString(), answers: st.answers });
    const text = `${tx(t.title)} (${n}/${order.length})\n${code}`;
    const msg = el("p", { className: "note", role: "status" });
    const area = el("textarea", { className: "code", readOnly: true, rows: 6, value: text, "aria-label": L("Code to send", "Code à envoyer") });
    const copy = el("button", { className: navigator.share ? "" : "main" }, L("Copy the code", "Copier le code"));
    copy.onclick = async () => {
      try { await navigator.clipboard.writeText(text); msg.textContent = L("Copied.", "Copié."); }
      catch { area.focus(); area.select(); msg.textContent = L("Select the code below and copy it.", "Sélectionnez le code ci-dessous et copiez-le."); }
    };
    const share = navigator.share && el("button", { className: "main" }, L("Share", "Partager"));
    if (share) share.onclick = () => navigator.share({ text }).catch(e => { if (e.name !== "AbortError") msg.textContent = L("Sharing failed. Copy the code instead.", "Le partage a échoué. Copiez plutôt le code."); });
    const file = el("a", { href: URL.createObjectURL(new Blob([text], { type: "text/plain" })), download: `${t.id}-${who}.txt` }, L("Download as a file", "Télécharger en fichier"));
    const kids = [el("h2", {}, L("Send your answers", "Envoyer vos réponses"))];
    if (missing) {
      const go = el("button", {}, L("Go to the next empty case", "Aller au prochain cas vide"));
      go.onclick = () => { at = first(); save(); card(); top(); };
      kids.push(el("p", {}, L(`Cases still empty: ${missing}. You can send now and send again later.`, `Cas encore vides : ${missing}. Vous pouvez envoyer maintenant, puis renvoyer plus tard.`)), go);
    }
    kids.push(el("p", {}, who === "dosto" ? L("Paste this code in the project thread.", "Collez ce code dans le fil du projet.") : L("Send this code to Dosto by message or email.", "Envoyez ce code à Dosto, par message ou par e-mail.")),
      el("p", { className: "note" }, L("It contains your answers and comments, encrypted: Dosto cannot read them from the code.", "Il contient vos réponses et remarques, chiffrées : Dosto ne peut pas les lire dans le code.")),
      el("div", { className: "row" }, ...(share ? [share] : []), copy), msg, area, el("p", {}, file));
    const edit = el("button", {}, L("Back to the cases", "Revenir aux cas"));
    edit.onclick = () => { card(); top(); };
    kids.push(el("div", { className: "row more" }, edit, back()));
    show(...kids); top();
  }
  Object.keys(st.answers).length ? card() : start();
}

(async () => {
  const pw = session.get();
  if (pw) try { await unlock(pw); return home(); } catch (e) { if (e.message === "password") session.set(null); }
  login();
})();
})();
