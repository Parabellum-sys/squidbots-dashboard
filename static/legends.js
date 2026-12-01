/* IA Legends (CoA Bots 3.4.1): the legends the CoA Mind bots know and praise, opened from the Minds page.
 * The module's table holds both: an update rewrites only the rows still shipped, so what the player edits or deletes
 * stays (a deleted shipped legend stays listed, marked deleted, with Restore). Private page (never in the public copy).
 * Server side: webapp/legends.py, GET /api/legends and POST /api/legends/{add,edit,delete,restore}.
 * Everything here is player text that ends up in a prompt: always esc(), never innerHTML of a raw value. */
const LEGENDS_WORDS = {
  en: {
    open: "IA Legends", back: "← Minds", title: "IA Legends",
    intro: "Famous names the CoA Mind bots know: when a player names one, the bot sings its praise. "
      + "An update adds the new legends only: what you edit or delete here stays as you left it.",
    name: "Name", aliases: "Aliases", aliasesHelp: "separated by commas",
    asWritten: "=Name: only as written, case too. A name or alias of 5 letters or less also counts only as written.", text: "Story", textHelp: "2 or 3 sentences",
    state: "State", states: { shipped: "shipped", edited: "edited", deleted: "deleted", added: "yours" },
    add: "Add", edit: "Edit", save: "Save", cancel: "Cancel", del: "Delete", restore: "Restore the shipped text",
    empty: "No legend yet.", missing: "The legends table is not in the database yet: it comes with CoA Bots 3.4.1 (the module creates it when it starts).",
    shippedText: "Shipped text: ", left: n => n + " left", saved: "Saved.",
    confirmDelete: name => "Delete the legend " + name + "? It stays in the list, marked deleted, and can be restored.",
    confirmOwn: name => "Delete your legend " + name + "? It was not shipped, so it cannot be restored.",
    whenApplied: "The bots read the list again within a minute: no restart needed.",
    warn: { bot: "the word “bot” is refused in game: the bots will not use this story", sentence: "a sentence over 110 characters is refused in game: cut it in two" },
  },
  fr: {
    open: "IA Legends", back: "← Minds", title: "IA Legends",
    intro: "Des noms célèbres que les bots CoA Mind connaissent : quand un joueur en cite un, le bot en fait l’éloge. "
      + "Une mise à jour n’ajoute que les nouvelles légendes : ce que tu modifies ou supprimes ici reste comme tu l’as laissé.",
    name: "Nom", aliases: "Alias", aliasesHelp: "séparés par des virgules",
    asWritten: "=Nom : seulement tel qu’écrit, casse comprise. Un nom ou un alias de 5 lettres ou moins ne compte aussi que tel qu’écrit.", text: "Histoire", textHelp: "2 ou 3 phrases",
    state: "État", states: { shipped: "livrée", edited: "éditée", deleted: "supprimée", added: "à toi" },
    add: "Ajouter", edit: "Modifier", save: "Enregistrer", cancel: "Annuler", del: "Supprimer", restore: "Restaurer le texte livré",
    empty: "Aucune légende pour l’instant.", missing: "La table des légendes n’est pas encore dans la base : elle vient avec CoA Bots 3.4.1 (le module la crée à son démarrage).",
    shippedText: "Texte livré : ", left: n => n + " restants", saved: "Enregistré.",
    confirmDelete: name => "Supprimer la légende " + name + " ? Elle reste dans la liste, marquée supprimée, et peut être restaurée.",
    confirmOwn: name => "Supprimer ta légende " + name + " ? Elle n’était pas livrée : elle ne pourra pas être restaurée.",
    whenApplied: "Les bots relisent la liste en moins d’une minute : pas besoin de redémarrer.",
    warn: { bot: "le mot « bot » est refusé en jeu : les bots n’utiliseront pas cette histoire", sentence: "une phrase de plus de 110 caractères est refusée en jeu : coupe-la en deux" },
  },
};
// The server's messages (webapp/legends.py), in French; the limits are the module's.
const LEGENDS_ERRORS_FR = {
  "A name is needed.": "il faut un nom.", "A few sentences are needed.": "il faut quelques phrases.",
  "At most 24 characters.": "24 caractères au plus.", "At most 24 characters each.": "24 caractères au plus chacun.",
  "At most 5 aliases.": "5 alias au plus.", "At most 300 characters.": "300 caractères au plus.",
  "No such legend.": "légende introuvable.", "At most 200 legends: delete one first.": "200 légendes au plus : supprimes-en une d’abord.", "Nothing shipped to restore.": "rien de livré à restaurer.",
};
// The module's reply filter (webapp/legends.py warnings()): the word bot(s), a sentence past 110 characters.
function filterWarnings(text) {
  const found = /(?<![A-Za-z0-9\u0080-\u{10ffff}])(?:ro)?bots?(?![A-Za-z0-9\u0080-\u{10ffff}])/iu.test(text || "") ? ["bot"] : [];
  if (String(text || "").split(/(?<=[.!?])\s+/).some(s => [...s].length > 110)) found.push("sentence");
  return found;
}
function warningsText(words, found) { return found.map(k => "⚠ " + words[k]).join(" · "); }
let LEGENDS_OPEN = false, LEGENDS = null, LEGENDS_EDIT = null, LEGENDS_NOTE = "";
const LEGEND_FIELDS = { name: "legendName", aliases: "legendAliases", text: "legendText" };

function legendsWords() { return LEGENDS_WORDS[lang] || LEGENDS_WORDS.en; }
async function loadLegends() {
  LEGENDS = await getJson("/api/legends").catch(error => ({ error: String(error) }));
  renderLegends();
}
function legendForm(w, row, id) {
  const lim = LEGENDS.limits, value = k => esc(row ? (k === "aliases" ? row.aliases.join(", ") : row[k]) : "");
  return '<div class="legend-form" data-legend-form="' + esc(id) + '">'
    + '<label class="mind-field"><b>' + esc(w.name) + '</b><input data-legend="name" type="text" maxlength="' + lim.name + '" value="' + value("name") + '"></label>'
    + '<label class="mind-field"><b>' + esc(w.aliases) + '</b><input data-legend="aliases" type="text" maxlength="' + ((lim.alias + 2) * lim.aliases) + '" value="'
    + value("aliases") + '" title="' + esc(w.asWritten) + '"><span class="meta" title="' + esc(w.asWritten) + '">' + esc(w.aliasesHelp)
    + " · " + esc(w.asWritten) + "</span></label>"
    + '<label class="mind-field legend-text"><b>' + esc(w.text) + '</b><textarea data-legend="text" rows="3" maxlength="' + lim.text + '">' + value("text")
    + '</textarea><span class="meta"><span data-legend-left>' + esc(w.left(lim.text - (row ? row.text.length : 0))) + "</span> · " + esc(w.textHelp) + '</span><span class="warn" data-legend-warn>'
    + esc(warningsText(w.warn, filterWarnings(row ? row.text : ""))) + "</span></label>"
    + '<div class="mind-row"><button class="btn" type="button" data-legend-save="' + esc(id) + '">' + esc(row ? w.save : w.add) + "</button>"
    + (row ? '<button class="btn small" type="button" data-legend-cancel="1">' + esc(w.cancel) + "</button>" : "") + "</div></div>";
}
function legendRow(w, r) {
  if (LEGENDS_EDIT === r.key) return '<tr><td colspan="5">' + legendForm(w, r, r.key) + "</td></tr>";
  const restore = r.shipped && r.state !== "shipped"
    ? '<button class="btn small" type="button" data-legend-restore="' + esc(r.key) + '">' + esc(w.restore) + "</button>" : "";
  const warned = r.state !== "deleted" && (r.warnings || []).length ? '<div class="warn">' + esc(warningsText(w.warn, r.warnings)) + "</div>" : "";
  const shipped = r.shipped && r.state === "edited" ? '<div class="meta">' + esc(w.shippedText + r.shipped.text) + "</div>" : "";
  const actions = r.state === "deleted" ? restore
    : '<button class="btn small" type="button" data-legend-edit="' + esc(r.key) + '">' + esc(w.edit) + "</button>"
      + '<button class="btn small" type="button" data-legend-delete="' + esc(r.key) + '">' + esc(w.del) + "</button>" + restore;
  return '<tr class="legend-' + esc(r.state) + '"><td><b>' + esc(r.name) + "</b></td><td>" + esc(r.aliases.join(", ")) + "</td><td>"
    + esc(r.text) + warned + shipped + '</td><td><span class="legend-state legend-state-' + esc(r.state) + '">' + esc(w.states[r.state] || r.state)
    + '</span></td><td class="legend-actions">' + actions + "</td></tr>";
}
function renderLegends() {
  const host = document.getElementById("mindsPage");
  if (!host) return;
  const w = legendsWords();
  const top = '<div class="mind-row"><button class="btn small" type="button" id="legendsBack">' + esc(w.back) + "</button></div>";
  if (!LEGENDS || LEGENDS.error || LEGENDS.missing) {
    if (LEGENDS && LEGENDS.missing) {
      host.innerHTML = top + '<section class="card"><h2>' + esc(w.title) + '</h2><p class="meta">' + esc(w.intro) + '</p><p class="warn">' + esc(w.missing) + "</p></section>";
      return;
    }
    host.innerHTML = top + '<section class="card"><p class="empty">' + esc((LEGENDS && LEGENDS.error) || "…") + "</p></section>";
    return;
  }
  const rows = LEGENDS.rows.map(r => legendRow(w, r)).join("");
  // the list first, then the form to add one (the note under the list tells what a change did)
  host.innerHTML = top + '<section class="card"><h2>' + esc(w.title) + '</h2><p class="meta">' + esc(w.intro) + "</p>"
    + (rows ? '<table class="legends"><thead><tr><th>' + esc(w.name) + "</th><th>" + esc(w.aliases) + "</th><th>"
      + esc(w.text) + "</th><th>" + esc(w.state) + "</th><th></th></tr></thead><tbody>" + rows + "</tbody></table>"
      : '<p class="empty">' + esc(w.empty) + "</p>")
    + '<p class="meta" id="legendNote">' + esc(LEGENDS_NOTE) + '</p><p class="meta">' + esc(w.whenApplied) + "</p></section>"
    + '<section class="card"><h2>' + esc(w.add) + "</h2>" + legendForm(w, null, "") + "</section>";
}
async function legendsPost(action, body) {
  try {
    const answer = await fetch("/api/legends/" + action, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    return Object.assign({ status: answer.status }, await answer.json());
  } catch (error) {
    return { status: 0, error: String(error) };
  }
}
async function legendsChange(action, body) {
  const w = legendsWords(), result = await legendsPost(action, body);
  if (result.errors || result.error) {
    LEGENDS_NOTE = result.error || Object.entries(result.errors).map(([k, v]) => (w[k] || k) + " : " + ((lang === "fr" && LEGENDS_ERRORS_FR[v]) || v)).join(" · ");
    const note = document.getElementById("legendNote");
    if (note) note.textContent = LEGENDS_NOTE;
    return false;
  }
  LEGENDS = result;
  LEGENDS_EDIT = null;
  LEGENDS_NOTE = w.saved;
  renderLegends();
  return true;
}
function openLegends(open) {
  LEGENDS_OPEN = open;
  LEGENDS_EDIT = null;
  LEGENDS_NOTE = "";
  if (open) loadLegends();
  else renderMinds();
}

document.addEventListener("click", event => {
  if (PAGE !== "minds") return;
  const t = event.target, w = legendsWords();
  if (t.id === "legendsOpen") openLegends(true);
  else if (!LEGENDS_OPEN) return;
  else if (t.id === "legendsBack") openLegends(false);
  else if (t.dataset.legendEdit) { LEGENDS_EDIT = t.dataset.legendEdit; renderLegends(); }
  else if (t.dataset.legendCancel) { LEGENDS_EDIT = null; renderLegends(); }
  else if (t.dataset.legendSave !== undefined) {
    const form = t.closest("[data-legend-form]"), get = k => form.querySelector('[data-legend="' + k + '"]').value;
    const body = { name: get("name"), aliases: get("aliases").split(","), text: get("text") };
    if (t.dataset.legendSave) body.key = t.dataset.legendSave;
    t.disabled = true;
    legendsChange(body.key ? "edit" : "add", body).then(() => { t.disabled = false; });
  } else if (t.dataset.legendDelete || t.dataset.legendRestore) {
    const key = t.dataset.legendDelete || t.dataset.legendRestore, row = LEGENDS.rows.find(r => r.key === key);
    if (t.dataset.legendDelete && !window.confirm(row.shipped ? w.confirmDelete(row.name) : w.confirmOwn(row.name))) return;
    legendsChange(t.dataset.legendDelete ? "delete" : "restore", { key });
  }
});
document.addEventListener("input", event => {
  if (!LEGENDS_OPEN || event.target.dataset.legend !== "text") return;
  const left = event.target.closest("label").querySelector("[data-legend-left]");
  if (left) left.textContent = legendsWords().left(LEGENDS.limits.text - event.target.value.length);
  const warn = event.target.closest("label").querySelector("[data-legend-warn]");
  if (warn) warn.textContent = warningsText(legendsWords().warn, filterWarnings(event.target.value));
});
