/* Minds: CoA Mind (CoA Bots 3.4), bots that answer players with the player's own language model (Ollama).
 * The page connects and configures only: the player installs Ollama and his models. Private page (never in the
 * public copy). Server side: webapp/minds.py, GET /api/minds and POST /api/minds/{test,settings,reload,forget}. */
const MINDS_WORDS = {
  en: {
    intro: "Bots that answer the players who talk to them, with a language model you run yourself in Ollama. "
      + "Install Ollama and a model on this machine or another one of your network; this page only connects and configures.",
    connection: "Connection", address: "Ollama address", test: "Test", testing: "Testing…",
    model: "Model", pickModel: "Test the address to list your models", noModel: "— none: nothing is called —",
    advice: "Pick the model for your graphics card's memory (the game uses it too), then ollama pull <model> where Ollama runs:",
    tiers: [["8-12 GB", "gemma3n:e4b", "3.4 GB loaded, the default"], ["16 GB or more", "gemma3:12b", "7.5 GB loaded"],
            ["Light", "gemma3:4b", "2.7 GB loaded: a 6 GB card or a weaker PC"]],
    notInstalled: m => m + " is not in this Ollama: the usual lines answer alone. ollama pull " + m,
    found: (n, ms) => n + " model" + (n === 1 ? "" : "s") + " found (" + ms + " ms)", noModels: "Ollama answers, but has no model yet: ollama pull <model>",
    notLocal: "This address is not this machine: what the players say to the bots goes to it over your network.",
    settings: "Settings", save: "Save", saving: "Saving…", saved: "Saved in playerbots.conf.",
    savedRealm: "Saved in playerbots.conf and in the realm's settings, which the launcher applies at every start.",
    applyNow: "Apply now (.coamind reload)", applied: "Applied by the world.",
    whenApplied: "Taken at the next start of the world, or at once with Apply now.",
    noConsole: "The world console is turned off in dashboard.json: settings are taken at the next start.",
    stopped: "The world is stopped: settings are taken when it starts.",
    noFile: "No playerbots.conf found for this realm.",
    state: "Now", stateEmpty: "Nothing to show yet: CoA Mind is off, the world is stopped, or CoA Bots is older than 3.4.",
    reachable: "Ollama answers", unreachable: "Ollama does not answer", answers: "Answers", p50: "Typical answer", p95: "Slow answers (95%)",
    queued: "Waiting now", refused: "Turned away", fallback: "Usual lines instead", talks: "Talks now", memories: "Memories",
    causes: { timeout: "too slow", http: "Ollama error", filter: "filtered", queue: "queue full" },
    log: "Last conversations", logOff: "Conversations are not shown (Show the conversations here: off).",
    memory: "What the bots remember", memoryHelp: d => "Read only. A memory is forgotten after " + d + " days without meeting. "
      + "Players can also ask a bot to forget them in game (.mind forget, or whisper “forget me”).",
    player: "Player", bot: "Bot", met: "Met", last: "Last time", summary: "What it knows",
    refresh: "Refresh", refreshed: t => "updated at " + t,
    unchanged: "Nothing changed.", seenOnly: "crossed paths, never talked", bankOnly: "the usual lines answer alone until Ollama answers again",
    events: { dungeon: "dungeon together", rez: "resurrected", duel_won: "duel won", duel_lost: "duel lost", order: "order" },
    filter: "Player name", show: "Show", all: "All", more: "More", noMemory: "No memory yet.",
    noTable: "No memory table yet: it comes with CoA Bots 3.4.", memoryError: "The memory could not be read:",
    forget: "Erase", forgetAll: "Erase all this player's memories",
    confirmOne: (b, p) => "Erase what " + b + " remembers of " + p + "?", confirmAll: p => "Erase what every bot remembers of " + p + "?",
    on: "on", off: "off", ms: " ms",
  },
  fr: {
    intro: "Des bots qui répondent aux joueurs qui leur parlent, avec un modèle de langage que tu fais tourner toi-même dans Ollama. "
      + "Installe Ollama et un modèle sur cette machine ou une autre de ton réseau ; cette page ne fait que la connexion et les réglages.",
    connection: "Connexion", address: "Adresse d’Ollama", test: "Tester", testing: "Test…",
    model: "Modèle", pickModel: "Teste l’adresse pour lister tes modèles", noModel: "— aucun : rien n’est appelé —",
    advice: "Choisis le modèle selon la mémoire de ta carte graphique (le jeu s’en sert aussi), puis ollama pull <modèle> là où tourne Ollama :",
    tiers: [["8-12 Go", "gemma3n:e4b", "3,4 Go chargé, par défaut"], ["16 Go et plus", "gemma3:12b", "7,5 Go chargé"],
            ["Léger", "gemma3:4b", "2,7 Go chargé : carte de 6 Go ou PC plus faible"]],
    notInstalled: m => m + " n’est pas dans cet Ollama : les phrases habituelles répondent seules. ollama pull " + m,
    found: (n, ms) => n + " modèle" + (n === 1 ? "" : "s") + " trouvé" + (n === 1 ? "" : "s") + " (" + ms + " ms)", noModels: "Ollama répond mais n’a encore aucun modèle : ollama pull <modèle>",
    notLocal: "Cette adresse n’est pas cette machine : ce que les joueurs disent aux bots y part par ton réseau.",
    settings: "Réglages", save: "Enregistrer", saving: "Enregistrement…", saved: "Enregistré dans playerbots.conf.",
    savedRealm: "Enregistré dans playerbots.conf et dans les réglages du royaume, que le launcher applique à chaque démarrage.",
    applyNow: "Appliquer maintenant (.coamind reload)", applied: "Appliqué par le monde.",
    whenApplied: "Pris au prochain démarrage du monde, ou tout de suite avec Appliquer maintenant.",
    noConsole: "La console du monde est coupée dans dashboard.json : les réglages sont pris au prochain démarrage.",
    stopped: "Le monde est arrêté : les réglages seront pris à son démarrage.",
    noFile: "Aucun playerbots.conf trouvé pour ce royaume.",
    state: "En ce moment", stateEmpty: "Rien à montrer pour l’instant : CoA Mind est coupé, le monde est arrêté, ou CoA Bots est plus ancien que la 3.4.",
    reachable: "Ollama répond", unreachable: "Ollama ne répond pas", answers: "Réponses", p50: "Réponse typique", p95: "Réponses lentes (95 %)",
    queued: "En attente", refused: "Refusées", fallback: "Phrases habituelles à la place", talks: "Conversations", memories: "Souvenirs",
    causes: { timeout: "trop lent", http: "erreur d’Ollama", filter: "filtrée", queue: "file pleine" },
    log: "Dernières conversations", logOff: "Les conversations ne sont pas affichées (Montrer les conversations ici : non).",
    memory: "Ce dont les bots se souviennent", memoryHelp: d => "Lecture seule. Un souvenir est oublié après " + d + " jours sans se croiser. "
      + "Un joueur peut aussi demander à un bot de l’oublier en jeu (.mind forget, ou chuchoter « oublie-moi »).",
    player: "Joueur", bot: "Bot", met: "Rencontres", last: "Dernière fois", summary: "Ce qu’il sait",
    refresh: "Actualiser", refreshed: t => "mis à jour à " + t,
    unchanged: "Rien n’a changé.", seenOnly: "croisé, jamais parlé", bankOnly: "les phrases habituelles répondent seules jusqu’à ce qu’Ollama réponde",
    events: { dungeon: "donjon ensemble", rez: "ressuscité", duel_won: "duel gagné", duel_lost: "duel perdu", order: "commande" },
    filter: "Nom du joueur", show: "Afficher", all: "Tous", more: "Plus", noMemory: "Aucun souvenir pour l’instant.",
    noTable: "Pas encore de table de souvenirs : elle arrive avec CoA Bots 3.4.", memoryError: "Lecture des souvenirs impossible :",
    forget: "Effacer", forgetAll: "Effacer tous les souvenirs de ce joueur",
    confirmOne: (b, p) => "Effacer ce dont " + b + " se souvient de " + p + " ?", confirmAll: p => "Effacer ce dont tous les bots se souviennent de " + p + " ?",
    on: "oui", off: "non", ms: " ms",
  },
};
// The settings' own labels stay in English in the file (webapp/minds.py); the French page has its own.
const MINDS_LABELS_FR = {
  "AiPlayerbot.CoaMind.Enable": "CoA Mind activé", "AiPlayerbot.CoaMind.TimeoutMs": "Attente la plus longue (ms)",
  "AiPlayerbot.CoaMind.Workers": "Réponses écrites en même temps", "AiPlayerbot.CoaMind.QueueMax": "Questions en attente au plus",
  "AiPlayerbot.CoaMind.MaxTurns": "Échanges gardés dans une conversation", "AiPlayerbot.CoaMind.EndMinutes": "Fin d’une conversation après (minutes de silence)",
  "AiPlayerbot.CoaMind.MemoryDays": "Souvenirs gardés (jours)", "AiPlayerbot.CoaMind.Temperature": "Température",
  "AiPlayerbot.CoaMind.NumPredict": "Réponse la plus longue (tokens)", "AiPlayerbot.CoaMind.NumCtx": "Contexte du modèle (tokens)",
  "AiPlayerbot.CoaMind.LogConversations": "Montrer les conversations ici",
  "AiPlayerbot.CoaMind.KeepAliveMinutes": "Libérer la carte graphique après (minutes sans conversation)",  "AiPlayerbot.CoaMind.AltChatter": "Mes alts papotent en groupe de temps en temps",
  "AiPlayerbot.CoaMind.AltChatterMinMinutes": "Papotage des alts : attente la plus courte (minutes)",
  "AiPlayerbot.CoaMind.AltChatterMaxMinutes": "Papotage des alts : attente la plus longue (minutes)",
  "AiPlayerbot.CoaMind.Guild": "Les bots de ma guilde me répondent en /g", "AiPlayerbot.CoaMind.IncludeAlts": "Mes alts parlent avec IA MIND+", "AiPlayerbot.CoaMind.AltPersonality": "Mes alts ont une personnalité",
  "AiPlayerbot.CoaMind.RaidRepliesMax": "Bots qui répondent à une ligne à tout le raid, au plus",
  "AiPlayerbot.CoaMind.RaidRepliesMin": "Bots qui répondent à une ligne à tout le raid, à coup sûr",
};
let MINDS = null, MINDS_MODELS = null, MINDS_TEST = null, MINDS_NOTE = null, MINDS_PLAYER = "", MINDS_OFFSET = 0, mindsTimer = null;

function mindsWords() { return MINDS_WORDS[lang] || MINDS_WORDS.en; }
async function mindsPost(action, body) {
  try {
    const answer = await fetch("/api/minds/" + action, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
    return Object.assign({ status: answer.status }, await answer.json());
  } catch (error) {
    return { status: 0, error: String(error) };
  }
}
async function loadMinds() {
  const query = "?offset=" + MINDS_OFFSET + (MINDS_PLAYER ? "&player=" + encodeURIComponent(MINDS_PLAYER) : "");
  MINDS = await getJson("/api/minds" + query).catch(error => ({ error: String(error) }));
  MINDS_FRESH = MINDS && !MINDS.error ? new Date() : null;
  renderMinds();
}
function mindsSetting(key) { return ((MINDS && MINDS.settings) || []).find(s => s.key === key) || {}; }

function mindsField(s, w) {
  const label = esc((lang === "fr" && MINDS_LABELS_FR[s.key]) || s.label);
  const help = s.help ? '<span class="meta">' + esc(s.help) + "</span>" : "";
  let input;
  if (s.kind === "bool") {
    input = '<select data-mind="' + esc(s.key) + '"><option value="1"' + (s.value === "1" ? " selected" : "") + ">" + esc(w.on)
      + '</option><option value="0"' + (s.value !== "1" ? " selected" : "") + ">" + esc(w.off) + "</option></select>";
  } else {
    const range = s.min != null ? ' min="' + s.min + '" max="' + s.max + '"' : "";
    input = '<input data-mind="' + esc(s.key) + '" type="number"' + range + (s.kind === "float" ? ' step="0.1"' : "")
      + ' value="' + esc(s.value) + '">' + (s.min != null ? ' <span class="meta">' + s.min + " – " + s.max + "</span>" : "");
  }
  return '<label class="mind-field"><b>' + label + "</b>" + input + help + "</label>";
}

function renderMinds() {
  const host = document.getElementById("mindsPage");
  if (!host) return;
  if (typeof LEGENDS_OPEN !== "undefined" && LEGENDS_OPEN) { renderLegends(); return; }   // IA Legends, static/legends.js
  const w = mindsWords();
  // IA Legends (static/legends.js): its button heads the page, even when the rest cannot be read
  const legends = typeof legendsWords === "function"
    ? '<div class="mind-row"><button class="btn" type="button" id="legendsOpen">' + esc(legendsWords().open) + "</button></div>" : "";
  if (!MINDS || MINDS.error) {
    host.innerHTML = legends + '<section class="card"><p class="empty">' + esc((MINDS && MINDS.error) || "…") + "</p></section>";
    return;
  }
  const url = mindsSetting("AiPlayerbot.CoaMind.Url").value || "";
  const model = mindsSetting("AiPlayerbot.CoaMind.Model").value || "";
  // "name" is found as "name:latest" (the module does the same): the option keeps the name the file has, so a Save
  // does not rewrite it, and a model that is not installed stays chosen, with a warning, instead of falling to "none".
  const same = m => m === model || m === model + ":latest";
  const listed = MINDS_MODELS || [];
  const missing = model && MINDS_MODELS && !listed.some(same);
  const models = (model && !listed.some(same) ? [model] : []).concat(listed);
  const test = MINDS_TEST;
  const testLine = !test ? "" : test.ok
    ? '<p class="meta ok">' + esc(test.models.length ? w.found(test.models.length, test.ms) : w.noModels) + "</p>"
      + (test.local ? "" : '<p class="warn">' + esc(w.notLocal) + "</p>")
    : '<p class="warn">' + esc(test.error || "") + "</p>";
  const others = (MINDS.settings || []).filter(s => !/\.(Url|Model|KeepAliveMinutes)$/.test(s.key));
  const keepAlive = (MINDS.settings || []).filter(s => /\.KeepAliveMinutes$/.test(s.key));
  const when = !MINDS.console ? w.noConsole : !MINDS.running ? w.stopped : w.whenApplied;
  const connection = '<section class="card"><h2>' + esc(w.connection) + '</h2><p class="meta">' + esc(w.intro) + "</p>"
    + '<div class="mind-row"><label class="mind-field"><b>' + esc(w.address) + '</b><input id="mindUrl" type="text" spellcheck="false" value="'
    + esc(url) + '" placeholder="http://127.0.0.1:11434"></label><button class="btn" type="button" id="mindTest">' + esc(w.test) + "</button></div>"
    + testLine
    + '<label class="mind-field"><b>' + esc(w.model) + '</b><select id="mindModel"><option value="">' + esc(w.noModel) + "</option>"
    + models.map(m => '<option value="' + esc(same(m) ? model : m) + '"' + (same(m) ? " selected" : "") + ">" + esc(m) + "</option>").join("")
    + "</select>" + (MINDS_MODELS ? "" : '<span class="meta">' + esc(w.pickModel) + "</span>") + "</label>"
    + (missing ? '<p class="warn">' + esc(w.notInstalled(model)) + "</p>" : "")
    + '<p class="meta">' + esc(w.advice) + '</p><div class="mind-row mind-tiers">'
    + w.tiers.map(t => '<button class="btn small' + (same(t[1]) ? " active" : "") + '" type="button" data-mind-tier="' + esc(t[1]) + '" title="'
      + esc(t[2]) + '"><b>' + esc(t[0]) + "</b> " + esc(t[1]) + "</button>").join("") + "</div>"
    + (keepAlive.length ? '<div class="mind-grid">' + keepAlive.map(s => mindsField(s, w)).join("") + "</div>" : "") + "</section>";
  const settings = '<section class="card"><h2>' + esc(w.settings) + "</h2>"
    + (MINDS.file ? "" : '<p class="warn">' + esc(w.noFile) + "</p>")
    + '<div class="mind-grid">' + others.map(s => mindsField(s, w)).join("") + "</div>"
    + '<p class="meta">' + esc(when) + "</p>"
    + '<div class="mind-row"><button class="btn" type="button" id="mindSave"' + (MINDS.file ? "" : " disabled") + ">" + esc(w.save) + "</button>"
    + (MINDS.console && MINDS.running ? '<button class="btn small" type="button" id="mindReload">' + esc(w.applyNow) + "</button>" : "")
    + '<span class="meta" id="mindNote">' + esc(MINDS_NOTE || "") + "</span></div></section>";
  host.innerHTML = legends + connection + settings + '<div id="mindAlts"></div>'
    + '<div class="mind-row"><button class="btn small" type="button" id="mindRefresh">' + esc(w.refresh) + "</button>"
    + '<span class="meta" id="mindFresh">' + esc(mindsFreshText(w)) + "</span></div>"
    + '<div id="mindState">' + mindsState(w) + '</div><div id="mindMemory">' + mindsMemory(w) + "</div>";
  if (typeof renderAlts === "function") { if (ALTS) renderAlts(); else loadAlts(); }   // static/alts.js
}

let MINDS_FRESH = null;   // when the state and the memory were last read
function mindsFreshText(w) {
  return MINDS_FRESH ? w.refreshed(MINDS_FRESH.toLocaleTimeString()) : "";
}

// The state card (with the conversations' journal) and the memory card, read again: every 15 s and with the Refresh
// button. The settings are left as they are (what is being typed stays); the memory card waits for the next round
// while its filter has the focus, and keeps its page ("More": the same offset, the same player).
async function refreshMinds(force) {
  if (!MINDS || MINDS.error || PAGE !== "minds") return;
  const fresh = await getJson("/api/minds?offset=" + MINDS_OFFSET + (MINDS_PLAYER ? "&player=" + encodeURIComponent(MINDS_PLAYER) : "")).catch(() => null);
  const state = document.getElementById("mindState"), memory = document.getElementById("mindMemory");
  if (!fresh || fresh.error || !state || PAGE !== "minds") return;
  const w = mindsWords();
  MINDS.status = fresh.status;
  state.innerHTML = mindsState(w);
  const typing = document.activeElement && document.activeElement.id === "mindPlayer";
  if (memory && fresh.memory && (force || !typing)) {
    MINDS.memory = fresh.memory;
    MINDS.console = fresh.console;
    MINDS.running = fresh.running;
    memory.innerHTML = mindsMemory(w);
  }
  MINDS_FRESH = new Date();
  const note = document.getElementById("mindFresh");
  if (note) note.textContent = mindsFreshText(w);
}

function mindsState(w) {
  const s = MINDS.status;
  if (!s) return '<section class="card"><h2>' + esc(w.state) + '</h2><p class="empty">' + esc(w.stateEmpty) + "</p></section>";
  const fb = s.fallback || {};
  // counts only (the server keeps the numbers); the filter's detail by list, when the module gives it
  const filters = s.filters || {};
  const filterText = Object.keys(filters).filter(k => filters[k]).map(k => k + " " + num(filters[k])).join(", ");
  const fbText = Object.keys(fb).filter(k => typeof fb[k] === "number" && fb[k])
    .map(k => (w.causes[k] || k) + " " + num(fb[k]) + (k === "filter" && filterText ? " : " + filterText : "")).join(" · ");
  const fbTotal = Object.values(fb).reduce((a, b) => a + (typeof b === "number" ? b : 0), 0);
  const tiles = [
    [s.reachable ? w.reachable : w.unreachable, s.pingMs != null ? num(s.pingMs) + w.ms : "–",
      s.reachable ? s.model || "" : (s.lastError ? s.lastError + " · " : "") + w.bankOnly],
    [w.answers, num(s.answers || 0), ""], [w.p50, s.p50 != null ? num(s.p50) + w.ms : "–", ""], [w.p95, s.p95 != null ? num(s.p95) + w.ms : "–", ""],
    [w.queued, num(s.queued || 0), w.refused + " " + num(s.refused || 0)], [w.fallback, num(fbTotal), fbText],
    [w.talks, num(s.talks || 0), ""], [w.memories, num(s.memories || 0), ""],
  ];
  const log = mindsSetting("AiPlayerbot.CoaMind.LogConversations").value === "1"
    ? (s.log || []).slice().reverse().map(l => '<li><span class="meta">' + esc(ago(l.at)) + "</span> <b>" + esc(l.player) + "</b> " + esc(l.line)
      + '<br><span class="meta">→ ' + esc(l.bot) + "</span> " + esc(l.say) + "</li>").join("")
    : "";
  return '<section class="card"><h2>' + esc(w.state) + ' <span class="sub ' + (s.reachable ? "ok" : "bad") + '">' + esc(s.model || "") + "</span></h2>"
    + '<div class="figures mind-figures">' + tiles.map(t => '<div class="figure"><div class="label">' + esc(t[0]) + '</div><div class="value">'
      + esc(t[1]) + '</div><div class="foot">' + esc(t[2] || "") + "</div></div>").join("") + "</div>"
    + "<h3>" + esc(w.log) + "</h3>" + (log ? '<ul class="events mind-log">' + log + "</ul>" : '<p class="meta">' + esc(w.logOff) + "</p>") + "</section>";
}

function mindsMemory(w) {
  const m = MINDS.memory || { rows: [] };
  const days = m.days || mindsSetting("AiPlayerbot.CoaMind.MemoryDays").value || 30;
  const canErase = MINDS.console && MINDS.running;
  const rows = (m.rows || []).map(r => "<tr><td><b>" + esc(r.player) + "</b></td><td>" + esc(r.bot) + '</td><td class="r">' + num(r.met)
    + '</td><td class="nowrap">' + esc(ago(r.last)) + "</td><td>" + (r.met ? esc(r.summary) : '<span class="meta">' + esc(w.seenOnly) + "</span>")
    + (r.facts.length ? '<br><span class="meta">' + r.facts.map(esc).join(" · ") + "</span>" : "")
    + ((r.events || []).length ? '<br><span class="meta mind-events">' + r.events.map(e => esc((w.events[e.kind] || e.kind) + (e.detail ? " " + e.detail : ""))).join(" · ") + "</span>" : "")
    + "</td><td>" + (canErase ? '<button class="btn small" type="button" data-mind-forget="' + esc(r.player) + '" data-mind-bot="' + esc(r.bot) + '">' + esc(w.forget) + "</button>" : "")
    + "</td></tr>").join("");
  const empty = m.missing ? w.noTable : m.error ? w.memoryError + " " + m.error : w.noMemory;
  return '<section class="card"><h2>' + esc(w.memory) + '</h2><p class="meta">' + esc(w.memoryHelp(days)) + "</p>"
    + '<form class="mind-row" id="mindFilter"><input id="mindPlayer" type="text" placeholder="' + esc(w.filter) + '" value="' + esc(MINDS_PLAYER) + '">'
    + '<button class="btn small" type="submit">' + esc(w.show) + "</button>"
    + (MINDS_PLAYER ? '<button class="btn small" type="button" id="mindAll">' + esc(w.all) + "</button>" : "")
    + (MINDS_PLAYER && canErase && (m.rows || []).length ? '<button class="btn small" type="button" data-mind-forget="' + esc(MINDS_PLAYER) + '">' + esc(w.forgetAll) + "</button>" : "")
    + "</form>"
    + (rows ? '<table class="mind-memory"><thead><tr><th>' + esc(w.player) + "</th><th>" + esc(w.bot) + '</th><th class="r">' + esc(w.met) + "</th><th>" + esc(w.last)
      + "</th><th>" + esc(w.summary) + "</th><th></th></tr></thead><tbody>" + rows + "</tbody></table>" : '<p class="empty">' + esc(empty) + "</p>")
    + (m.more ? '<button class="btn small" type="button" id="mindMore">' + esc(w.more) + "</button>" : "") + "</section>";
}

function mindsNote(text) {
  MINDS_NOTE = text;
  const node = document.getElementById("mindNote");
  if (node) node.textContent = text;
}

document.addEventListener("click", async event => {
  if (PAGE !== "minds") return;
  const w = mindsWords();
  const target = event.target;
  if (target.id === "mindTest") {
    target.disabled = true;
    target.textContent = w.testing;
    MINDS_TEST = await mindsPost("test", { url: document.getElementById("mindUrl").value });
    if (MINDS_TEST.ok) MINDS_MODELS = MINDS_TEST.models;
    renderMinds();
  } else if (target.id === "mindSave") {
    const changes = {};
    const edited = (key, value) => { if (String(value).trim() !== String(mindsSetting(key).value ?? "")) changes[key] = value; };
    for (const node of document.querySelectorAll("[data-mind]")) edited(node.dataset.mind, node.value);
    edited("AiPlayerbot.CoaMind.Url", document.getElementById("mindUrl").value);
    edited("AiPlayerbot.CoaMind.Model", document.getElementById("mindModel").value);
    if (!Object.keys(changes).length) { mindsNote(w.unchanged); return; }
    target.disabled = true;
    mindsNote(w.saving);
    const result = await mindsPost("settings", { changes });
    await loadMinds();
    mindsNote(result.errors ? Object.entries(result.errors).map(([k, v]) => k.replace("AiPlayerbot.CoaMind.", "") + ": " + v).join(" · ")
      : result.error || (MINDS.launcher ? w.savedRealm : w.saved));
  } else if (target.closest("[data-mind-tier]")) {
    // a tier only chooses the model in the list: Save writes it, like any other change
    const model = target.closest("[data-mind-tier]").dataset.mindTier, select = document.getElementById("mindModel");
    const known = [...select.options].find(o => o.value === model || o.textContent === model || o.textContent === model + ":latest");
    if (known) select.value = known.value;
    else { select.add(new Option(model, model)); select.value = model; }
    for (const node of document.querySelectorAll("[data-mind-tier]")) node.classList.toggle("active", node.dataset.mindTier === model);
  } else if (target.id === "mindReload") {
    target.disabled = true;
    const result = await mindsPost("reload");
    mindsNote(result.error || result.answer || w.applied);
    target.disabled = false;
  } else if (target.dataset.mindForget) {
    const player = target.dataset.mindForget, bot = target.dataset.mindBot || "";
    if (!window.confirm(bot ? w.confirmOne(bot, player) : w.confirmAll(player))) return;
    target.disabled = true;
    const result = await mindsPost("forget", { player, bot });
    await loadMinds();
    mindsNote(result.error || result.answer || "");
  } else if (target.id === "mindAll") {
    MINDS_PLAYER = "";
    MINDS_OFFSET = 0;
    loadMinds();
  } else if (target.id === "mindRefresh") {
    target.disabled = true;
    await refreshMinds(true);
    target.disabled = false;
  } else if (target.id === "mindMore") {
    MINDS_OFFSET += 50;
    loadMinds();
  }
});
document.addEventListener("submit", event => {
  if (event.target.id !== "mindFilter") return;
  event.preventDefault();
  MINDS_PLAYER = document.getElementById("mindPlayer").value.trim();
  MINDS_OFFSET = 0;
  loadMinds();
});
// The state while the page is shown: every 15 s (the module writes mind.json every 10 s while it is watched).
function showMindsPage(page) {
  clearInterval(mindsTimer);
  if (page !== "minds") {
    if (typeof LEGENDS_OPEN !== "undefined") LEGENDS_OPEN = false;   // IA Legends stays open through a language change
    return;
  }
  MINDS_NOTE = null;
  if (typeof ALTS !== "undefined") ALTS = null;   // the alts' card reads its table again
  loadMinds();
  mindsTimer = setInterval(() => { if (!document.hidden) refreshMinds(false); }, 15000);
}
document.getElementById("langButton").addEventListener("click", () => { if (PAGE === "minds") renderMinds(); });   // or IA Legends
showMindsPage(PAGE);
