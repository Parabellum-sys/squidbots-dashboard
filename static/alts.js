/* Alts' personality (CoA Bots 3.5, IA MIND+): a mood and a few words of role play for each of the player's own
 * characters when they play as his bots (AiPlayerbot.CoaMind.IncludeAlts). A card of the Minds page.
 * Server side: webapp/altrp.py, GET /api/alts and POST /api/alts/{edit,auto,off}. Private page (never in the public copy).
 * Everything here is player text that ends up in a prompt: always esc(), never innerHTML of a raw value. */
const ALTS_WORDS = {
  en: {
    title: "Alts' personality",
    intro: "When your own characters play as your bots, each one can have its own character: a mood and a few words. "
      + "The words go to the model as a description of the character, never as an order.",
    noAlts: "IncludeAlts is off: your characters answer with the usual lines, without a personality.",
    missing: "The personality table is not in the database yet: it comes with CoA Bots 3.5 (the world creates it when it starts).",
    empty: "No profile yet: an alt gets one the first time it talks to you (with IncludeAlts and AltPersonality on).",
    character: "Character", mood: "Mood", words: "In a few words", state: "Now",
    moods: { "": "— none —", grumpy: "grumpy", kind: "kind", joker: "joker", shy: "shy", proud: "proud", curious: "curious", stoic: "stoic", cheerful: "cheerful" },
    states: { none: "random, not drawn yet", auto: "random", edited: "yours", off: "none" },
    models: "Ready-made: ",
    save: "Save", auto: "Random", off: "No personality", left: n => n + " left",
    saved: "Saved.", applied: "Saved and applied by the world.", within: "Saved: your characters take it within a minute.",
    level: l => "level " + l,
    templates: {
      grumpy: "Never pleased: grumbles about everything and slips in teasing little remarks.",
      kind: "Very kind: congratulates everyone and cheers the group on.",
      joker: "A joke for every situation, even at the worst moment.",
      shy: "Shy: speaks little and softly, but always to the point.",
      proud: "Proud of every deed and fond of boasting, but loyal to the group.",
      curious: "Asks about everything: every place and every creature is a new mystery.",
      stoic: "Calm whatever happens: short sentences, never a sign of panic.",
      cheerful: "Always in a good mood: finds the bright side of every wipe.",
    },
    errors: {},
    warn: { bot: "the word “bot” is refused in game: these words would be ignored, the mood alone stays",
            sentence: "a sentence over 110 characters is refused in game: cut it in two" },
  },
  fr: {
    title: "Personnalité des alts",
    intro: "Quand tes propres personnages jouent comme tes bots, chacun peut avoir son caractère : une humeur et quelques mots. "
      + "Ces mots vont au modèle comme une description du personnage, jamais comme un ordre.",
    noAlts: "IncludeAlts est désactivé : tes personnages répondent avec les phrases habituelles, sans personnalité.",
    missing: "La table des personnalités n’est pas encore dans la base : elle vient avec CoA Bots 3.5 (le monde la crée à son démarrage).",
    empty: "Aucun profil pour l’instant : un alt reçoit le sien la première fois qu’il te parle (IncludeAlts et AltPersonality activés).",
    character: "Personnage", mood: "Humeur", words: "En quelques mots", state: "Maintenant",
    moods: { "": "— aucune —", grumpy: "grognon", kind: "gentil", joker: "blagueur", shy: "timide", proud: "fier", curious: "curieux", stoic: "stoïque", cheerful: "joyeux" },
    states: { none: "au hasard, pas encore tirée", auto: "au hasard", edited: "à toi", off: "aucune" },
    models: "Modèles : ",
    save: "Enregistrer", auto: "Au hasard", off: "Sans personnalité", left: n => n + " restants",
    saved: "Enregistré.", applied: "Enregistré et appliqué par le monde.", within: "Enregistré : tes personnages le prennent en moins d’une minute.",
    level: l => "niveau " + l,
    templates: {
      grumpy: "Jamais content : râle sur tout et glisse de petites remarques taquines.",
      kind: "D’une grande gentillesse : félicite tout le monde et encourage le groupe.",
      joker: "Une blague pour chaque situation, même au pire moment.",
      shy: "Timide : parle peu et à voix basse, mais toujours juste.",
      proud: "Fier de chaque exploit, aime se vanter, mais reste loyal au groupe.",
      curious: "Pose des questions sur tout : chaque lieu, chaque créature l’intrigue.",
      stoic: "Calme en toute circonstance : phrases courtes, jamais de panique.",
      cheerful: "Toujours de bonne humeur : voit le bon côté de chaque échec.",
    },
    errors: { "At most 200 characters.": "200 caractères au plus.", "Unknown mood.": "humeur inconnue.",
              "Pick a mood or write a few words.": "choisis une humeur ou écris quelques mots.", "No such character.": "personnage introuvable." },
    warn: { bot: "le mot « bot » est refusé en jeu : ces mots seraient ignorés, l’humeur seule resterait",
            sentence: "une phrase de plus de 110 caractères est refusée en jeu : coupe-la en deux" },
  },
};
let ALTS = null, ALTS_NOTE = "";

function altsWords() { return ALTS_WORDS[lang] || ALTS_WORDS.en; }
async function loadAlts() {
  ALTS = await getJson("/api/alts").catch(error => ({ error: String(error) }));
  renderAlts();
}
function altRow(w, r, many) {
  const g = esc(r.guid), lim = ALTS.limit;
  const moods = ["", ...ALTS.moods].map(m => '<option value="' + esc(m) + '"' + (m === r.mood ? " selected" : "") + ">" + esc(w.moods[m] || m) + "</option>").join("");
  const templates = ALTS.moods.map(m => '<button class="btn small" type="button" data-alt-template="' + esc(m) + '" data-alt="' + g + '" title="'
    + esc(w.templates[m] || "") + '">' + esc(w.moods[m] || m) + "</button>").join("");
  const warn = typeof filterWarnings === "function" ? warningsText(w.warn, filterWarnings(r.text)) : "";
  return '<tr data-alt-row="' + g + '"><td><b>' + esc(r.name) + '</b><br><span class="meta">' + esc(w.level(r.level))
    + (many ? " · " + esc(r.account) : "") + '</span></td><td><span class="legend-state alt-state-' + esc(r.state) + '">' + esc(w.states[r.state] || r.state)
    + '</span></td><td><select data-alt-mood="' + g + '">' + moods + "</select></td>"
    + '<td class="alt-text"><textarea data-alt-text="' + g + '" rows="2" maxlength="' + lim + '">' + esc(r.text) + "</textarea>"
    + '<span class="meta"><span data-alt-left="' + g + '">' + esc(w.left(lim - r.text.length)) + "</span></span> "
    + '<span class="warn" data-alt-warn="' + g + '">' + esc(warn) + "</span>"
    + '<div class="mind-row alt-templates"><span class="meta">' + esc(w.models) + "</span>" + templates + "</div></td>"
    + '<td class="legend-actions"><button class="btn small" type="button" data-alt-save="' + g + '">' + esc(w.save) + "</button>"
    + '<button class="btn small" type="button" data-alt-auto="' + g + '">' + esc(w.auto) + "</button>"
    + '<button class="btn small" type="button" data-alt-off="' + g + '">' + esc(w.off) + "</button></td></tr>";
}
function renderAlts() {
  const host = document.getElementById("mindAlts");
  if (!host) return;
  const w = altsWords();
  const head = '<section class="card"><h2>' + esc(w.title) + '</h2><p class="meta">' + esc(w.intro) + "</p>";
  if (!ALTS || ALTS.error) { host.innerHTML = head + '<p class="empty">' + esc((ALTS && ALTS.error) || "…") + "</p></section>"; return; }
  if (ALTS.missing) { host.innerHTML = head + '<p class="warn">' + esc(w.missing) + "</p></section>"; return; }
  const include = typeof mindsSetting === "function" ? mindsSetting("AiPlayerbot.CoaMind.IncludeAlts") : {};
  const many = new Set(ALTS.rows.map(r => r.account)).size > 1;
  host.innerHTML = head + (include.key && include.value !== "1" ? '<p class="warn">' + esc(w.noAlts) + "</p>" : "")
    + (ALTS.rows.length ? '<table class="legends alts"><thead><tr><th>' + esc(w.character) + "</th><th>" + esc(w.state) + "</th><th>" + esc(w.mood)
      + "</th><th>" + esc(w.words) + "</th><th></th></tr></thead><tbody>" + ALTS.rows.map(r => altRow(w, r, many)).join("") + "</tbody></table>"
      : '<p class="empty">' + esc(w.empty) + "</p>")
    + '<p class="meta" id="altNote">' + esc(ALTS_NOTE) + "</p></section>";
}
async function altsChange(action, body) {
  const w = altsWords();
  let result;
  try {
    const answer = await fetch("/api/alts/" + action, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    result = await answer.json();
  } catch (error) {
    result = { error: String(error) };
  }
  if (result.errors || result.error) {
    ALTS_NOTE = result.error || Object.values(result.errors).map(v => (lang === "fr" && w.errors[v]) || v).join(" · ");
  } else {
    ALTS = result;
    // the world reads the table again within a minute; with its console, at once
    const reload = typeof MINDS !== "undefined" && MINDS && MINDS.console && MINDS.running ? await mindsPost("reload") : null;
    ALTS_NOTE = reload ? (reload.error ? w.saved + " " + reload.error : w.applied) : w.within;
  }
  renderAlts();
}

document.addEventListener("click", event => {
  if (PAGE !== "minds") return;
  const t = event.target, w = altsWords(), guid = t.dataset.altSave || t.dataset.altAuto || t.dataset.altOff || t.dataset.alt;
  if (!guid) return;
  const field = k => document.querySelector("[data-alt-" + k + '="' + guid + '"]');
  if (t.dataset.altTemplate) {
    field("mood").value = t.dataset.altTemplate;
    field("text").value = w.templates[t.dataset.altTemplate] || "";
    field("text").dispatchEvent(new Event("input", { bubbles: true }));
  } else if (t.dataset.altSave) {
    t.disabled = true;
    altsChange("edit", { guid: Number(guid), mood: field("mood").value, text: field("text").value });
  } else if (t.dataset.altAuto || t.dataset.altOff) {
    t.disabled = true;
    altsChange(t.dataset.altAuto ? "auto" : "off", { guid: Number(guid) });
  }
});
document.addEventListener("input", event => {
  const guid = event.target.dataset && event.target.dataset.altText;
  if (!guid || !ALTS) return;
  const left = document.querySelector('[data-alt-left="' + guid + '"]'), warn = document.querySelector('[data-alt-warn="' + guid + '"]');
  if (left) left.textContent = altsWords().left(ALTS.limit - event.target.value.length);
  if (warn && typeof filterWarnings === "function") warn.textContent = warningsText(altsWords().warn, filterWarnings(event.target.value));
});
