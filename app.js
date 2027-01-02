/* Shows the list in data/projects.js. No framework and nothing to install, so
   there is nothing that needs updating later.
   Text that comes from projects is always added as plain text, never as HTML. */
(function () {
  "use strict";

  const NAME = "Raft";
  const PAGE = 48;
  const LANGUAGES = {
    en: "English", ro: "Română", es: "Español", pt: "Português", fr: "Français", de: "Deutsch",
    it: "Italiano", pl: "Polski", tr: "Türkçe", ru: "Русский", zh: "中文", ja: "日本語",
  };
  const CATEGORIES = ["office", "media", "games", "home", "money", "learning", "health", "system", "ai", "dev"];
  const DEVICES = { android: "Android", ios: "iPhone", windows: "Windows", mac: "Mac", linux: "Linux", web: "" };

  const DATA = window.SITE_DATA || { updated: "", projects: [] };
  const RULES = DATA.rules || { minAgeDays: 30, maxIdleDays: 120, licences: [] };
  const $ = (id) => document.getElementById(id);
  let lang = "en";
  let T = window.I18N.en;

  /* ---------- small helpers ---------- */
  function h(tag, props, ...children) {
    const el = document.createElement(tag);
    for (const [key, value] of Object.entries(props || {})) {
      if (value === undefined || value === null || value === false) continue;
      if (key === "class") el.className = value;
      else if (key.startsWith("on")) el.addEventListener(key.slice(2), value);
      else if (key === "value" || key === "checked") el[key] = value;
      else el.setAttribute(key, value === true ? "" : value);
    }
    el.append(...children.flat(Infinity).filter((c) => c !== null && c !== undefined && c !== false && c !== ""));
    return el;
  }
  const loading = {};
  /* A script tag instead of fetch(), so it also works when opened as a file. */
  function loadScript(name, src) {
    if (name && window[name]) return Promise.resolve();
    return loading[src] ||= new Promise((done, fail) => document.head.append(h("script", { src, onload: done, onerror: fail })));
  }
  const fill = (text, values) => text.replace(/\{(\w+)\}/g, (_, key) => values[key]);
  const device = (id) => DEVICES[id] || T.browser;
  const listOf = (items) => new Intl.ListFormat(lang, { type: "conjunction" }).format(items);
  const plain = (text) => text.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/ı/g, "i").replace(/ł/g, "l");

  function ago(day) {
    const days = Math.max(0, Math.floor((Date.now() - Date.parse(day)) / 864e5));
    const rtf = new Intl.RelativeTimeFormat(lang, { numeric: "auto" });
    return days < 14 ? rtf.format(-days, "day") : days < 60 ? rtf.format(-Math.round(days / 7), "week")
      : rtf.format(-Math.round(days / 30), "month");
  }

  /* ---------- finding projects ---------- */
  const visible = () => DATA.projects.filter((p) => !p.writtenIn || p.writtenIn === lang);

  const SORT = {
    top: (a, b) => b.stars - a.stars,
    new: (a, b) => (b.added || b.created).localeCompare(a.added || a.created) || b.stars - a.stars,
    fresh: (a, b) => b.updated.localeCompare(a.updated) || b.stars - a.stars,
  };

  /* Projects are described in English, so everyday words in the visitor's
     language are also looked up under their English meaning. */
  function meanings(word) {
    const found = [word];
    if (word.length > 3 && word.endsWith("s")) found.push(word.slice(0, -1));   // photos, photo
    for (const [english, local] of Object.entries(T.words || {})) {
      if (local.split(",").some((w) => { const x = plain(w); return word === x || (x.length > 3 && word.startsWith(x)) || (/[\u3040-\u9fff]/.test(x) && word.includes(x)); })) {
        found.push(...english.split(" "));
      }
    }
    return found;
  }

  function searchIn(projects, query) {
    const small = new Set(plain(T.smallWords || "").split(","));
    const words = plain(query).split(/[^\p{L}\p{N}+#]+/u).filter(Boolean);
    const useful = words.filter((w) => !small.has(w));
    const asked = (useful.length ? useful : words).map(meanings);
    if (!asked.length) return projects;
    const need = Math.ceil(asked.length / 2);
    const hits = [];
    for (const p of projects) {
      p.index ||= {
        title: " " + plain(p.title) + " " + plain(p.repo.replace(/[-_/.]/g, " ")),
        text: " " + plain(p.description).replace(/[^\p{L}\p{N}+#]+/gu, " "),
        tags: " " + (p.tags || []).join(" ").replace(/-/g, " ") + " " + (p.platforms || []).join(" "),
      };
      let matched = 0, score = 0;
      for (const options of asked) {
        let best = 0;
        for (const w of options) {
          best = Math.max(best, p.index.title.includes(" " + w) ? 10 : 0, p.index.text.includes(" " + w) ? 6 : 0,
            p.index.tags.includes(" " + w) ? 4 : 0, w.length > 4 && p.index.title.includes(w) ? 5 : 0);
        }
        if (best) matched++;
        score += best;
      }
      // Between equal matches, finished everyday programs come before building blocks.
      const everyday = (p.category === "ai" || p.category === "dev" ? 0 : 5) + (p.installers ? 3 : 0);
      if (matched >= need) hits.push([matched * 100 + score + everyday + Math.log10(p.stars + 1), p]);
    }
    return hits.sort((a, b) => b[0] - a[0]).map((x) => x[1]);
  }

  function select(s) {
    let list = visible().filter((p) =>
      (!s.c || p.category === s.c) &&
      (!s.os || (s.ready ? p.installers || [] : p.platforms || []).includes(s.os)) &&
      (!s.ready || p.installers));
    if (s.q) list = searchIn(list, s.q);
    const sort = s.sort || (s.q ? "match" : "top");
    return sort === "match" ? list : [...list].sort(SORT[sort]);
  }

  /* ---------- addresses ---------- */
  const projectLink = (p) => "#/p/" + p.repo;
  function browseLink(state) {
    const params = new URLSearchParams(Object.entries(state).filter(([, v]) => v));
    const text = params.toString();
    return "#/browse" + (text ? "?" + text : "");
  }

  /* ---------- pieces ---------- */
  function box(p) {
    const title = h("span", { class: "box-title" }, p.title);
    title.style.setProperty("--fs", Covers.titleSize(p.title).toFixed(2));
    return h("span", { class: "stand" }, h("span", { class: "box k-" + p.category }, title, Covers.art(p.category, p.repo)));
  }

  function card(p) {
    const on = (p.platforms || []).map(device);
    return h("li", {}, h("a", { class: "card", href: projectLink(p) }, box(p),
      h("span", { class: "info" },
        h("span", { class: "what", lang: p.writtenIn || "en" }, p.description),
        on.length > 0 && h("span", { class: "on", style: "display:block" }, on.slice(0, 4).join(", ")))));
  }

  function searchForm(value, state) {
    const input = h("input", { type: "search", name: "q", value: value || "", placeholder: T.searchHint, "aria-label": T.searchLabel, autocomplete: "off", enterkeyhint: "search" });
    return h("form", { class: "search", role: "search", onsubmit: (e) => {
      e.preventDefault();
      location.hash = browseLink({ ...state, q: input.value.trim(), sort: "" });
    } }, input, h("button", { class: "btn" }, T.search));
  }

  function shelf(title, projects, link) {
    if (!projects.length) return null;
    return h("section", { class: "shelf" },
      h("div", { class: "shelf-head" }, h("h2", {}, title), link && h("a", { href: link }, T.seeAll)),
      h("ul", { class: "row" }, projects.map(card)));
  }

  /* Everyday programs, and no more than three per category, so one subject cannot fill a whole shelf. */
  function varied(projects, size, perCategory = 3, already = new Set()) {
    const used = {}, out = [];
    for (const p of projects) {
      if (already.has(p)) continue;
      if (p.category === "ai" || p.category === "dev") continue;   // technical: they have their own tiles
      if ((used[p.category] = (used[p.category] || 0) + 1) > perCategory) continue;
      out.push(p);
      already.add(p);
      if (out.length === size) break;
    }
    return out;
  }

  /* ---------- tools inside the projects ---------- */
  // Tools that read, hear or speak words: only for these the language matters.
  const LANGUAGE_TOOLS = new Set(["ocr", "stt", "tts", "translate"]);
  const HOME_TOOLS = ["ocr", "objects", "stt", "cutout", "pdf", "tts", "charts", "codes"];
  const THEME_COLOUR = { images: "media", documents: "office", sound: "games", ai: "ai", data: "money", devices: "system" };
  const CANDIDATES = 5;     // how many tools an assistant gets to compare
  let byTool = null;

  function loadTools() {
    return loadScript("SITE_TOOLS", "data/tools.js").catch(() => { window.SITE_TOOLS = { themes: {}, usedFor: {}, projects: {} }; }).then(() => {
      if (byTool) return;
      byTool = {};
      for (const p of DATA.projects) for (const t of SITE_TOOLS.projects[p.repo] || []) (byTool[t.id] ||= []).push({ p, t });
    });
  }
  const toolName = (id) => (T.tools[id] || I18N.en.tools[id] || id).split("|")[0];
  const languageName = (id) => { try { return new Intl.DisplayNames([lang], { type: "language" }).of(id); } catch (e) { return LANGUAGES[id] || id; } };
  const useName = (id) => T.uses[id].split("|")[0];
  const purposes = (t) => (t.for || []).map(useName);
  function toolLink(state) {
    const text = new URLSearchParams(Object.entries(state).filter(([, v]) => v)).toString();
    return "#/tools" + (text ? "?" + text : "");
  }

  /* Can this project's tool work with text in the given language? A tool that
     does not depend on language always fits, whatever the app is written in. */
  function fits({ p, t }, textLanguage) {
    if (!LANGUAGE_TOOLS.has(t.id) || t.langs === "all") return true;
    if (t.langs) return t.langs.includes(textLanguage);
    return !p.writtenIn || p.writtenIn === textLanguage;
  }

  const wordsOf = (text) => plain(text).split(/[^\p{L}\p{N}+#]+/u).filter(Boolean);
  function closeness(word, names) {
    let best = 0;
    for (const x of names) {
      if (x === word) return 6;
      if (word.length > 2 && x.startsWith(word) || x.length > 3 && word.startsWith(x)) best = Math.max(best, 4);
      else {                                                        // same word, different ending
        let same = 0;
        while (same < x.length && x[same] === word[same]) same++;
        if (same >= Math.max(4, Math.min(x.length, word.length) - 2)) best = Math.max(best, 3);
      }
    }
    return best;
  }
  /* Chinese and Japanese have no spaces: compare pairs of characters instead. */
  const pairsOf = (text) => (plain(text).match(/[\u3040-\u9fff]{2,}/g) || []).flatMap((x) => [...x].slice(1).map((c, i) => x[i] + c));

  /* "OCR for invoices" -> the tool, what it is for, and similar tools. */
  function understand(query) {
    const small = new Set(plain(T.smallWords + "," + T.toolSmallWords).split(","));
    const asked = " " + wordsOf(query).join(" ") + " ";
    const words = [...new Set(wordsOf(query))].filter((w) => !small.has(w) && !/^[\u3040-\u9fff]{2,}$/.test(w)), pairs = [...new Set(pairsOf(query))];
    const parts = [...words, ...pairs];
    if (!parts.length) return { others: [] };
    const near = (part, text) => pairs.includes(part) ? (plain(text).includes(part) ? 5 : 0) : closeness(part, wordsOf(text));

    const about = Object.keys(byTool).map((id) => {
      const [name, more = ""] = T.tools[id].split("|"), [enName, enMore = ""] = I18N.en.tools[id].split("|");
      const libraries = [...new Set(byTool[id].flatMap(({ t }) => t.uses || []))].map((x) => plain(x));
      const hits = parts.map((x) => libraries.some((l) => x.length > 2 && (l === x || l.replace(/[^a-z0-9]/g, "") === x)) ? 10
        : Math.max(1.5 * near(x, name), 1.5 * near(x, enName), near(x, more), near(x, enMore)));
      const phrases = [name, enName, ...more.split(","), ...enMore.split(",")].map((x) => wordsOf(x).join(" "));
      const phrase = phrases.some((x) => x.includes(" ") && asked.includes(" " + x + " ")) ? 8 : 0;
      return { id, hits, phrase };
    });
    // A word that fits many tools ("text", "pictures") says little about which one is meant.
    const weight = parts.map((_, i) => 1 / (1 + Math.log2(Math.max(1, about.filter((a) => a.hits[i] >= 3).length))));
    for (const a of about) {
      const uses = (SITE_TOOLS.usedFor[a.id] || []).map((x) => [parts.reduce((sum, part, i) => sum + (a.hits[i] >= 5 || weight[i] < 0.34 ? 0 : Math.max(near(part, T.uses[x]), near(part, I18N.en.uses[x]))), 0), x])
        .filter(([n]) => n >= 3).sort((x, y) => y[0] - x[0]);
      const listed = uses.find(([, x]) => byTool[a.id].some(({ t }) => (t.for || []).includes(x)));
      a.purpose = listed && listed[1];
      a.score = a.phrase + a.hits.reduce((sum, n, i) => sum + n * weight[i], 0) + (uses[0] ? uses[0][0] * 0.7 : 0);
    }
    const best = about.filter((a) => a.score >= 3).sort((a, b) => b.score - a.score || byTool[b.id].length - byTool[a.id].length);
    if (!best.length) return { others: [] };
    return { tool: best[0].id, purpose: best[0].purpose, others: best.slice(1, 5).filter((a) => a.score > best[0].score * 0.4).map((a) => a.id) };
  }

  /* ---------- the visitor's list of chosen tools ---------- */
  const keyOf = ({ p, t }) => p.repo + " " + t.id;
  let picked = [], memory = true;
  /* Always read from the browser's memory, so that two open tabs share one list. */
  function readPicked() {
    if (memory) try { picked = JSON.parse(localStorage.getItem("picked") || "[]").filter((x) => typeof x === "string"); } catch (e) { memory = false; }
    return picked;
  }
  function setPicked(list) {
    picked = list;
    if (memory) try { localStorage.setItem("picked", JSON.stringify(list)); } catch (e) { memory = false; /* private window */ }
    showPicked();
  }
  function pickedItems() {
    return readPicked().map((key) => {
      const [repo, id] = key.split(" ");
      return (byTool && byTool[id] || []).find(({ p }) => p.repo === repo);
    }).filter(Boolean);
  }
  function pickButton(key) {
    return h("button", { class: "btn quiet small", "data-pick": key, onclick: () => {
      const list = readPicked();
      setPicked(list.includes(key) ? list.filter((x) => x !== key) : [...list, key]);
    } });
  }
  /* The bar at the bottom and all "add to my list" buttons on the page. */
  function showPicked() {
    for (const button of document.querySelectorAll("[data-pick]")) labelPick(button);
    const bar = $("picked"), wasOpen = bar.querySelector("details[open]");
    bar.hidden = !picked.length;
    document.body.classList.toggle("has-picked", picked.length > 0);
    if (!picked.length) return bar.replaceChildren();
    if (!byTool) return loadTools().then(showPicked);
    const items = pickedItems(), said = h("p", { class: "said", role: "status" });
    const kinds = new Set(items.map(({ t }) => t.id));
    bar.replaceChildren(h("div", { class: "wrap" },
      h("details", { open: Boolean(wasOpen) }, h("summary", {}, fill(T.picked, { n: items.length })),
        h("ul", {}, items.map((x) => h("li", {}, h("span", {}, h("b", {}, x.p.title), " · " + toolName(x.t.id)),
          h("button", { class: "remove", title: T.unpick, "aria-label": T.unpick + ": " + x.p.title, onclick: () => setPicked(readPicked().filter((k) => k !== keyOf(x))) }, "✕"))))),
      h("div", { class: "take" }, copyButton("btn", T.copyAll, () => pickedItems(), lang, said),
        h("button", { class: "btn quiet", onclick: () => setPicked([]) }, T.emptyList)),
      kinds.size < items.length && h("p", { class: "hint" }, T.pickedHint), said));
  }
  function labelPick(button) {
    const on = picked.includes(button.dataset.pick);
    button.textContent = on ? T.unpick : T.pick;
    button.setAttribute("aria-pressed", String(on));
  }
  addEventListener("storage", (e) => { if (e.key === "picked" || e.key === null) { readPicked(); showPicked(); } });

  /* ---------- copying for the AI assistant ---------- */
  async function toClipboard(text) {
    try { await navigator.clipboard.writeText(text); return true; } catch (e) { /* not allowed here: try the older way */ }
    const area = h("textarea", { value: text, style: "position:fixed;top:0;opacity:0" }), focus = document.activeElement;
    document.body.append(area);
    area.select();
    let done = false;
    try { done = document.execCommand("copy"); } catch (e) { /* the text is shown instead */ }
    area.remove();
    if (focus) focus.focus({ preventScroll: true });
    return done;
  }
  /* Says how many tools were copied; if the browser refuses, shows the text itself. */
  function copyButton(style, label, items, textLanguage, said) {
    return h("button", { class: style, onclick: async (e) => {
      const button = e.currentTarget, chosen = items(), text = toolPrompt(chosen, textLanguage);
      const old = said.nextElementSibling;
      if (old && old.matches("pre.copy")) old.remove();
      if (await toClipboard(text)) { said.textContent = chosen.length > 1 ? fill(T.copiedMany, { n: chosen.length }) : T.copied; return; }
      const pre = h("pre", { class: "copy", tabindex: "0" }, text);
      said.after(pre);
      getSelection().selectAllChildren(pre);
      said.textContent = T.copyFail;
      button.blur();
    } }, label);
  }

  function toolPrompt(items, textLanguage) {
    const groups = new Map();
    for (const x of items) groups.set(x.t.id, [...(groups.get(x.t.id) || []), x]);
    const about = ({ p, t }) => [
      t.uses && fill(T.usesLine, { list: t.uses.join(", ") }),
      t.for && fill(T.forLine, { list: purposes(t).join(", ") }),
      t.files ? fill(T.pickFiles, { list: t.files.join(", ") }) : T.pickNoFiles,
      fill(T.license, { id: p.license }) + ". " + T.may[p.reuse],
    ];
    const url = (p) => "https://github.com/" + p.repo;
    const parts = [...groups].map(([id, group], i) => group.length === 1
      ? [`${i + 1}. ${toolName(id)}`, fill(T.pickFrom, { title: group[0].p.title, url: url(group[0].p) }), ...about(group[0])].filter(Boolean).join("\n")
      : [`${i + 1}. ` + fill(T.sameJob, { tool: toolName(id), n: group.length }), ...group.map(({ p, t }, k) => [
        `${i + 1}.${k + 1}. ${p.title} (${url(p)})`, ...about({ p, t }),
        fill(T.compareLine, { code: p.codeLanguage || "?", date: p.updated, n: p.stars }),
        t.stars && fill(T.ratingLine, { stars: t.stars[0], n: t.stars[1] }),
      ].filter(Boolean).join("\n"))].join("\n\n"));
    const language = items.some(({ t }) => LANGUAGE_TOOLS.has(t.id)) && fill(T.pickLanguage, { language: languageName(textLanguage) });
    return [T.pickIntro, ...parts, groups.size < items.length && T.chooseRules, [T.pickRules, language].filter(Boolean).join(" ")].filter(Boolean).join("\n\n");
  }

  function toolButtons(item, textLanguage) {
    const said = h("p", { class: "said", role: "status" });
    const pick = pickButton(keyOf(item));
    labelPick(pick);
    return [h("div", { class: "take" }, copyButton("btn small", T.copyTool, () => [item], textLanguage, said), pick), said, stars(item)];
  }

  /* ---------- stars for a tool, without an account ---------- */
  /* The first vote gives this browser a random number at Google's Firebase; the
     database lets it write only its own votes. See scripts/visitors.py. */
  const FIREBASE = DATA.firebase || {};
  /* Online without a database: better no stars and comments than broken ones. */
  const VISITORS_WRITE = Boolean(FIREBASE.database) || !DATA.home;
  const projectKey = (p) => p.repo.toLowerCase().replace("/", ":").replaceAll(".", ",");
  const remembered = (name) => { try { return JSON.parse(localStorage.getItem(name)) || {}; } catch (e) { return {}; } };
  const remember = (name, value) => { try { localStorage.setItem(name, JSON.stringify(value)); } catch (e) { /* private window */ } };
  let voter = null;                                                  // { id, token, until }

  async function ask(url, options) {
    const answer = await fetch(url, options);
    if (!answer.ok) throw new Error(String(answer.status));
    return answer.json();
  }
  async function getVoter() {
    if (voter && voter.until > Date.now()) return voter;
    const { refresh } = remembered("voter"), until = Date.now() + 50 * 60000;
    if (refresh) {
      try {
        const x = await ask("https://securetoken.googleapis.com/v1/token?key=" + FIREBASE.key, { method: "POST", body: new URLSearchParams({ grant_type: "refresh_token", refresh_token: refresh }) });
        remember("voter", { refresh: x.refresh_token });
        return voter = { id: x.user_id, token: x.id_token, until };
      } catch (e) { if (e.message !== "400") throw e; /* the number is no longer known: take a new one */ }
    }
    const x = await ask("https://identitytoolkit.googleapis.com/v1/accounts:signUp?key=" + FIREBASE.key, { method: "POST", headers: { "Content-Type": "application/json" }, body: '{"returnSecureToken":true}' });
    remember("voter", { refresh: x.refreshToken });
    return voter = { id: x.localId, token: x.idToken, until };
  }
  /* Writes this browser's own entry in one place of the database, or deletes it. */
  async function put(place, value) {
    const { id, token } = await getVoter();
    const url = `${FIREBASE.database}/${place.map(encodeURIComponent).join("/")}/${id}.json?auth=${token}`;
    await ask(url, value ? { method: "PUT", body: JSON.stringify(value) } : { method: "DELETE" });
    return id;
  }
  const now = { ".sv": "timestamp" };

  /* Good tools rise in the list, poor ones sink; a few votes move them only a little. */
  const promoted = ({ stars }) => (stars ? ((stars[0] * stars[1] + 3 * 4) / (stars[1] + 4) - 3) * 4 : 0);
  const starsText = ({ stars }) => fill(T.rating, { stars: stars[0].toLocaleString(lang), n: stars[1].toLocaleString(lang) });

  function stars(item) {
    if (!VISITORS_WRITE) return null;
    const key = projectKey(item.p) + ":" + item.t.id, said = h("p", { class: "said", role: "status" });
    const label = h("span", {}), undo = h("button", { class: "link", onclick: () => give(0) }, T.rateUndo);
    const buttons = [1, 2, 3, 4, 5].map((n) => h("button", { class: "star", "aria-label": fill(T.rateStar, { n }), onclick: () => give(n) }));
    let busy = false;
    function draw(n) {
      label.textContent = n ? T.rateMine : T.rateAsk;
      undo.hidden = !n;
      buttons.forEach((b, i) => { b.classList.toggle("on", i < n); b.textContent = i < n ? "★" : "☆"; b.setAttribute("aria-pressed", String(i + 1 === n)); });
    }
    async function give(n) {
      if (busy) return;
      if (!FIREBASE.database) { said.textContent = T.rateLater; return; }
      const before = remembered("stars")[key] || 0;
      if (n === before) return;
      busy = true;
      draw(n);
      said.textContent = "";
      try {
        await put(["votes", key], n && { stars: n, at: now });
        const { [key]: _, ...others } = remembered("stars");
        remember("stars", n ? { ...others, [key]: n } : others);
        said.textContent = n ? T.rateThanks : T.rateUndone;
      } catch (e) {
        draw(before);
        said.textContent = T.rateFail;
      }
      busy = false;
    }
    draw(remembered("stars")[key] || 0);
    return [h("div", { class: "rate" }, item.t.stars && h("b", { class: "score" }, starsText(item.t)),
      h("div", { class: "stars", role: "group", "aria-label": T.rateAsk + " " + item.p.title + ", " + toolName(item.t.id) }, label, h("span", { class: "five" }, buttons), undo)), said];
  }

  /* ---------- comments, without an account ---------- */
  /* Everyone else's come with the site, already checked by scripts/visitors.py;
     this browser remembers its own, so that it shows at once and can be changed. */
  const LINK = /:\/\/|\bwww\.|\S@\S+\.\S|\b[\w-]+\.(com|net|org|ru|xyz|top|info|shop|site|online|link|click|biz|live|store|ly|me|cc|tk)\b/i;
  function comments(p) {
    if (!VISITORS_WRITE) return null;
    const place = h("section", { class: "talk" }), key = projectKey(p);
    let editing = false;
    function draw(message) {
      const mine = remembered("comments")[key], others = ((window.SITE_COMMENTS || {})[p.repo] || []).filter((x) => !mine || x.id !== mine.id);
      others.sort((a, b) => (b.lang === lang) - (a.lang === lang));      // the visitor's language first, then the newest
      const said = h("p", { class: "said", role: "status" }, message);
      const keep = (value) => { const { [key]: _, ...rest } = remembered("comments"); remember("comments", value ? { ...rest, [key]: value } : rest); };

      const text = h("textarea", { class: "field", rows: "4", maxlength: "600", "aria-label": T.commentText, value: mine ? mine.text : "" });
      const name = h("input", { class: "field", type: "text", maxlength: "30", placeholder: T.commentName, "aria-label": T.commentName, autocomplete: "off", value: mine ? mine.name : (Object.values(remembered("comments")).at(-1) || {}).name || "" });
      const form = h("form", { onsubmit: async (e) => {
        e.preventDefault();
        const value = { text: text.value.trim(), name: name.value.trim() }, button = form.querySelector(".btn");
        if (value.text.length < 3) { said.textContent = T.commentShort; return text.focus(); }
        if (LINK.test(value.text) || LINK.test(value.name)) { said.textContent = T.commentLink; return text.focus(); }
        if (!FIREBASE.database) { said.textContent = T.commentLater; return; }
        button.disabled = true;
        try {
          const id = await put(["comments", key], { text: value.text, lang, at: now, ...(value.name && { name: value.name }) });
          keep({ ...value, id, on: new Date().toISOString().slice(0, 10) });
          editing = false;
          draw(T.commentThanks);
        } catch (x) { said.textContent = T.commentFail; button.disabled = false; }
      } }, h("p", {}, T.commentAsk), text, h("div", { class: "take" }, name, h("button", { class: "btn" }, T.commentSend)), h("p", { class: "hint" }, T.commentHint));

      const line = (x, ...actions) => h("li", {}, h("p", { class: "who" }, h("b", { dir: "auto" }, x.name || T.commentAnon), " · " + ago(x.on)),
        h("p", { class: "words", dir: "auto", lang: x.lang }, x.text), h("div", { class: "links" }, actions));
      const own = mine && line({ ...mine, name: T.commentMine, lang },
        h("button", { class: "link", onclick: () => { editing = true; draw(); place.querySelector("textarea").focus(); } }, T.commentEdit),
        h("button", { class: "link", onclick: async () => {
          try { await put(["comments", key]); keep(); draw(T.commentDeleted); } catch (x) { said.textContent = T.commentFail; }
        } }, T.commentDelete));
      const report = (x) => h("button", { class: "link", onclick: async (e) => {
        const button = e.currentTarget;
        try { await put(["reports", key, x.id], true); button.replaceWith(T.commentReported); } catch (y) { button.replaceWith(T.commentFail); }
      } }, T.commentReport);
      const count = others.length + (mine ? 1 : 0);
      place.replaceChildren(h("h2", {}, T.comments + (count ? ` (${count.toLocaleString(lang)})` : "")), ...[(!mine || editing) && form, said,
        count ? h("ul", {}, editing ? null : own, others.map((x) => line(x, report(x)))) : h("p", { class: "hint" }, T.commentNone)].filter(Boolean));
    }
    loadScript("SITE_COMMENTS", "data/comments.js").catch(() => {}).then(() => draw());
    return place;
  }

  /* Facts about one tool in one project, as short lines. */
  function toolFacts({ p, t }, textLanguage) {
    const lines = [];
    if (t.uses) lines.push(fill(T.usesLine, { list: t.uses.join(", ") }));
    if (t.for) lines.push(fill(T.forLine, { list: purposes(t).join(", ") }));
    if (LANGUAGE_TOOLS.has(t.id)) {
      const language = languageName(textLanguage);
      if (!t.langs) lines.push(T.speaksUnknown);
      else if (t.langs === "all" || t.langs.includes(textLanguage)) lines.push(fill(t.choose ? T.speaksChoose : T.speaks, { language }));
      else lines.push(fill(T.speaksOther, { list: listOf(t.langs.map(languageName)) }));
    }
    const code = t.files && h("li", {}, T.where + " ", t.files.map((f, i) => [i ? ", " : "", h("a", {
      href: `https://github.com/${p.repo}/blob/HEAD/${f.split("/").map(encodeURIComponent).join("/")}`, target: "_blank", rel: "noopener noreferrer", title: f }, f.split("/").pop())]));
    return h("ul", { class: "tool-facts" }, lines.map((x) => h("li", {}, x)), code, h("li", { class: "reuse r-" + p.reuse }, T.reuseShort[p.reuse]));
  }

  function toolRow(item, textLanguage) {
    const { p, t } = item;
    const foreign = p.writtenIn && p.writtenIn !== lang && p.writtenIn !== "other";
    const note = !LANGUAGE_TOOLS.has(t.id) ? T.foreignFine
      : t.langs === "all" || (t.langs || []).includes(textLanguage) ? T.foreignSpeaks : T.foreignPlain;
    return h("li", { class: "tool-row" }, h("a", { class: "mini", href: projectLink(p), tabindex: "-1", "aria-hidden": "true" }, box(p)),
      h("div", {}, h("h3", {}, h("a", { href: projectLink(p) }, p.title)),
        foreign ? h("p", { class: "foreign" }, fill(note, { language: languageName(p.writtenIn) }))
          : h("p", { lang: p.writtenIn || "en" }, p.description),
        toolFacts(item, textLanguage), toolButtons(item, textLanguage)));
  }

  function toolSearch(value) {
    const input = h("input", { type: "search", value: value || "", placeholder: T.toolsHint, "aria-label": T.toolsTitle, autocomplete: "off", enterkeyhint: "search" });
    return h("form", { class: "search", role: "search", onsubmit: (e) => {
      e.preventDefault();
      const q = input.value.trim();
      const found = q ? understand(q) : {};
      location.hash = toolLink({ q, t: found.tool, for: found.purpose });
    } }, input, h("button", { class: "btn" }, T.search));
  }

  function toolsPage(state) {
    if (state.t && byTool[state.t]) return toolPage(state);
    const top = [h("h1", { tabindex: "-1" }, T.toolsTitle), h("p", { class: "lead" }, T.toolsText), toolSearch(state.q)];
    const missing = state.q && h("div", { class: "empty" }, h("h2", {}, T.noTool), h("p", {}, T.noToolHint),
      h("a", { class: "btn quiet", href: browseLink({ q: state.q }) }, T.searchPrograms));
    const themes = Object.entries(SITE_TOOLS.themes).map(([theme, ids]) => h("section", { class: "theme" },
      h("h2", { class: "k-" + THEME_COLOUR[theme] }, T.themes[theme]),
      h("ul", {}, ids.filter((id) => byTool[id]).map((id) => h("li", {}, h("a", { href: toolLink({ t: id }) }, toolName(id)),
        h("span", {}, byTool[id].filter((x) => fits(x, lang)).length.toLocaleString(lang)))))));
    return [h("div", { class: "browse" }, top, missing, h("div", { class: "themes" }, themes))];
  }

  function toolPage(state) {
    const id = state.t, bound = LANGUAGE_TOOLS.has(id);
    const textLanguage = state.lang in LANGUAGES ? state.lang : lang;
    const go = (change) => { location.hash = toolLink({ ...state, ...change }); };
    const all = byTool[id].filter(({ p }) => !state.free || p.reuse === "free");
    const suitable = all.filter((x) => fits(x, textLanguage)), unsuitable = all.length - suitable.length;
    const base = state.all ? all : suitable;
    const counts = {};
    for (const { t } of base) for (const x of t.for || []) counts[x] = (counts[x] || 0) + 1;
    const named = plain(state.q || "");                              // "whisper": those built with it come first
    const weight = ({ p, t }) => ((t.uses || []).some((x) => named.includes(plain(x))) ? 12 : 0) + (t.main ? 6 : 0) + (t.files ? 3 : 0) + (t.uses ? 2 : 0) + (p.reuse === "free" ? 1 : 0) + Math.log10(p.stars + 1) + promoted(t) +
      (state.for && t.for ? 3 - t.for.indexOf(state.for) : 0);
    const results = base.filter(({ t }) => !state.for || (t.for || []).includes(state.for)).map((x) => [weight(x), x]).sort((a, b) => b[0] - a[0]).map((x) => x[1]);

    const list = h("ul", { class: "tool-list" });
    const more = h("div", { class: "more" }, h("button", { class: "btn quiet", onclick: show }, T.more));
    let shown = 0;
    function show() {
      list.append(...results.slice(shown, shown + 20).map((x) => toolRow(x, textLanguage)));
      shown += 20;
      more.hidden = shown >= results.length;
    }
    show();
    const chip = (value, label) => h("button", { class: "chip", "aria-pressed": String((state.for || "") === value), onclick: () => go({ for: value }) }, label);
    const others = state.q ? understand(state.q).others.filter((x) => x !== id) : [];
    const uses = Object.entries(counts).sort((a, b) => b[1] - a[1]);
    return [h("div", { class: "browse" }, h("a", { class: "back", href: "#/tools" }, T.allTools),
      h("h1", { tabindex: "-1" }, toolName(id)), toolSearch(state.q),
      others.length > 0 && h("p", { class: "near" }, T.near + " ", others.map((x, i) => [i ? ", " : "", h("a", { href: toolLink({ t: x }) }, toolName(x))])),
      uses.length > 0 && h("div", { class: "chips" }, chip("", T.anyUse), uses.map(([x]) => chip(x, useName(x)))),
      h("div", { class: "tools" },
        bound && h("label", {}, T.textIn, h("select", { class: "field", onchange: (e) => go({ lang: e.target.value }) },
          Object.keys(LANGUAGES).map((x) => h("option", { value: x, selected: x === textLanguage }, languageName(x))))),
        h("label", {}, h("input", { type: "checkbox", checked: Boolean(state.free), onchange: (e) => go({ free: e.target.checked ? "1" : "" }) }), T.freeOnly),
        h("p", { class: "count", role: "status" }, fill(T.found, { n: results.length.toLocaleString(lang) }))),
      bound && unsuitable > 0 && h("p", { class: "near" }, fill(state.all ? T.hiddenShown : T.hidden, { n: unsuitable }) + " ",
        h("button", { class: "link", onclick: () => go({ all: state.all ? "" : "1" }) }, state.all ? T.hideThem : T.showThem)),
      results.length > 1 && letChoose(results.slice(0, CANDIDATES), textLanguage),
      results.length ? [list, more] : h("div", { class: "empty" }, h("h2", {}, T.none), h("a", { class: "btn", href: toolLink({ t: id }) }, T.clearTool)))];
  }

  /* One click: the assistant gets the best few and decides which one suits the project. */
  function letChoose(items, textLanguage) {
    const said = h("p", { class: "said", role: "status" }), n = { n: items.length };
    return h("section", { class: "choose" }, h("div", {}, h("h2", {}, T.letChoose), h("p", {}, fill(T.letChooseHint, n))),
      copyButton("btn", fill(T.letChooseButton, n), () => items, textLanguage, said), said);
  }

  /* Fills a place on the page once the list of tools has arrived. */
  function later(make) {
    const place = h("div", {});
    loadTools().then(() => { const el = make(); if (el) place.replaceWith(el); else place.remove(); });
    return place;
  }

  /* ---------- pages ---------- */
  function home() {
    const all = visible();
    const shown = new Set();   // a project stands on one shelf only
    const front = varied(select({ ready: "1" }).filter((p) => p.title.length < 13), 3, 1);
    return [
      h("section", { class: "hero" },
        h("div", {}, h("h1", { tabindex: "-1" }, T.heroTitle), h("p", {}, T.heroText), searchForm("", {})),
        front.length === 3 && h("ul", { class: "display" }, front.map((p) => h("li", {}, h("a", { href: projectLink(p) }, box(p)))))),
      h("nav", { "aria-label": T.categories }, h("ul", { class: "tiles" }, CATEGORIES.map((c) =>
        h("li", {}, h("a", { class: "tile k-" + c, href: browseLink({ c }) }, h("b", {}, T.cats[c]), Covers.art(c, "tile" + c, "xMaxYMax meet")))))),
      h("section", { class: "shelf parts" }, h("div", { class: "shelf-head" }, h("h2", {}, T.homeToolsTitle), h("a", { href: "#/tools" }, T.seeAll)),
        h("p", {}, T.homeToolsText),
        h("ul", { class: "chips wrapped" }, HOME_TOOLS.map((id) => h("li", {}, h("a", { class: "chip", href: toolLink({ t: id }) }, toolName(id)))))),
      shelf(T.shelfReady, varied(select({ ready: "1" }), 14, 3, shown), browseLink({ ready: "1" })),
      shelf(T.shelfTop, varied([...all].sort(SORT.top), 14, 3, shown), browseLink({ sort: "top" })),
      h("section", { class: "shelf" }, h("h2", { style: "font-size:clamp(1.35rem,2.6vw,1.75rem)" }, T.stepsTitle),
        h("ol", { class: "steps", style: "list-style:none;padding:0;margin-bottom:0" }, T.steps.map(([title, text]) => h("li", {}, h("h3", {}, title), h("p", {}, text))))),
      shelf(T.shelfNew, varied([...all].sort(SORT.new), 14, 3, shown), browseLink({ sort: "new" })),
      h("section", { class: "choose invite" }, h("div", {}, h("h2", {}, T.addTitle), h("p", {}, T.addHome)), h("a", { class: "btn", href: "#/add" }, T.submit)),
    ];
  }

  function browse(state) {
    const results = select(state);
    const go = (change) => { location.hash = browseLink({ ...state, ...change }); };
    const grid = h("ul", { class: "grid" });
    const more = h("div", { class: "more" }, h("button", { class: "btn quiet", onclick: show }, T.more));
    let shown = 0;
    function show() {
      const next = results.slice(shown, shown + PAGE).map(card);
      grid.append(...next);
      if (shown && next[0]) next[0].firstChild.focus({ preventScroll: true });
      shown += next.length;
      more.hidden = shown >= results.length;
    }
    show();
    const chip = (id, label) => h("button", { class: "chip", "aria-pressed": String((state.c || "") === id), onclick: () => go({ c: id }) }, label);
    const option = (value, label, now) => h("option", { value, selected: value === now }, label);
    const sort = state.sort || (state.q ? "match" : "top");
    return [h("div", { class: "browse" },
      h("h1", { tabindex: "-1" }, state.c ? T.cats[state.c] : T.all),
      searchForm(state.q, state),
      state.q && later(() => {
        const found = understand(state.q);
        return found.tool && h("p", { class: "near" }, T.onlyPart + " ", h("a", { href: toolLink({ t: found.tool, for: found.purpose, q: state.q }) }, toolName(found.tool)));
      }),
      h("div", { class: "chips" }, chip("", T.all), CATEGORIES.map((c) => chip(c, T.cats[c]))),
      h("div", { class: "tools" },
        h("label", {}, T.runsOn, h("select", { class: "field", onchange: (e) => go({ os: e.target.value }) },
          option("", T.anyDevice, state.os || ""), Object.keys(DEVICES).map((d) => option(d, device(d), state.os)))),
        h("label", {}, T.sortBy, h("select", { class: "field", onchange: (e) => go({ sort: e.target.value }) },
          state.q && option("match", T.sortMatch, sort), option("top", T.sortTop, sort), option("new", T.sortNew, sort), option("fresh", T.sortFresh, sort))),
        h("label", {}, h("input", { type: "checkbox", checked: Boolean(state.ready), onchange: (e) => go({ ready: e.target.checked ? "1" : "" }) }), T.readyOnly),
        h("p", { class: "count", role: "status" }, fill(T.found, { n: results.length.toLocaleString(lang) }))),
      results.length ? [grid, more] : h("div", { class: "empty" }, h("h2", {}, T.none), h("p", {}, T.noneHint),
        h("a", { class: "btn", href: browseLink({}) }, T.clear)))];
  }

  function project(repo) {
    const p = DATA.projects.find((x) => x.repo.toLowerCase() === repo.toLowerCase());
    if (!p) return [h("div", { class: "empty" }, h("h1", { tabindex: "-1" }, T.gone), h("p", {}), h("a", { class: "btn", href: browseLink({}) }, T.seeAll))];

    const github = "https://github.com/" + p.repo;
    const outside = { target: "_blank", rel: "noopener noreferrer" };
    const forAI = fill(T.prompt, { title: p.title, url: github, what: p.description, license: p.license });
    const said = h("p", { class: "said", role: "status" });
    const details = h("details", {}, h("summary", {}, T.copyWhat), h("pre", {}, forAI));
    async function copy() {
      if (await toClipboard(forAI)) said.textContent = T.copied;
      else {
        details.open = true;
        getSelection().selectAllChildren(details.lastChild);
        said.textContent = T.copyFail;
      }
    }
    const ready = (p.installers || []).map(device);
    const helpers = Object.keys(p.aiCommits || {});
    const fact = (title, text, small) => h("section", {}, h("h2", {}, title), h("p", {}, text), small && h("p", { class: "small" }, small));
    const similar = select({ c: p.category }).filter((x) => x !== p)
      .map((x) => [(x.tags || []).filter((t) => (p.tags || []).includes(t)).length, x]).sort((a, b) => b[0] - a[0]).slice(0, 10).map((x) => x[1]);

    return [
      h("a", { class: "back", href: browseLink({ c: p.category }) }, T.cats[p.category]),
      h("article", { class: "project" }, box(p), h("div", {},
        h("h1", { tabindex: "-1" }, p.title),
        h("p", { class: "by" }, fill(T.by, { owner: p.repo.split("/")[0] })),
        h("p", { class: "lead", lang: p.writtenIn || "en" }, p.description),
        h("div", { class: "actions" },
          h("button", { class: "btn", onclick: copy }, T.copy),
          ready.length > 0 && h("a", { class: "btn quiet", href: github + "/releases/latest", ...outside }, T.download)),
        said,
        h("div", { class: "links" }, details,
          p.homepage && h("a", { href: p.homepage, ...outside }, T.site),
          h("a", { href: github, ...outside }, T.code)),
        h("div", { class: "facts" },
          fact(T.howTitle, ready.length ? fill(T.howReady, { list: listOf(ready) }) : T.howSource),
          fact(T.mayTitle, T.may[p.reuse], fill(T.license, { id: p.license })),
          fact(T.aiTitle, helpers.length ? fill(T.aiSigned, { list: listOf(helpers) }) : p.aiSetup ? T.aiSetup : T.aiDeclared),
          fact(T.careTitle, fill(T.updated, { when: ago(p.updated) }), fill(T.liked, { n: p.stars.toLocaleString(lang) }))),
        h("p", { class: "warn" }, h("b", {}, T.warnTitle), T.warn),
        h("p", { class: "report" }, h("a", { href: "#/report?" + new URLSearchParams({ repo: p.repo }) }, T.report)))),
      later(() => {
        const own = (SITE_TOOLS.projects[p.repo] || []);
        return own.length > 0 && h("section", { class: "shelf" }, h("div", { class: "shelf-head" }, h("h2", {}, T.takeTitle)),
          VISITORS_WRITE && h("p", { class: "hint" }, T.rateHint),
          h("ul", { class: "tool-list two" }, own.map((t) => h("li", { class: "tool-row plain" }, h("div", {},
            h("h3", {}, h("a", { href: toolLink({ t: t.id }) }, toolName(t.id))), toolFacts({ p, t }, lang), toolButtons({ p, t }, lang))))));
      }),
      comments(p),
      shelf(T.similar, similar, browseLink({ c: p.category })),
    ];
  }

  /* ---------- add your project, report a problem ---------- */
  /* Both end on GitHub with everything filled in: the site itself has no server.
     The words before the colons are read by scripts/answer.py. */
  const outsideLink = { target: "_blank", rel: "noopener noreferrer" };
  function issueLink(title, lines) {
    const body = Object.entries({ ...lines, Language: lang }).map(([key, value]) => `${key}: ${value}`).join("\n");
    return `https://github.com/${DATA.home}/issues/new?` + new URLSearchParams({ title, body });
  }
  function sendButton(make) {
    if (!DATA.home) return [h("button", { class: "btn", disabled: true }, T.send), h("p", { class: "hint" }, T.notYet)];
    const link = h("a", { class: "btn", ...outsideLink, onclick: () => { link.href = make(); } }, T.send);
    link.href = make();
    return [link, h("p", { class: "hint" }, T.sendHint)];
  }
  const choice = (name, value, label, checked, onchange) => h("label", { class: "choice" }, h("input", { type: "radio", name, value, checked, onchange }), label);

  function readRepo(text) {
    const m = text.trim().match(/^(?:(?:https?:\/\/)?(?:www\.)?github\.com\/)?([A-Za-z0-9][A-Za-z0-9-]{0,38})\/([A-Za-z0-9._-]{1,100})(?:[/?#].*)?$/);
    const name = m && m[2].replace(/\.git$/, "");
    return m && !/^\.{0,2}$/.test(name) ? m[1] + "/" + name : "";
  }

  function addPage(state) {
    const input = h("input", { type: "text", value: state.repo || "", placeholder: "https://github.com/…", "aria-label": T.addLead, autocomplete: "off", spellcheck: "false", inputmode: "url", enterkeyhint: "go" });
    const result = h("div", { class: "result", "aria-live": "polite" });
    const say = (text) => result.replaceChildren(h("p", { class: "said" }, text));
    const form = h("form", { class: "search", onsubmit: (e) => {
      e.preventDefault();
      const repo = readRepo(input.value);
      if (!repo) return say(T.addNotLink);
      const address = "#/add?" + new URLSearchParams({ repo });
      if (location.hash === address) check(repo); else location.hash = address;
    } }, input, h("button", { class: "btn" }, T.addCheck));

    async function check(repo) {
      say(T.addChecking);
      const listed = (name) => DATA.projects.find((x) => x.repo.toLowerCase() === name.toLowerCase());
      const known = listed(repo);
      if (known) return onShelf(known);
      let answer, facts;
      try {
        answer = await fetch("https://api.github.com/repos/" + repo, { headers: { Accept: "application/vnd.github+json" } });
        if (answer.status === 404) return say(T.addNotFound);
        if (!answer.ok) return say(T.addBusy);
        facts = await answer.json();
      } catch (e) { return say(T.addBusy); }
      const renamed = listed(facts.full_name);
      if (renamed) onShelf(renamed); else judge(facts);
    }
    function onShelf(p) {
      result.replaceChildren(h("p", { class: "said" }, T.addAlready), h("ul", { class: "grid one" }, card(p)));
    }
    function judge(facts) {
      const day = (text) => Date.parse(text.slice(0, 10)), today = Date.now(), DAY = 864e5;
      const licence = (facts.license || {}).spdx_id || "";
      const old = today - day(facts.created_at) >= RULES.minAgeDays * DAY;
      const appears = new Date(day(facts.created_at) + RULES.minAgeDays * DAY).toLocaleDateString(lang, { day: "numeric", month: "long", year: "numeric" });
      const line = (good, text, soft) => ({ good, soft, text });
      const lines = [
        RULES.licences.includes(licence) ? line(true, fill(T.okLicence, { id: licence })) : line(false, T.noLicence),
        (facts.description || "").trim().length >= 20 ? line(true, T.okDescription) : line(false, T.noDescription),
        today - day(facts.pushed_at) <= RULES.maxIdleDays * DAY ? line(true, T.okFresh) : line(false, fill(T.noFresh, { n: RULES.maxIdleDays })),
        old ? line(true, fill(T.okAge, { n: RULES.minAgeDays })) : line(true, fill(T.noAge, { n: RULES.minAgeDays, date: appears }), true),
        (facts.archived || facts.fork || facts.is_template) && line(false, T.noOriginal),
      ].filter(Boolean);
      const allowed = lines.every((x) => x.good);
      let mine = true;
      const shelf = h("select", { class: "field" }, h("option", { value: "" }, T.addShelfAuto), CATEGORIES.map((c) => h("option", { value: c }, T.cats[c])));
      const shelfRow = h("label", { class: "row-label" }, T.addShelf, shelf), notMine = h("p", { class: "hint", hidden: true }, T.addNotMineHint);
      const pick = (value) => () => { mine = value; shelfRow.hidden = !mine; notMine.hidden = mine; };
      result.replaceChildren(h("h2", {}, facts.name), h("p", { class: "lead", dir: "auto" }, facts.description || ""),
        h("ul", { class: "checks" }, lines.map((x) => h("li", { class: x.soft ? "soon" : x.good ? "good" : "bad" }, x.text))),
        ...(allowed ? [
          h("fieldset", {}, h("legend", {}, T.addMineQ), choice("mine", "yes", T.addMine, true, pick(true)), choice("mine", "no", T.addNotMine, false, pick(false)), notMine),
          shelfRow,
          ...sendButton(() => issueLink("Add: " + facts.full_name, { Project: "https://github.com/" + facts.full_name, Mine: mine ? "yes" : "no", ...(mine && shelf.value ? { Shelf: shelf.value } : {}) })),
        ] : [h("p", { class: "said" }, T.addFix)]));
    }
    if (state.repo) { const repo = readRepo(state.repo); if (repo) check(repo); else say(T.addNotLink); }
    return [h("div", { class: "browse form-page" }, h("h1", { tabindex: "-1" }, T.submit), h("p", { class: "lead" }, T.addLead), form, result)];
  }

  function reportPage(state) {
    const repo = readRepo(state.repo || ""), p = DATA.projects.find((x) => x.repo.toLowerCase() === repo.toLowerCase());
    if (!p) return project(repo);
    let reason = "danger";
    const reasons = { danger: T.rDanger, content: T.rContent, broken: T.rBroken, mine: T.rMine };
    return [h("div", { class: "browse form-page" }, h("a", { class: "back", href: projectLink(p) }, p.title),
      h("h1", { tabindex: "-1" }, fill(T.reportTitle, { title: p.title })),
      h("fieldset", {}, h("legend", { class: "hidden" }, T.report), Object.entries(reasons).map(([id, text]) => choice("reason", id, text, id === reason, () => { reason = id; }))),
      h("p", { class: "lead" }, T.reportHint),
      sendButton(() => issueLink("Report: " + p.repo, { Project: "https://github.com/" + p.repo, Reason: reason })))];
  }

  /* ---------- frame ---------- */
  function frame() {
    document.documentElement.lang = lang;
    $("skip").textContent = T.skip;
    const logo = h("a", { class: "logo", href: "#/" }, h("img", { src: "icon.svg", alt: "", width: 30, height: 30 }), NAME);
    const here = (test) => test ? "page" : undefined, onTools = location.hash.startsWith("#/tools");
    $("top").replaceChildren(logo, h("nav", { class: "menu" },
      h("a", { href: "#/browse", "aria-current": here(location.hash.startsWith("#/browse")) }, T.programs),
      h("a", { href: "#/tools", "aria-current": here(onTools) }, T.toolsMenu)),
    h("div", { style: "display:flex;gap:12px;align-items:center" },
      h("a", { class: "btn quiet small wide-only", href: "#/add" }, T.submit),
      h("select", { class: "field", "aria-label": T.language, onchange: (e) => setLanguage(e.target.value, true) },
        Object.entries(LANGUAGES).map(([id, label]) => h("option", { value: id, lang: id, selected: id === lang }, label)))));
    const date = DATA.updated ? new Date(DATA.updated).toLocaleDateString(lang, { day: "numeric", month: "long", year: "numeric" }) : "";
    $("foot").replaceChildren(h("p", {}, fill(T.footer, { date })), h("p", {}, T.privacy),
      h("p", { class: "foot-links" }, h("a", { href: "#/add" }, T.submit),
        DATA.home && h("a", { href: "https://github.com/" + DATA.home, target: "_blank", rel: "noopener noreferrer" }, T.siteCode)));
  }

  let lastAddress = null;
  function render() {
    const [address, query] = location.hash.replace(/^#/, "").split("?");
    const state = Object.fromEntries(new URLSearchParams(query || ""));
    if (!CATEGORIES.includes(state.c)) delete state.c;
    if (!(state.os in DEVICES)) delete state.os;
    if (!(state.sort in SORT) && state.sort !== "match") delete state.sort;

    let page;
    if (address.startsWith("/p/")) page = project(decodeURIComponent(address.slice(3)));
    else if (address === "/browse") page = browse(state);
    else if (address === "/tools") {
      if (!byTool) { loadTools().then(render); return; }
      page = toolsPage(state);
    }
    else if (address === "/add") page = addPage(state);
    else if (address === "/report") page = reportPage(state);
    else if (address === "" || address === "/") page = home();
    else return;                              // "#main" and similar jumps inside the page
    frame();
    $("main").replaceChildren(...page.filter(Boolean));

    const chips = $("main").querySelector(".chips"), chosen = chips && chips.querySelector('[aria-pressed="true"]');
    if (chosen) chips.scrollLeft = chosen.offsetLeft - chips.offsetLeft - (chips.clientWidth - chosen.offsetWidth) / 2;

    const heading = $("main").querySelector("h1");
    document.title = address.length > 1 && heading ? heading.textContent + " · " + NAME : NAME + " · " + T.heroTitle;
    const place = address + (state.t || "");
    if (lastAddress !== null && lastAddress !== place) {
      scrollTo(0, 0);
      if (heading) heading.focus({ preventScroll: true });
    }
    lastAddress = place;
  }

  /* ---------- languages ---------- */
  async function setLanguage(id, remember) {
    if (!window.I18N[id]) try { await loadScript("", `i18n/${id}.js`); } catch (e) { id = "en"; }
    lang = id;
    T = { ...window.I18N.en, ...window.I18N[id] };
    if (remember) try { localStorage.setItem("language", id); } catch (e) { /* private window */ }
    render();
    readPicked();
    showPicked();
  }
  function preferred() {
    let saved = null;
    try { saved = localStorage.getItem("language"); } catch (e) { /* private window */ }
    return [saved, ...(navigator.languages || [])].map((x) => (x || "").slice(0, 2).toLowerCase()).find((x) => x in LANGUAGES) || "en";
  }

  addEventListener("hashchange", render);
  setLanguage(preferred());
})();
