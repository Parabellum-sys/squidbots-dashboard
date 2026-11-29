/* The living world (CoA Bots 3.0): what the bots do, from the files SquidBot writes. Read only.
   The local page asks the dashboard (webapp/vivant.py); the public copy reads vivant.json beside stats.json, the same
   figures without the live log, the events journal, error texts or names that may be real players'. Uses SW, coins,
   ago and getJson of the server pages' script, which the public copy carries for this page alone. */

const VIVANT_WORDS = {
  en: {
    tabs: { population: "Population", monde: "World life", economy: "Economy", enchanters: "Enchanters", equipment: "Equipment", groups: "Groups & dungeons", loot: "General loot", health: "Health & journal" },
    journal: "Journal", details: "Details", settingsLike: "Souls and surnames (settings of the realm)",
    lootAll: "All", lootWhere: { dungeon: "Dungeons", raid: "Raids", world: "World" }, lootMin: { 4: "Epic and better", 3: "Rare and better", 2: "Uncommon and better" },
    lootWorld: "world", spreadOnStats: "The spread by level is on the Stats page.",
    capitalsTitle: "Capitals, last hour", capFloor: "Freed from the floor", capStill: "Standing still, moved", capCapped: "Over the hour's cap",
    capNoArrival: "No checked arrival", capZones: "Found in capitals", capOff: "City unstick is off: counted, not moved.", capNone: "No city squares line in CoaBots.log yet (once an hour).",
    buysTitle: "Auction-house buys: upgrades and bags", buysNone: "No buy noted yet: the bots write them with AiPlayerbot.CoaEconomy.BotAuctions.BuyLog = 1 (CoA Bots 3.2).",
    buysKinds: { classic: "Classic bots", selfFound: "Self-found bots" }, buysVisits: "Visits", buysUpgrades: "Upgrades", buysBags: "Bags", buysSpent: "Spent",
    buysWhy: (b, n) => b + " without budget, " + n + " with nothing worth it", buysLast: "Last buys", buysUpgrade: "upgrade", buysBag: "bag",
    buysGain: g => "gain " + g, buysLevel: l => "level " + l,
    ench: { top: s => "Top enchanters · " + s, horde: "Horde", alliance: "Alliance", count: n => n + " enchanters", skill: "Skill", orders: "Orders",
      fees: "Gold", rare: "Rare", none: "No enchanter on this side yet.", ordersWait: "Orders served and gold earned come with CoA Bots 3.3.1 (CoA Economy's order journal).",
      feed: "Rare formulas learned", feedHelp: "Formulas no trainer teaches: found in bags, bought, or the daily draw. The 20 newest.",
      feedWait: "The formulas learned come with CoA Bots 3.3.1 (CoA Economy's formula journal).", feedNone: "No rare formula learned yet.",
      how: { bags: "from its bags", drawn: "daily draw", auction: "Auction House (AH)", vendor: "vendor", need: "need roll" },
      formulas: n => n + " formulas no trainer teaches", feedMin: { 0: "Every quality", 3: "Blue and better" }, wait: "Waiting for the first reading of the realm's enchanters.", error: "The enchanters could not be read" },
    enchTitle: "Enchanters, last hour", enchOnline: "Online", enchTries: "Tries", enchPut: "Enchantments put on", enchDe: "Items disenchanted",
    enchWhy: "Nothing put on: ", enchNone: "No enchanters line in CoaBots.log yet (once an hour).",
    enchReasons: { noRecipe: "no recipe", noRod: "no rod", noReagent: "no reagent", noGold: "no gold", noGain: "no gain" },
    progress: "Progression", maxLevel: "Highest level", maxSince: t => "since " + t, medianLevel: "Median level, random bots", dungeonsToday: "Dungeon runs today",
    bgPlayed: "Battlegrounds today", enchantsHour: "Enchantments, last hour", botsGold: "Bots' gold", auctionsNow: "Auctions",
    hourlyAt: t => "line of " + t, bgStore: "needs Battleground.StoreStatistics.Enable = 1", bgUnread: "the battlegrounds table could not be read (dashboard output)",
    gearTitle: "How the random bots are geared, by level band", gearBots: "Bots surveyed (played at least once, online or not)", gearIlvl: "Average item level worn", gearEmpty: "Empty slots",
    gearSelf: "Made by the bot itself", gearOther: "Made by another", gearAt: t => "surveyed " + t + " ago, once an hour",
    gearHead: ["Levels", "Bots", "Avg level", "Avg item level", "Empty slots", "Quality of the items worn", "Self-made", "By another", "Enchanted"],
    gearEnch: "Enchanted pieces",
    gearFirst: "First survey under way: the figures come within a minute.", gearNone: "No random bot found in the database.",
    gearFail: e => "The survey failed: " + e, gearCurve: "Day by day, by band of levels", gearCurveWait: "One point a day: the curve starts on the second day.",
    gearMetric: { ilvl: "Average item level", empty: "Empty slots %", ench: "Enchanted pieces %" },
    goldDays: "Bots' gold, day by day (30 days)", bgDays: "Battlegrounds played, day by day (30 days, as of the day's last survey)",
    levelDays: "Random bots' levels, day by day (30 days)",
    gearNote: "Bots that have played at least once. Empty slots: of the 16 a bot is expected to fill (not the shirt, the off hand or the tabard). Self-made: items whose creator is the bot (CoA Bots' artisans sign what they make).",
    qualityNames: ["Poor", "Common", "Uncommon", "Rare", "Epic", "Legendary", "Artifact", "Heirloom"],
    allKinds: "All", noEvent: "Nothing in the journal yet.", eventsHelp: "The newest 200 lines of events.jsonl, written by the server as things happen.",
    kind: { invasion: "Invasion", rush: "Rush", server_first: "Server first", guild: "Guild", stuck: "Stuck", unstuck: "Unstuck", boss: "Boss", wipe: "Wipe", order: "Order", error: "Error" },
    demo: t => "Made-up figures for " + t + ": the server does not write these files yet (CoA Bots 3.0).",
    stale: t => "Not updated for a while: " + t + ". The module has stopped writing, or the realm is down.",
    online: "Bots online", players: "Players", inCapitals: "In capitals", busy: "In a dungeon", stuck: "Stuck", zonesUsed: "Zones with bots", inBg: "In battlegrounds and arenas", pvpAll: n => n + " in PvP in all",
    demoTab: "Made-up figures: nothing on this tab comes from the server yet.",
    leveling: "XP catch-up", catchOn: "Catch-up on", catchOff: "Catch-up off (AiPlayerbot.CoaFreshStart.CatchUp.Enable = 0): the bots level at the normal pace.",
    frontIs: (lv, n) => "Players' front: level " + lv + " (median of " + n + " active players)", noFront: n => "No players' front: " + n + " active players, too few to set one.",
    surveyed: t => "counted " + t + " ago, every 10 minutes", byLevel: "Random bots by level (online or not)", pcts: (a, b, c) => "p10 " + a + " · p50 " + b + " · p90 " + c,
    hourlyTitle: "Bots' levels and players' front, hour by hour", front: "Players' front", hourlyWait: "One point an hour: the curve starts after the second hour.",
    raid: "Capital raid", raidPhase: { gathering: "gathering", assault: "assault" }, raidLine: (a, d) => a + " attackers · " + d + " defenders",
    king: n => "leader at " + n + " % health", stepOf: (a, b) => "step " + a + "/" + b, assaultAt: "assault",
    realNow: "Real groups in instances", simNow: "Simulated dungeons", bgNow: "Battlegrounds and arenas", bgSimOff: "Simulated battlegrounds: off.", bgSimTitle: "Simulated",
    noRealBg: "Nobody in a battleground or an arena right now.", lastReal: "Last real runs", lastSim: "Last simulated runs",
    lootTitle: "Loot: the bots' latest finds", lootLevel: (c, l) => c + " · level " + l,
    fate: { looted: "in the bag", equipped: "worn", unworn: "unworn", listed: "at the auction house", sold: "sold", expired: "auction expired",
      vendor: "sold to a vendor", disenchanted: "disenchanted", destroyed: "destroyed", unknown: "unknown" },
    fateBy: { player: "to a player", bot: "to a bot", ahbot: "to the AH bot" },
    fateHelp: "What became of it (CoA Economy): unknown when the item left the paths that are followed (a trade, a mail…).",
    fateSummary: "What became of the items followed (bound when equipped, last 30 days)", fateRare: "Rares", fateEpic: "Epics",
    fateLegend: "sold, sold to a vendor: gold received · at the auction house, auction expired: asking price",
    lootOff: "The loot journal is off: Logger.playerbots.loot is not set in worldserver.conf (Chat page, Turn the journals on).",
    lootNone: "Nothing for this filter in the journal yet. Dungeons and raids are told apart only by a bot module that writes where an item dropped.",
    lootDemo: "Made-up loot: the journal is not there.",
    dcRuns: "Dungeon Clear runs (detail)", parts: n => n + " dc on in a row", leader: "led by", noRealRun: "No real run since the server start.", noSim: "No simulated dungeon right now.", noBg: "No simulated battleground right now.",
    simOff: "Simulated dungeons are off: AiPlayerbot.CoaWorld.DungeonSim.Enable = 1 in playerbots.conf.",
    phase: { gathering: "gathering", inside: "inside", back: "coming back", playing: "playing" }, faction: { alliance: "Alliance", horde: "Horde" },
    realSim: (a, b) => a + " real · " + b + " simulated", realOnly: "real groups", sinceAt: t => "since " + t, simItems: n => n + " items looted by simulated runs today",
    bgToday: (m, a, h, hon) => "Today: " + m + " matches, Alliance " + a + " · Horde " + h + " wins, " + hon + " honor", won: side => side + " won", honor: "honor",
    everyone: "Everyone online", allChars: "Characters online", whoCols: ["Players", "Alts", "Bots", "All"], split: (p, a, b) => p + " players · " + a + " alts · " + b + " bots",
    place: { arena: "Arena", battleground: "Battleground", raid: "Raid", dungeon: "Dungeon", capital: "Capital", world: "Out in the world" },
    raidPart: n => "of which " + n + " in a raid", everyoneHelp: "Players, their alts and party bots, and the random bots; each one counted once, in the first place that fits: arena, battleground, raid, dungeon, capital, world.", soon: "comes with CoA Bots 3.0", perfOff: "PerfMon is off on this realm: no cost by strategy. Turn it on with .playerbots pmon toggle (game master, in game or at the world console), or AiPlayerbot.PerfMonEnabled = 1 in playerbots.conf.",
    missing: (what, key) => "No " + what + " from this realm: turn on " + key + " = 1 in playerbots.conf (with AiPlayerbot.CoaDataFiles = 1), then restart the realm.",
    noDataYet: "No data yet: real and simulated dungeon groups come with CoA Bots 3.0 (CoA SquidBot, CoA World, Dungeon Clear).",
    files: { world: "population and health file (world.json)", economy: "economy file (economy.json)", monde: "world life file (monde.json)", events: "journal (events.jsonl)" },
    zones: "Where they are", capital: "capital", activities: "What they do", souls: "Souls", surnames: "Surnames", soonL1: "comes with CoA Bots 3.0 (L1)", soulsOff: "Souls are off on this realm (AiPlayerbot.CoaSoul.Enable = 0).",
    surnameMode: ["None", "“Bot”", "From the list"], surnameHelp: ["Bots show their first name only.", "Every bot is named “First Bot” (as in 2.x).", n => "A family name per bot, drawn once from a list of " + n + "."],
    mostWorn: "Most worn",
    act: { quest: "Questing", grind: "Grinding", camp: "Camping", city: "In town", travel: "Travelling", flight: "Flying", wander_random: "Wandering", wander_npc: "Visiting NPCs",
      rest: "Resting", fish: "Fishing", gather: "Gathering", pvp: "PvP", dungeon: "Dungeon (simulated)", idle: "Idle" },
    actFamily: { quest: "Questing", fight: "Fighting (grind, camp, PvP, dungeon)", town: "In town", move: "On the move (travel, flight, wandering, NPCs)",
      craft: "Gathering and fishing", rest: "Resting or idle" }, actDetail: "The 14 activities",
    capitals: "Capitals", alliance: "Alliance", horde: "Horde", noCapital: "No bot in a capital right now.",
    invasionsNow: "Invasions", rushesNow: "Rushes", guilds: "Guilds", guildOrders: "Guild orders", stuck24: "Stuck, 24 h", unstuck24: "Freed, 24 h",
    happening: "Happening now", nothingNow: "No invasion or rush right now.", ends: "ends", members: "Members", onlineCol: "All online", bank: "Bank", openOrders: "Open orders",
    noGuild: "No guild yet.", noGuildOrder: "No guild order.", firsts: "Server firsts", noFirst: "No server first yet.", highlights: "Latest highlights",
    noHighlight: "Nothing yet in the journal.", fromEvents: "counted in events.jsonl", guildOrderState: { shared: "shared from the bank", crafted: "crafted", bought: "bought", none: "not served", open: "open", done: "done" },
    botsOnline: "Bots online", announced: "announced", starts: "starts", wave: "wave", nodes: "nodes", level: "level", servedBy: "by", sinceStart: "since the server start",
    smelt: "Smelting, 24 h", disenchant: "Disenchanting and prospecting, 24 h", fromItems: n => "from " + n + " items", fromOre: n => "prospected from " + n + " ore", resumed: "Auctions shifted at start-up", clock: "Auction clock",
    clockOn: "Auctions run on game time: the hours the server is off are added to every auction.", clockOff: "Auctions run on real time (clock off).",
    offlineAdded: "Added at the last start", expired: "Expired, 24 h", soldClock: "Sold, 24 h", relisted: "Relisted, 24 h",
    ahbot: "Auction house bot, 24 h", listed: "Listed", bought: "Bought", goldIn: "Gold in", goldOut: "Gold out",
    ramping: "Ramping up", rampFoot: (o, t) => o + " / " + t + " bots in, tick counted 5 min after 95 %", rampLeft: m => "tick counted in " + m + " min",
    maxSinceStart: "max since the server start", stuckSince: t => "Stuck bots since " + t, unstuckSince: t => "Freed since " + t, detections: n => n + " detections",
    stuckEvents: "From the journal (stuck and freed)", liveLog: "Live log", logHelp: "The newest lines of CoaBots.log, read again every 15 s.", logFilter: "Filter",
    noLog: "No CoaBots.log for this realm.", noMatch: "No line matches.",
    soul: { lazy: "Lazy", quester: "Quester", wanderer: "Wanderer", trader: "Trader", pvp: "PvP" },
    auctions: "Auctions", goldAll: "Gold in circulation", goldBots: "Held by bots", sold24: "Sold, 24 h", crafted24: "Crafted, 24 h", ordersTile: "Orders (last 50)", refusedN: n => n + " refused", goldWait: "first count within 10 min", needs: what => "Nothing yet: needs " + what + " in the module settings.", nothing24: "Nothing yet in the last 24 h.", noAuction: "No auction right now.",
    categories: "Prices by category", cat: "Category", avg: "Average", band: "Low · usual · high", volume: "Sold 24 h",
    topSales: "Best sellers, 24 h", crafts: "Crafts, 24 h", orders: "Orders to crafting bots", item: "Item", qty: "Qty", gold: "Gold",
    orderState: { mailed: "mailed", refused: "refused", busy: "busy" },
    by: "by", forWhom: "for", profit: "profit", auctionsWeek: "Auctions, 48 h",
    runsToday: "Runs today", cleared: "Cleared", wipes: "Wipes", bossKills: "Bosses killed", running: "Running now",
    noRun: "No group in a dungeon right now.", dungeon: "Dungeon", runs: "Runs", median: "Median", best: "Best", started: "started",
    bosses: "bosses", lastRuns: "Last runs", result: { clear: "cleared", wipe: "wiped", aborted: "aborted", setup_failed: "failed to start", left: "left" }, difficulty: ["", "heroic", "mythic"], perDungeon: "By dungeon", byBand: "Dungeons by level band (the group's average level): real runs, then simulated ones", band: "Levels",
    tick: "World tick", tickFoot: (p, m) => (p === null ? "" : "p95 " + p + " ms · ") + (m === null ? "" : "max " + m + " ms"), botsCpu: "Bots per tick", botsCpuFoot: p => "p95 " + p + " ms",
    build: "Snapshot cost", buildFoot: "on the world thread, all files", strategies: "Cost by strategy, microseconds per tick",
    stuckList: "Stuck bots", noStuck: "No bot is stuck.", since: "since", tickChart: "Tick (ms), 6 h", botsChart: "Bots online, 6 h", curveWait: "The curve draws itself as readings come in: a point every 5 minutes while this page is open.",
    actionsSoon: "Commands to the bots (stop, resume, summon, unstuck) arrive with the module, through the world console.",
  },
  fr: {
    tabs: { population: "Population", monde: "Vie du monde", economy: "Économie", enchanters: "Enchanteurs", equipment: "Équipement", groups: "Groupes et donjons", loot: "Butin général", health: "Santé et journal" },
    journal: "Journal", details: "Détails", settingsLike: "Âmes et noms de famille (réglages du royaume)",
    lootAll: "Tout", lootWhere: { dungeon: "Donjons", raid: "Raids", world: "Monde" }, lootMin: { 4: "Épique et mieux", 3: "Rare et mieux", 2: "Inhabituel et mieux" },
    lootWorld: "monde", spreadOnStats: "La répartition par niveau est sur la page Stats.",
    capitalsTitle: "Capitales, dernière heure", capFloor: "Sortis du sol", capStill: "Immobiles, déplacés", capCapped: "Au-delà du plafond de l’heure",
    capNoArrival: "Arrivée non vérifiée", capZones: "Trouvés en capitale", capOff: "Le déblocage en ville est coupé : compté, pas déplacé.", capNone: "Pas encore de ligne city squares dans CoaBots.log (une par heure).",
    buysTitle: "Achats à l’hôtel des ventes : améliorations et sacs", buysNone: "Aucun achat noté pour l’instant : les bots les écrivent avec AiPlayerbot.CoaEconomy.BotAuctions.BuyLog = 1 (CoA Bots 3.2).",
    buysKinds: { classic: "Bots classiques", selfFound: "Bots autonomes" }, buysVisits: "Visites", buysUpgrades: "Améliorations", buysBags: "Sacs", buysSpent: "Dépensé",
    buysWhy: (b, n) => b + " sans budget, " + n + " sans rien d’intéressant", buysLast: "Derniers achats", buysUpgrade: "amélioration", buysBag: "sac",
    buysGain: g => "gain " + g, buysLevel: l => "niveau " + l,
    ench: { top: s => "Meilleurs enchanteurs · " + s, horde: "Horde", alliance: "Alliance", count: n => n + " enchanteurs", skill: "Compétence", orders: "Commandes",
      fees: "Or", rare: "Rares", none: "Aucun enchanteur de ce côté pour l’instant.", ordersWait: "Les commandes servies et l’or gagné arrivent avec CoA Bots 3.3.1 (journal des commandes de CoA Economy).",
      feed: "Formules rares apprises", feedHelp: "Les formules qu’aucun entraîneur n’enseigne : trouvées dans les sacs, achetées ou tirées au sort chaque jour. Les 20 dernières.",
      feedWait: "Les formules apprises arrivent avec CoA Bots 3.3.1 (journal des formules de CoA Economy).", feedNone: "Aucune formule rare apprise pour l’instant.",
      how: { bags: "de ses sacs", drawn: "tirage du jour", auction: "Hôtel des ventes (HV)", vendor: "vendeur", need: "jet de besoin" },
      formulas: n => n + " formules qu’aucun entraîneur n’enseigne", feedMin: { 0: "Toutes qualités", 3: "Bleu et mieux" }, wait: "En attente de la première lecture des enchanteurs du royaume.", error: "Les enchanteurs n’ont pas pu être lus" },
    enchTitle: "Enchanteurs, dernière heure", enchOnline: "En ligne", enchTries: "Essais", enchPut: "Enchantements posés", enchDe: "Objets désenchantés",
    enchWhy: "Rien posé : ", enchNone: "Pas encore de ligne enchanters dans CoaBots.log (une par heure).",
    enchReasons: { noRecipe: "pas de recette", noRod: "pas de bâtonnet", noReagent: "pas de composant", noGold: "pas d’or", noGain: "pas de gain" },
    progress: "Progression", maxLevel: "Niveau le plus haut", maxSince: t => "depuis " + t, medianLevel: "Niveau médian, bots aléatoires", dungeonsToday: "Donjons du jour",
    bgPlayed: "Champs de bataille du jour", enchantsHour: "Enchantements, dernière heure", botsGold: "Or des bots", auctionsNow: "Enchères",
    hourlyAt: t => "ligne de " + t, bgStore: "il faut Battleground.StoreStatistics.Enable = 1", bgUnread: "table des champs de bataille illisible (sortie du dashboard)",
    gearTitle: "L’équipement des bots aléatoires, par tranche de niveaux", gearBots: "Bots relevés (ont joué au moins une fois, en ligne ou non)", gearIlvl: "Niveau d’objet moyen porté", gearEmpty: "Emplacements vides",
    gearSelf: "Fabriqué par le bot lui-même", gearOther: "Fabriqué par un autre", gearAt: t => "relevé il y a " + t + ", une fois par heure",
    gearHead: ["Niveaux", "Bots", "Niveau moyen", "Niveau d’objet moyen", "Emplacements vides", "Qualité des objets portés", "Fait soi-même", "Par un autre", "Enchantées"],
    gearEnch: "Pièces enchantées",
    gearFirst: "Premier relevé en cours : les chiffres arrivent dans la minute.", gearNone: "Aucun bot aléatoire dans la base.",
    gearFail: e => "Le relevé a échoué : " + e, gearCurve: "Jour par jour, par tranche de niveaux", gearCurveWait: "Un point par jour : la courbe commence le deuxième jour.",
    gearMetric: { ilvl: "Niveau d’objet moyen", empty: "Emplacements vides %", ench: "Pièces enchantées %" },
    goldDays: "Or des bots, jour par jour (30 jours)", bgDays: "Champs de bataille joués, jour par jour (30 jours, au dernier relevé du jour)",
    levelDays: "Niveaux des bots aléatoires, jour par jour (30 jours)",
    gearNote: "Bots qui ont joué au moins une fois. Emplacements vides : parmi les 16 qu’un bot doit remplir (ni la chemise, ni la main gauche, ni le tabard). Fait soi-même : objets dont le créateur est le bot (les artisans de CoA Bots signent ce qu’ils fabriquent).",
    qualityNames: ["Médiocre", "Commun", "Inhabituel", "Rare", "Épique", "Légendaire", "Artefact", "Héritage"],
    allKinds: "Tout", noEvent: "Rien dans le journal pour l’instant.", eventsHelp: "Les 200 dernières lignes d’events.jsonl, écrites par le serveur au fil de l’eau.",
    kind: { invasion: "Invasion", rush: "Ruée", server_first: "Premier du serveur", guild: "Guilde", stuck: "Coincé", unstuck: "Décoincé", boss: "Boss", wipe: "Wipe", order: "Commande", error: "Erreur" },
    demo: t => "Données factices pour " + t + " : le serveur n'écrit pas encore ces fichiers (CoA Bots 3.0).",
    stale: t => "Pas de mise à jour depuis un moment : " + t + ". Le module n'écrit plus, ou le royaume est arrêté.",
    online: "Bots en ligne", players: "Joueurs", inCapitals: "En capitale", busy: "En donjon", stuck: "Coincés", zonesUsed: "Zones occupées", inBg: "En champ de bataille ou arène", pvpAll: n => n + " en JcJ au total",
    demoTab: "Chiffres factices : rien dans cet onglet ne vient encore du serveur.",
    leveling: "Rattrapage d’XP", catchOn: "Rattrapage actif", catchOff: "Rattrapage coupé (AiPlayerbot.CoaFreshStart.CatchUp.Enable = 0) : les bots montent au rythme normal.",
    frontIs: (lv, n) => "Front des joueurs : niveau " + lv + " (médiane de " + n + " joueurs actifs)", noFront: n => "Pas de front des joueurs : " + n + " joueurs actifs, trop peu pour en fixer un.",
    surveyed: t => "compté il y a " + t + ", toutes les 10 minutes", byLevel: "Bots aléatoires par niveau (en ligne ou non)", pcts: (a, b, c) => "p10 " + a + " · p50 " + b + " · p90 " + c,
    hourlyTitle: "Niveaux des bots et front des joueurs, heure par heure", front: "Front des joueurs", hourlyWait: "Un point par heure : la courbe commence après la deuxième heure.",
    raid: "Raid de capitale", raidPhase: { gathering: "rassemblement", assault: "assaut" }, raidLine: (a, d) => a + " attaquants · " + d + " défenseurs",
    king: n => "chef à " + n + " % de vie", stepOf: (a, b) => "étape " + a + "/" + b, assaultAt: "assaut",
    realNow: "Groupes réels en instance", simNow: "Donjons simulés", bgNow: "Champs de bataille et arènes", bgSimOff: "BG simulés : coupés.", bgSimTitle: "Simulés",
    noRealBg: "Personne en champ de bataille ou en arène en ce moment.", lastReal: "Derniers runs réels", lastSim: "Derniers runs simulés",
    lootTitle: "Butin : les dernières trouvailles des bots", lootLevel: (c, l) => c + " · niveau " + l,
    fate: { looted: "au sac", equipped: "porté", unworn: "retiré", listed: "à l’hôtel des ventes", sold: "vendu", expired: "enchère expirée",
      vendor: "vendu au marchand", disenchanted: "désenchanté", destroyed: "détruit", unknown: "inconnu" },
    fateBy: { player: "à un joueur", bot: "à un bot", ahbot: "au bot de l’HV" },
    fateHelp: "Ce qu’il est devenu (CoA Economy) : inconnu quand l’objet a quitté les chemins suivis (un échange, un courrier…).",
    fateSummary: "Ce que sont devenus les objets suivis (liés quand équipés, 30 derniers jours)", fateRare: "Rares", fateEpic: "Épiques",
    fateLegend: "vendu, vendu au marchand : or reçu · à l’hôtel des ventes, enchère expirée : prix demandé",
    lootOff: "Le journal du butin est coupé : Logger.playerbots.loot n’est pas réglé dans worldserver.conf (page Chat, Activer les journaux).",
    lootNone: "Rien pour ce filtre dans le journal pour l’instant. Donjons et raids ne se distinguent qu’avec un module de bots qui écrit où l’objet est tombé.",
    lootDemo: "Butin factice : le journal est absent.",
    dcRuns: "Runs Dungeon Clear (détail)", parts: n => n + " dc on à la suite", leader: "mené par", noRealRun: "Aucun run réel depuis le démarrage du serveur.", noSim: "Aucun donjon simulé en ce moment.", noBg: "Aucun champ de bataille simulé en ce moment.",
    simOff: "Les donjons simulés sont coupés : AiPlayerbot.CoaWorld.DungeonSim.Enable = 1 dans playerbots.conf.",
    phase: { gathering: "rassemblement", inside: "à l’intérieur", back: "retour", playing: "en cours" }, faction: { alliance: "Alliance", horde: "Horde" },
    realSim: (a, b) => a + " réels · " + b + " simulés", realOnly: "groupes réels", sinceAt: t => "depuis " + t, simItems: n => n + " objets ramassés par les runs simulés aujourd’hui",
    bgToday: (m, a, h, hon) => "Aujourd’hui : " + m + " matchs, victoires Alliance " + a + " · Horde " + h + ", " + hon + " points d’honneur", won: side => "victoire " + side, honor: "honneur",
    everyone: "Tout le monde en ligne", allChars: "Personnages en ligne", whoCols: ["Joueurs", "Alts", "Bots", "Total"], split: (p, a, b) => p + " joueurs · " + a + " alts · " + b + " bots",
    place: { arena: "Arène", battleground: "Champ de bataille", raid: "Raid", dungeon: "Donjon", capital: "Capitale", world: "Dans le monde" },
    raidPart: n => "dont " + n + " en raid", everyoneHelp: "Les joueurs, leurs alts et bots de groupe, et les bots aléatoires ; chacun compté une fois, au premier lieu qui convient : arène, champ de bataille, raid, donjon, capitale, monde.", soon: "arrive avec CoA Bots 3.0", perfOff: "PerfMon est coupé sur ce royaume : pas de coût par stratégie. Active-le avec .playerbots pmon toggle (maître de jeu, en jeu ou à la console du monde), ou AiPlayerbot.PerfMonEnabled = 1 dans playerbots.conf.",
    missing: (what, key) => "Pas de " + what + " sur ce royaume : active " + key + " = 1 dans playerbots.conf (avec AiPlayerbot.CoaDataFiles = 1), puis redémarre le royaume.",
    noDataYet: "Pas encore de données : les groupes réels et simulés arrivent avec CoA Bots 3.0 (CoA SquidBot, CoA Monde, Dungeon Clear).",
    files: { world: "fichier de population et de santé (world.json)", economy: "fichier d’économie (economy.json)", monde: "fichier de vie du monde (monde.json)", events: "journal (events.jsonl)" },
    zones: "Où ils sont", capital: "capitale", activities: "Ce qu'ils font", souls: "Âmes", surnames: "Surnoms", soonL1: "arrive avec CoA Bots 3.0 (L1)", soulsOff: "Les âmes sont coupées sur ce royaume (AiPlayerbot.CoaSoul.Enable = 0).",
    surnameMode: ["Aucun", "« Bot »", "Liste"], surnameHelp: ["Les bots ne montrent que leur prénom.", "Chaque bot s'appelle « Prénom Bot » (comme en 2.x).", n => "Un nom de famille par bot, tiré une fois pour toutes d'une liste de " + n + "."],
    mostWorn: "Les plus portés",
    act: { quest: "En quête", grind: "Farm", camp: "Campent", city: "En ville", travel: "En voyage", flight: "En vol", wander_random: "Se promènent", wander_npc: "Chez les PNJ",
      rest: "Se reposent", fish: "Pêche", gather: "Récolte", pvp: "JcJ", dungeon: "Donjon (simulé)", idle: "Inactifs" },
    actFamily: { quest: "En quête", fight: "Au combat (farm, camp, JcJ, donjon)", town: "En ville", move: "En route (voyage, vol, promenade, PNJ)",
      craft: "Récolte et pêche", rest: "Au repos ou inactifs" }, actDetail: "Les 14 activités",
    capitals: "Capitales", alliance: "Alliance", horde: "Horde", noCapital: "Aucun bot en capitale pour l’instant.",
    invasionsNow: "Invasions", rushesNow: "Ruées", guilds: "Guildes", guildOrders: "Commandes de guilde", stuck24: "Coincés, 24 h", unstuck24: "Décoincés, 24 h",
    happening: "En ce moment", nothingNow: "Aucune invasion ni ruée en ce moment.", ends: "fin", members: "Membres", onlineCol: "Tous en ligne", bank: "Banque", openOrders: "Commandes ouvertes",
    noGuild: "Aucune guilde pour l’instant.", noGuildOrder: "Aucune commande de guilde.", firsts: "Premiers du serveur", noFirst: "Aucun premier du serveur pour l’instant.", highlights: "Derniers faits marquants",
    noHighlight: "Rien dans le journal pour l’instant.", fromEvents: "comptés dans events.jsonl", guildOrderState: { shared: "donnée par la banque", crafted: "fabriquée", bought: "achetée", none: "non servie", open: "ouverte", done: "livrée" },
    botsOnline: "Bots en ligne", announced: "annoncée", starts: "début", wave: "vague", nodes: "filons", level: "niveau", servedBy: "par", sinceStart: "depuis le démarrage du serveur",
    smelt: "Fonte, 24 h", disenchant: "Désenchantement et prospection, 24 h", fromItems: n => "de " + n + " objets", fromOre: n => "prospecté dans " + n + " minerais", resumed: "Enchères décalées au démarrage", clock: "Horloge des enchères",
    clockOn: "Les enchères tournent sur le temps de jeu : les heures où le serveur est arrêté sont ajoutées à chaque enchère.", clockOff: "Les enchères tournent sur le temps réel (horloge coupée).",
    offlineAdded: "Ajouté au dernier démarrage", expired: "Expirées, 24 h", soldClock: "Vendues, 24 h", relisted: "Remises en vente, 24 h",
    ahbot: "Bot de l’hôtel des ventes, 24 h", listed: "Mises en vente", bought: "Achats", goldIn: "Or reçu", goldOut: "Or dépensé",
    ramping: "Montée en charge", rampFoot: (o, t) => o + " / " + t + " bots connectés, tick compté 5 min après 95 %", rampLeft: m => "tick compté dans " + m + " min",
    maxSinceStart: "max depuis le démarrage", stuckSince: t => "Bots coincés depuis " + t, unstuckSince: t => "Décoincés depuis " + t, detections: n => n + " détections",
    stuckEvents: "D’après le journal (coincés et décoincés)", liveLog: "Logs en direct", logHelp: "Les dernières lignes de CoaBots.log, relues toutes les 15 s.", logFilter: "Filtrer",
    noLog: "Pas de CoaBots.log pour ce royaume.", noMatch: "Aucune ligne ne correspond.",
    soul: { lazy: "Paresseux", quester: "Quêteur", wanderer: "Flâneur", trader: "Commerçant", pvp: "JcJ" },
    auctions: "Enchères", goldAll: "Or en circulation", goldBots: "Détenu par les bots", sold24: "Vendus, 24 h", crafted24: "Fabriqués, 24 h", ordersTile: "Commandes (50 dernières)", refusedN: n => n + " refusée(s)", goldWait: "premier compte sous 10 min", needs: what => "Rien pour l’instant : il faut " + what + " dans les réglages du module.", nothing24: "Rien pour l’instant sur les dernières 24 h.", noAuction: "Aucune enchère pour l’instant.",
    categories: "Prix par catégorie", cat: "Catégorie", avg: "Moyen", band: "Bas · usuel · haut", volume: "Vendus 24 h",
    topSales: "Meilleures ventes, 24 h", crafts: "Artisanat, 24 h", orders: "Commandes aux bots artisans", item: "Objet", qty: "Qté", gold: "Or",
    orderState: { mailed: "envoyée", refused: "refusée", busy: "artisan occupé" },
    by: "par", forWhom: "pour", profit: "bénéfice", auctionsWeek: "Enchères, 48 h",
    runsToday: "Runs du jour", cleared: "Terminés", wipes: "Wipes", bossKills: "Boss tués", running: "En cours",
    noRun: "Aucun groupe en donjon pour l'instant.", dungeon: "Donjon", runs: "Runs", median: "Médiane", best: "Record", started: "commencé",
    bosses: "boss", lastRuns: "Derniers runs", result: { clear: "terminé", wipe: "wipe", aborted: "abandonné", setup_failed: "échec au départ", left: "quitté" }, difficulty: ["", "héroïque", "mythique"], perDungeon: "Par donjon", byBand: "Donjons par tranche de niveaux (niveau moyen du groupe) : courses réelles, puis simulées", band: "Niveaux",
    tick: "Tick du monde", tickFoot: (p, m) => (p === null ? "" : "p95 " + p + " ms · ") + (m === null ? "" : "max " + m + " ms"), botsCpu: "Bots par tick", botsCpuFoot: p => "p95 " + p + " ms",
    build: "Coût des snapshots", buildFoot: "sur le thread monde, tous fichiers", strategies: "Coût par stratégie, microsecondes par tick",
    stuckList: "Bots coincés", noStuck: "Aucun bot coincé.", since: "depuis", tickChart: "Tick (ms), 6 h", botsChart: "Bots en ligne, 6 h", curveWait: "La courbe se dessine au fil des relevés : un point toutes les 5 minutes tant que cette page est ouverte.",
    actionsSoon: "Les commandes aux bots (arrêt, reprise, invocation, décoincer) arriveront avec le module, par la console du monde.",
  },
};
const VW = () => VIVANT_WORDS[lang] || VIVANT_WORDS.en;
let VIVANT = null, VIVANT_TAB = "population", vivantTimer = null, VIVANT_API = null;
/* private:start */VIVANT_API = "/api/vivant";/* private:end */
const SOUL_COLORS = { lazy: "var(--text-muted)", quester: "var(--gold)", wanderer: "#7d9cc4", trader: "var(--accent)", pvp: "var(--horde)" };
const ACT_COLORS = { quest: "var(--gold)", grind: "#c96b3a", camp: "#a0522d", city: "var(--accent)", travel: "#7d9cc4", flight: "#9fb8d8",
  wander_random: "#6b8f71", wander_npc: "#8fbf8f", rest: "#8a8070", fish: "#3fa7d6", gather: "#5aa05a", pvp: "var(--horde)", dungeon: "#b36df2", idle: "var(--text-muted)" };
let VIVANT_LOGQ = "";
const ACT_FAMILY = { quest: "quest", grind: "fight", camp: "fight", pvp: "fight", dungeon: "fight", city: "town", travel: "move", flight: "move",
  wander_random: "move", wander_npc: "move", fish: "craft", gather: "craft", rest: "rest", idle: "rest" };
const FAMILY_COLORS = { quest: "var(--gold)", fight: "#c96b3a", town: "var(--accent)", move: "#7d9cc4", craft: "#5aa05a", rest: "var(--text-muted)" };

async function loadVivant() {
  VIVANT = await getJson(VIVANT_API || realmFile("vivant.json")).catch(error => ({ error: String(error) }));
  renderVivant();
}

function vivantFigures(tiles) {
  return '<div class="figures">' + tiles.map(f => '<div class="figure"><div class="label">' + esc(f[0]) + '</div><div class="value num">' +
    f[1] + '</div><div class="foot">' + esc(f[2] || "") + "</div></div>").join("") + "</div>";
}

const qualityName = (name, quality) => '<span style="color:' + (QUALITY_COLORS[quality] || "#eee") + '">[' + esc(name) + "]</span>";
const duration = s => Math.floor(s / 60) + ":" + String(Math.round(s % 60)).padStart(2, "0");

function renderVivant() {
  const host = document.getElementById("vivantPage");
  if (!host || !VIVANT) return;
  const w = VW();
  if (VIVANT.error && !VIVANT.world) { host.innerHTML = '<div class="banner">' + esc(VIVANT.error) + "</div>"; return; }
  const tabs = Object.keys(w.tabs).map(k => '<button type="button" role="tab" data-vivant="' + k + '" aria-selected="' + (k === VIVANT_TAB) + '">' +
    esc(w.tabs[k]) + "</button>").join("");
  const banners = (VIVANT.demo && VIVANT.demo.length ? '<div class="banner">' + esc(w.demo(VIVANT.demo.join(", "))) + "</div>" : "") +
    (VIVANT.stale && VIVANT.stale.length ? '<div class="banner">' + esc(w.stale(VIVANT.stale.join(", "))) + "</div>" : "");
  const typing = document.activeElement && document.activeElement.id === "vvLogQ";
  host.innerHTML = banners + progressStrip(w) + '<div class="tabs" role="tablist">' + tabs + '</div><div id="vivantBody"></div>';
  const vbody = document.getElementById("vivantBody");
  // A file the realm does not write: say which option makes it, never made-up or zero figures (the Pilot, 09/11).
  if (!w.tabs[VIVANT_TAB]) VIVANT_TAB = "population";
  const topic = { population: "world", monde: "monde", economy: "economy", groups: "groups", health: "world" }[VIVANT_TAB];   // equipment: the database
  if ((VIVANT.missing || []).includes(topic)) {
    const say = topic === "groups" ? w.noDataYet : w.missing(w.files[topic], OPTION_KEYS[topic]);
    vbody.innerHTML = '<section class="card"><p class="empty">' + esc(say) + "</p></section>" + (VIVANT_TAB === "health" ? liveLogCard(w) : "");
    if (VIVANT_TAB === "health") showLiveLog(w);
  } else ({ population: vivantPopulation, monde: vivantMonde, economy: vivantEconomy, enchanters: vivantEnchanters, equipment: vivantEquipment, groups: vivantGroups, loot: vivantLoot, health: vivantHealth })[VIVANT_TAB](vbody, w);
  if (VIVANT_TAB === "health") {           // the world's journal, under the health of the world (6 tabs became 5)
    vbody.insertAdjacentHTML("beforeend", capitalsCard(w) + (PUBLIC ? "" : '<div id="vvEvents"></div>'));
    if (!PUBLIC) vivantEvents(document.getElementById("vvEvents"), w);
  }
  restoreFolds(vbody);
  const q = document.getElementById("vvLogQ");
  if (q && typing) { q.focus(); q.setSelectionRange(q.value.length, q.value.length); }
}

function topicError(data) { return data && data.error ? '<div class="banner">' + esc(data.error) + "</div>" : ""; }

function vivantPopulation(body, w) {
  const d = VIVANT.world || {};
  const zones = d.zones || [], acts = d.activities || {}, h = d.health || {};
  const capitals = zones.filter(z => z.capital).reduce((s, z) => s + z.bots, 0);
  // world.json "everyone" (SquidBot d2ce3948): players, alts and random bots together; the other fields count random bots only.
  const ev = d.everyone && d.everyone.total ? d.everyone : null;
  const all = m => (m ? (m.players || 0) + (m.alts || 0) + (m.bots || 0) : 0);
  const at = k => all(ev && ev.places && ev.places[k]);
  const total = ev ? all(ev.total) : 0;
  const head = ev ? [[w.allChars, num(total), w.split(num(ev.total.players || 0), num(ev.total.alts || 0), num(ev.total.bots || 0))],
      [w.players, num(ev.total.players || 0), num(ev.total.alts || 0) + " alts"],
      [w.inCapitals, num(at("capital")), Math.round(at("capital") / Math.max(1, total) * 100) + " %"],
      [w.busy, num(at("dungeon") + at("raid")), at("raid") ? w.raidPart(num(at("raid"))) : ""]]
    : [[w.online, num(d.online), ""], [w.players, num(d.players), ""],
      [w.inCapitals, num(capitals), Math.round(capitals / Math.max(1, d.online) * 100) + " %"], [w.busy, num(acts.dungeon), ""]];
  const bgCount = ev ? at("battleground") + at("arena") : zones.filter(z => BG_MAPS.has(z.map)).reduce((s, z) => s + z.bots, 0);
  const whoRow = (label, m) => "<tr><td>" + esc(label) + '</td><td class="r">' + num((m || {}).players || 0) + '</td><td class="r">' + num((m || {}).alts || 0) +
    '</td><td class="r">' + num((m || {}).bots || 0) + '</td><td class="r"><strong>' + num(all(m)) + "</strong></td></tr>";
  const everyoneCard = !ev ? "" : '<section class="card"><h2>' + esc(w.everyone) + '</h2><p class="meta">' + esc(w.everyoneHelp) +
    '</p><div class="scroll"><table><thead><tr><th></th>' + w.whoCols.map(c => '<th class="r">' + esc(c) + "</th>").join("") + "</tr></thead><tbody>" +
    ["arena", "battleground", "raid", "dungeon", "capital", "world"].filter(k => at(k)).map(k => whoRow(w.place[k], ev.places[k])).join("") +
    (ev.factions ? whoRow(w.alliance, ev.factions.alliance) + whoRow(w.horde, ev.factions.horde) : "") + whoRow(w.whoCols[3], ev.total) + "</tbody></table></div></section>";
  body.innerHTML = topicError(d) + vivantFigures(head.concat([
    h.stuck ? [w.stuck, num(h.stuck.length), ""] : [stuckLabel(w, (stuckDay() || {}).since), (stuckDay() || {}).count || "–", stuckDay() ? (stuckDay().journal ? w.fromEvents : "") : w.soon],
    [w.inBg, num(bgCount), acts.pvp == null || ev ? "" : w.pvpAll(num(acts.pvp))]])) + everyoneCard + levelingCard(w, d.leveling) +
    '<div class="grid two"><section class="card"><h2>' + esc(w.zones) + '</h2><div id="vvZones"></div></section>' +
    '<section class="card"><h2>' + esc(w.activities) + '</h2><div class="splits" id="vvActFamilies"></div>' +
    fold("acts", w.actDetail, '<div class="splits" id="vvActs"></div>') +
    '<h2 class="later">' + esc(w.capitals) + '</h2><div class="splits" id="vvCaps"></div>' +
    fold("souls", w.settingsLike, '<h2 class="later">' + esc(w.souls) + '</h2><div class="splits" id="vvSouls"></div>' +
      '<h2 class="later">' + esc(w.surnames) + '</h2><div id="vvSurname"></div>') + "</section></div>";
  const sides = z => { const f = z.faction || {}; return f.alliance == null && f.horde == null ? "" : w.alliance + " " + num(f.alliance || 0) + " · " + w.horde + " " + num(f.horde || 0); };
  if (d.leveling && document.getElementById("vvHourly")) levelCharts(w, d.leveling);
  dayLines(document.getElementById("vvLevelDays"), w, (VIVANT.gear || {}).days, [["p90", "var(--gold-bright)"], ["p50", "var(--gold)"], ["p10", "#c96b3a"]]
    .map(l => ({ name: l[0], colour: l[1], get: p => p[l[0]] })), w.levelDays, 30);
  if (ev && ev.zones && ev.zones.length)
    rankedList(document.getElementById("vvZones"), ev.zones.map(z => ({ name: z.name || "#" + z.zone, n: all(z), capital: z.capital,
      who: w.split(num(z.players || 0), num(z.alts || 0), num(z.bots || 0)) })).sort((a, b) => b.n - a.n),
      { value: r => r.n, unit: "", line2: r => [r.capital ? w.capital : "", r.who].filter(Boolean).join(" · ") });
  else rankedList(document.getElementById("vvZones"), zones.map(z => ({ name: z.name || "#" + z.zone, bots: z.bots, capital: z.capital, sides: sides(z) })),
    { value: r => r.bots, unit: "bots", line2: r => [r.capital ? w.capital : "", r.sides].filter(Boolean).join(" · ") });
  const caps = zones.filter(z => z.capital), capHost = document.getElementById("vvCaps");
  if (!caps.length) capHost.innerHTML = '<p class="empty">' + esc(w.noCapital) + "</p>";
  else splitBar(capHost, caps.map((z, i) => ({ label: z.name || "#" + z.zone, count: z.bots,
    color: ["var(--gold)", "var(--horde)", "#7d9cc4", "#c96b3a", "var(--accent)", "#b36df2"][i % 6] })));
  // 14 activities read better as 6 families; the 14 stay one click away (the user's cleanup, 24/11: folded, nothing removed).
  const families = {};
  for (const k of Object.keys(acts)) { const f = ACT_FAMILY[k] || "rest"; families[f] = (families[f] || 0) + (acts[k] || 0); }
  splitBar(document.getElementById("vvActFamilies"), Object.keys(families).filter(f => families[f]).sort((a, b) => families[b] - families[a])
    .map(f => ({ label: w.actFamily[f], count: families[f], color: FAMILY_COLORS[f] })));
  splitBar(document.getElementById("vvActs"), Object.keys(acts).filter(k => acts[k]).sort((a, b) => acts[b] - acts[a]).map(k => ({ label: w.act[k] || k, count: acts[k], color: ACT_COLORS[k] || "var(--gold)" })));
  const souls = d.souls, soulHost = document.getElementById("vvSouls");
  if (!souls) soulHost.innerHTML = '<p class="empty">' + esc((VIVANT.demo || []).includes("world") ? w.soonL1 : w.soulsOff) + "</p>";
  else splitBar(soulHost, Object.keys(SOUL_COLORS).map(k => ({ label: w.soul[k], count: souls[k] || 0, color: SOUL_COLORS[k] })));
  const sn = d.surname, snHost = document.getElementById("vvSurname");
  if (!sn) { snHost.innerHTML = '<p class="empty">' + esc(w.soonL1) + "</p>"; return; }
  const help = w.surnameHelp[sn.mode];
  snHost.innerHTML = '<div class="tabs" aria-label="' + esc(w.surnames) + '">' + w.surnameMode.map((label, mode) =>
    '<button type="button" disabled aria-selected="' + (mode === sn.mode) + '">' + esc(label) + "</button>").join("") + "</div>" +
    '<p class="meta">' + esc(typeof help === "function" ? help(sn.list_size || 0) : help) + "</p>" +
    (sn.mode === 2 && sn.top && sn.top.length ? '<p class="meta"><strong>' + esc(w.mostWorn) + '</strong></p><div id="vvSurnameTop"></div>' : "");
  if (sn.mode === 2 && sn.top && sn.top.length) rankedList(document.getElementById("vvSurnameTop"), sn.top.slice().sort((a, b) => b.bots - a.bots),
    { value: r => r.bots, unit: "bots", line2: () => "" });
}

const DAY = 86400;
const OPTION_KEYS = { world: "AiPlayerbot.CoaLive.DataFile.Enable", economy: "AiPlayerbot.CoaEconomy.DataFile.Enable",
  monde: "AiPlayerbot.CoaWorld.StateFile.Enable", events: "AiPlayerbot.CoaWorld.Events.Enable" };
// Battlegrounds and arenas (map ids): world.json counts their bots under "pvp", never under "dungeon".
const BG_MAPS = new Set([30, 489, 529, 566, 607, 628, 559, 562, 572, 617, 618]);
const recentEvents = (kinds, span) => (VIVANT.events || []).filter(e => kinds.includes(e.kind) && (!span || Date.now() / 1000 - e.at < span));
// Stuck bots over 24 h: CoA World's own count (monde.json) when it writes one; the 200 journal lines cover only minutes on a big realm.
function stuckDay() {
  const rec = !(VIVANT.demo || []).includes("monde") && VIVANT.monde && VIVANT.monde.recovery_24h;
  if (rec) return { count: num(rec.stuck), journal: false, since: rec.since, events: rec.stuck_events };
  return VIVANT.events ? { count: num(recentEvents(["stuck"], DAY).length), journal: true } : null;
}

// "Stuck, 24 h", or "since 16:32" while the server has run less than a day (monde.json recovery_24h.since).
const stuckLabel = (w, since, other) => since && since > Date.now() / 1000 - DAY + 60 ?
  (other ? w.unstuckSince : w.stuckSince)(new Date(since * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })) : (other ? w.unstuck24 : w.stuck24);

const cityName = key => String(key || "").replace(/(^|[_-])(\w)/g, (m, sep, c) => (sep ? " " : "") + c.toUpperCase());

// XP catch-up (CoA SquidBot, world.json "leveling"): the players' front, the random bots by level, the hourly percentiles.
function levelingCard(w, lv) {
  if (!lv) return "";
  const bots = lv.bots || [];
  const pct = q => { const total = bots.reduce((a, b) => a + b, 0); let run = 0; for (let i = 0; i < bots.length; i++) { run += bots[i]; if (run >= total * q) return i + 1; } return 0; };
  const top = Math.max(1, ...bots);
  const bars = bots.map((n, i) => '<i title="' + esc((lang === "fr" ? "niveau " : "level ") + (i + 1) + " : " + num(n) + " bots") + '" style="height:' +
    (n ? Math.max(4, Math.sqrt(n / top) * 100) : 0) + '%"></i>').join("");
  return '<section class="card"><h2>' + esc(w.leveling) + '</h2><p class="meta"><strong>' + esc(lv.catchUp ? w.catchOn : w.catchOff) + "</strong>" +
    (lv.catchUp ? " · " + esc(lv.front ? w.frontIs(lv.front, num(lv.humans || 0)) : w.noFront(num(lv.humans || 0))) : "") +
    (lv.surveyedAt ? " · " + esc(w.surveyed(ago(lv.surveyedAt))) : "") + "</p>" +
    '<p class="meta">' + esc(w.byLevel) + " · " + esc(w.pcts(pct(.1), pct(.5), pct(.9))) + " · " + esc(w.spreadOnStats) + "</p>" +
    '<h2 class="later">' + esc(w.hourlyTitle) + '</h2><div class="chart" id="vvHourly"></div>' +
    '<h2 class="later">' + esc(w.levelDays) + '</h2><div class="chart" id="vvLevelDays"></div></section>';
}

function levelCharts(w, lv) {
  const host = document.getElementById("vvHourly"), pts = (lv.hourly || []).slice().sort((a, b) => a.at - b.at);
  if (pts.length < 2) { host.innerHTML = '<p class="empty">' + esc(w.hourlyWait) + "</p>"; return; }
  const W0 = 640, H0 = 180, L = 30, R = 8, T = 8, B = 22;
  const lines = [["p90", "var(--gold-bright)"], ["p50", "var(--gold)"], ["p10", "#c96b3a"], ["front", "var(--accent)"]];
  const vals = pts.flatMap(p => lines.map(l => p[l[0]]).filter(v => v));
  const lo = Math.max(1, Math.min(...vals) - 2), hi = Math.max(...vals) + 1;
  const x = i => L + (W0 - L - R) * i / (pts.length - 1), y = v => T + (H0 - T - B) * (1 - (v - lo) / Math.max(1, hi - lo));
  const path = key => pts.map((p, i) => p[key] ? (i && pts[i - 1][key] ? "L" : "M") + x(i).toFixed(1) + " " + y(p[key]).toFixed(1) : "").join(" ");
  const hh = t => new Date(t * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  host.innerHTML = '<svg viewBox="0 0 ' + W0 + " " + H0 + '" role="img" aria-label="' + esc(w.hourlyTitle) + '" style="width:100%;height:auto">' +
    [lo, Math.round((lo + hi) / 2), hi].map(v => '<line x1="' + L + '" x2="' + (W0 - R) + '" y1="' + y(v) + '" y2="' + y(v) + '" stroke="var(--hairline)"/><text x="' + (L - 4) +
      '" y="' + (y(v) + 4) + '" text-anchor="end" font-size="10" fill="var(--text-muted)">' + v + "</text>").join("") +
    lines.map(l => '<path d="' + path(l[0]) + '" fill="none" stroke="' + l[1] + '" stroke-width="2"' + (l[0] === "front" ? ' stroke-dasharray="5 4"' : "") + "/>").join("") +
    '<text x="' + L + '" y="' + (H0 - 6) + '" font-size="10" fill="var(--text-muted)">' + hh(pts[0].at) + '</text><text x="' + (W0 - R) + '" y="' + (H0 - 6) +
    '" text-anchor="end" font-size="10" fill="var(--text-muted)">' + hh(pts[pts.length - 1].at) + "</text></svg>" +
    '<p class="meta">' + lines.map(l => '<span style="color:' + l[1] + '">■</span> ' + esc(l[0] === "front" ? w.front : l[0])).join(" &nbsp; ") + "</p>";
}

function vivantMonde(body, w) {
  const d = VIVANT.monde || {};
  const inv = d.invasions || [], rush = d.rushes || [], guilds = d.guilds || [], gorders = d.guild_orders || (VIVANT.world || {}).guild_orders || [];
  const rec = d.recovery_24h || { stuck: recentEvents(["stuck"], DAY).length, unstuck: recentEvents(["unstuck"], DAY).length, events: true };
  const firsts = d.server_firsts && d.server_firsts.length ? d.server_firsts.map(f => ({ at: f.at, text: f.what + (f.guild ? " <" + f.guild + ">" : ""), bot: f.by }))
    : recentEvents(["server_first"]).map(e => ({ at: e.at, text: e.text, bot: e.bot }));
  const clock = t => new Date(t * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  const when = x => x.state === "announced" ? w.announced + (x.starts ? " · " + w.starts + " " + clock(x.starts) : "")
    : (x.since ? w.since + " " + ago(x.since) : "") + (x.ends ? " · " + w.ends + " " + clock(x.ends) : "");
  const bits = list => list.filter(Boolean).map(esc).join(" · ");
  const now = inv.map(i => '<div class="zone-row"><div><strong>' + esc(w.kind.invasion) + " · " + esc(i.name || "#" + i.zone) + (i.site ? " (" + esc(i.site) + ")" : "") +
      '</strong><div class="meta">' + bits([i.kind, i.level ? w.level + " " + i.level : "", i.wave ? w.wave + " " + i.wave : "", when(i)]) +
      '</div></div><div class="meta">' + count(i.bots) + " bots</div></div>")
    .concat(rush.map(r => '<div class="zone-row"><div><strong>' + esc(w.kind.rush) + " · " + esc(r.what || "") + " · " + esc(r.area || r.name || "#" + r.zone) +
      '</strong><div class="meta">' + bits([r.area && r.name ? r.name : "", r.level ? w.level + " " + r.level : "", r.nodes != null ? r.nodes + " " + w.nodes : "", when(r)]) +
      '</div></div><div class="meta">' + count(r.bots) + " bots</div></div>")).join("");
  const queue = guilds.some(g => g.orders_open != null);   // CoA World serves an order at once: no queue, orders_open null
  const guildRows = guilds.slice().sort((a, b) => (b.online || 0) - (a.online || 0)).map(g => "<tr><td>&lt;" + esc(g.name) + '&gt;</td><td class="r">' + count(g.members) +
    '</td><td class="r">' + count(g.bots) + '</td><td class="r">' + count(g.online) + '</td><td class="r">' + money(g.bank_gold) +
    (queue ? '</td><td class="r">' + count(g.orders_open) : "") + "</td></tr>").join("");
  const orderRows = gorders.slice().sort((a, b) => b.at - a.at).map(o => "<tr><td>" + qualityName(o.name || "#" + o.item, o.quality) + " × " + count(o.count) +
    '<div class="meta">&lt;' + esc(o.guild) + "&gt;" + (o.by ? " · " + esc(w.servedBy) + " " + esc(o.by) : "") + "</div></td><td>" + esc(w.guildOrderState[o.state] || o.state) +
    '</td><td class="r meta">' + esc(ago(o.at)) + "</td></tr>").join("");
  const line = e => '<tr><td class="meta">' + esc(ago(e.at)) + "</td><td>" + (e.bot ? "<strong>" + esc(e.bot) + "</strong> " : "") + esc(e.text) + "</td></tr>";
  const raid = d.capital_raid && d.capital_raid.running;
  const raidRow = !raid ? "" : '<div class="zone-row"><div><strong>' + esc(w.raid) + " · " + esc(cityName(raid.city)) + " · " +
    esc(raid.attackers === "horde" ? w.horde : w.alliance) + '</strong><div class="meta">' +
    bits([w.raidPhase[raid.phase] || raid.phase, raid.steps ? w.stepOf(raid.step, raid.steps) : "", w.raidLine(num(raid.bots || 0), num(raid.defenders || 0)),
      raid.phase === "assault" && raid.kingHealthPct != null ? w.king(raid.kingHealthPct) : "",
      raid.phase === "gathering" && raid.assaultAt ? w.assaultAt + " " + clock(raid.assaultAt) : "", raid.endsAt ? w.ends + " " + clock(raid.endsAt) : ""]) +
    "</div></div></div>";
  const lastFew = recentEvents(["invasion", "rush", "guild", "server_first"]).slice(0, 15).map(e => '<tr><td class="meta">' + esc(ago(e.at)) +
    '</td><td><span style="color:' + (KIND_COLORS[e.kind] || "var(--text-muted)") + '">' + esc(w.kind[e.kind] || e.kind) + "</span></td><td>" +
    (e.bot ? "<strong>" + esc(e.bot) + "</strong> " : "") + esc(e.text) + "</td></tr>").join("");
  const table = (head, rows, why) => rows ? '<div class="scroll"><table>' + (head ? "<thead><tr>" + head + "</tr></thead>" : "") + "<tbody>" + rows + "</tbody></table></div>"
    : '<p class="empty">' + esc(why) + "</p>";
  body.innerHTML = topicError(d) + vivantFigures([[w.invasionsNow, num(inv.length), raid ? w.raid + " · " + (w.raidPhase[raid.phase] || raid.phase) : ""], [w.rushesNow, num(rush.length), ""], [w.guilds, num(guilds.length), ""],
    [w.guildOrders, num(gorders.length), w.sinceStart],
    [stuckLabel(w, rec.since), count(rec.stuck), rec.events ? w.fromEvents : rec.stuck_events != null ? w.detections(num(rec.stuck_events)) : ""],
    [stuckLabel(w, rec.since, true), count(rec.unstuck), rec.events ? w.fromEvents : rec.unstuck_events != null ? w.detections(num(rec.unstuck_events)) : ""]]) +
    '<div class="grid two"><section class="card"><h2>' + esc(w.happening) + "</h2>" + (raidRow + now || '<p class="empty">' + esc(w.nothingNow) + "</p>") + "</section>" +
    '<section class="card"><h2>' + esc(w.firsts) + "</h2>" + table("", firsts.slice(0, 12).map(line).join(""), w.noFirst) + "</section></div>" +
    '<div class="grid two"><section class="card"><h2>' + esc(w.guilds) + "</h2>" + table("<th></th><th class=\"r\">" + esc(w.members) + '</th><th class="r">' + esc(w.botsOnline) + '</th><th class="r">' +
      esc(w.onlineCol) + '</th><th class="r">' + esc(w.bank) + "</th>" + (queue ? '<th class="r">' + esc(w.openOrders) + "</th>" : ""), guildRows, w.noGuild) + "</section>" +
    '<section class="card"><h2>' + esc(w.guildOrders) + "</h2>" + table("", orderRows, w.noGuildOrder) + "</section></div>" +
    '<section class="card"><h2>' + esc(w.highlights) + "</h2>" + table("", lastFew, w.noHighlight) + "</section>";
}

const PROFESSIONS = { 164: "Blacksmithing", 165: "Leatherworking", 171: "Alchemy", 182: "Herbalism", 185: "Cooking", 186: "Mining",
  197: "Tailoring", 202: "Engineering", 333: "Enchanting", 356: "Fishing", 393: "Skinning", 755: "Jewelcrafting", 773: "Inscription", 129: "First Aid" };
const money = v => (v === null || v === undefined ? "–" : coins(v));
const count = v => (v === null || v === undefined ? "–" : num(v));

function vivantEconomy(body, w) {
  // Nulls are real: gold before the first query, prices without buyouts, bands without Market.Enable.
  const d = VIVANT.economy || {};
  const cats = d.categories || [], orders = d.orders || [], crafts = d.crafts_24h || [], sales = d.top_sales_24h || [];
  const known = cats.filter(c => c.volume_24h !== null && c.volume_24h !== undefined);
  const sold = known.length ? known.reduce((s, c) => s + c.volume_24h, 0) : null, crafted = crafts.reduce((s, c) => s + (c.count || 0), 0);
  const className = c => c.name || (SW().mkClass[c.class] || "#" + c.class);
  const band = c => (c.low === null && c.usual === null && c.high === null) || c.low === undefined ? "–" : money(c.low) + " · " + money(c.usual) + " · " + money(c.high);
  const catRows = cats.map(c => "<tr><td>" + esc(className(c)) + '</td><td class="r">' + count(c.auctions) + '</td><td class="r">' + money(c.avg) +
    '</td><td class="r meta">' + band(c) + '</td><td class="r">' + count(c.volume_24h) + "</td></tr>").join("");
  const salesRows = sales.map(s => "<tr><td>" + qualityName(s.name || "#" + s.item, s.quality) + '</td><td class="r">' + num(s.count) +
    '</td><td class="r">' + money(s.gold) + "</td></tr>").join("");
  const craftRows = crafts.map(c => "<tr><td>" + qualityName(c.name || "#" + c.item, c.quality) + '<div class="meta">' + esc(PROFESSIONS[c.skill] || c.skill) +
    '</div></td><td class="r">' + num(c.count) + '</td><td class="r">' + money(c.profit) + "</td></tr>").join("");
  const orderRows = orders.map(o => "<tr><td>" + qualityName(o.name || "#" + o.item, o.quality) + '<div class="meta">' + esc(w.by) + " " + esc(o.bot) + " · " +
    esc(w.forWhom) + " " + esc(o.buyer) + '</div></td><td class="r">' + (o.state === "refused" && !o.price ? "–" : money(o.price)) + '</td><td class="order-' + esc(o.state) + '">' + esc(w.orderState[o.state] || o.state) +
    '</td><td class="r meta">' + esc(ago(o.at)) + "</td></tr>").join("");
  const refused = orders.filter(o => o.state === "refused").length;
  const smeltRows = (d.smelt_24h || []).map(r => "<tr><td>" + qualityName(r.name || "#" + r.item, r.quality) + '</td><td class="r">' + count(r.count) + "</td></tr>").join("");
  const deRow = (r, from) => "<tr><td>" + qualityName(r.name || "#" + r.item, r.quality) + (r.from ? '<div class="meta">' + esc(from(num(r.from))) + "</div>" : "") +
    '</td><td class="r">' + count(r.count) + "</td></tr>";
  const deRows = (d.disenchant_24h || []).map(r => deRow(r, w.fromItems)).concat((d.prospect_24h || []).map(r => deRow(r, w.fromOre))).join("");
  const pairs = rows => '<div class="scroll"><table><tbody>' + rows.map(p => "<tr><td>" + esc(p[0]) + '</td><td class="r">' + p[1] + "</td></tr>").join("") + "</tbody></table></div>";
  const c = d.clock, a = d.ahbot_24h;
  const clockHtml = !c ? '<p class="empty">' + esc(w.soon) + "</p>" : '<p class="meta">' + esc(c.enabled ? w.clockOn : w.clockOff) + "</p>" +
    pairs([[w.offlineAdded, c.offline_added_s == null ? "–" : duration(c.offline_added_s / 60) + " h"], [w.resumed, count(c.resumed)], [w.soldClock, count(c.sold_24h)],
      [w.expired, count(c.expired_24h)], [w.relisted, count(c.relisted_24h)]]);
  const ahHtml = !a ? '<p class="empty">' + esc(w.soon) + "</p>" :
    pairs([[w.listed, count(a.listed)], [w.bought, count(a.bought)], [w.goldIn, money(a.gold_in)], [w.goldOut, money(a.gold_out)]]);
  const table = (head, rows, why) => rows ? '<div class="scroll"><table><thead><tr>' + head + "</tr></thead><tbody>" + rows + "</tbody></table></div>"
    : '<p class="empty">' + esc(why) + "</p>";
  // CoA Economy 3.1 says which features are on ("features"): "needs …" only for one that is off; a 3.0 file keeps the old text.
  const f = d.features, why = (key, option) => f && typeof f[key] === "boolean" && f[key] ? w.nothing24 : w.needs(option);
  const share = d.gold_bots !== null && d.gold_bots !== undefined && d.gold_circulating ? Math.round(d.gold_bots / d.gold_circulating * 100) + " %" : "";
  body.innerHTML = topicError(d) + vivantFigures([[w.auctions, count(d.auctions), ""],
    [w.goldAll, money(d.gold_circulating), d.gold_circulating === null ? w.goldWait : ""], [w.goldBots, money(d.gold_bots), share],
    [w.sold24, count(sold), sold === null ? why("market", "Market.Enable") : ""], [w.crafted24, num(crafted), ""],
    [w.ordersTile, num(orders.length), refused ? w.refusedN(refused) : ""]]) +
    '<section class="card"><h2>' + esc(w.categories) + "</h2>" + table("<th>" + esc(w.cat) + '</th><th class="r">' + esc(w.auctions) + '</th><th class="r">' +
      esc(w.avg) + '</th><th class="r">' + esc(w.band) + '</th><th class="r">' + esc(w.volume) + "</th>", catRows, w.noAuction) + "</section>" +
    '<div class="grid two"><section class="card"><h2>' + esc(w.topSales) + "</h2>" + table("<th>" + esc(w.item) + '</th><th class="r">' + esc(w.qty) +
      '</th><th class="r">' + esc(w.gold) + "</th>", salesRows, why("market", "Market.Enable")) + "</section>" +
    '<section class="card"><h2>' + esc(w.crafts) + "</h2>" + table("<th>" + esc(w.item) + '</th><th class="r">' + esc(w.qty) + '</th><th class="r">' +
      esc(w.profit) + "</th>", craftRows, why("artisans", "Artisans")) + "</section></div>" +
    '<div class="grid two"><section class="card"><h2>' + esc(w.orders) + "</h2>" + table("<th>" + esc(w.item) + '</th><th class="r">' + esc(w.gold) +
      "</th><th></th><th></th>", orderRows, why("craft_orders", "CraftOrders")) + "</section>" +
    '<section class="card"><h2>' + esc(w.auctionsWeek) + '</h2><div class="chart" id="vvAh"></div></section></div>' +
    buysCard(w) +
    '<section class="card"><h2>' + esc(w.goldDays) + '</h2><div class="chart" id="vvGoldDays"></div></section>' +
    fold("eco", w.details, '<div class="grid two"><section class="card"><h2>' + esc(w.smelt) + "</h2>" + (d.smelt_24h == null ? '<p class="empty">' + esc(w.soon) + "</p>" :
      table("<th>" + esc(w.item) + '</th><th class="r">' + esc(w.qty) + "</th>", smeltRows, w.needs("Materials"))) + "</section>" +
    '<section class="card"><h2>' + esc(w.disenchant) + "</h2>" + (d.disenchant_24h == null ? '<p class="empty">' + esc(w.soon) + "</p>" :
      table("<th>" + esc(w.item) + '</th><th class="r">' + esc(w.qty) + "</th>", deRows, w.needs("Materials"))) + "</section></div>" +
    '<div class="grid two"><section class="card"><h2>' + esc(w.clock) + "</h2>" + clockHtml + "</section>" +
    '<section class="card"><h2>' + esc(w.ahbot) + "</h2>" + ahHtml + "</section></div>", true);
  lineChart(document.getElementById("vvAh"), d.history || [], { value: p => p.auctions, label: w.auctionsWeek, unit: "" });
  dayLines(document.getElementById("vvGoldDays"), w, (VIVANT.gear || {}).days, [{ name: w.botsGold, colour: "var(--gold)",
    get: p => p.gold === undefined || p.gold === null ? null : Math.round(p.gold / 10000) }], w.goldDays + " (g)", 30);
}

// Dungeon Clear's finished runs (runs.jsonl lines: camelCase, times in ms), newest first.
function lastRunsCard(w, runs) {
  const label = r => esc(r.dungeonName || r.dungeon) + (r.difficulty ? ' <span class="meta">' + esc(w.difficulty[r.difficulty] || "") + "</span>" : "");
  const rows = runs.map(r => "<tr><td>" + label(r) + '<div class="meta">' + esc((r.comp || []).map(c => c.name).concat(r.players || []).join(", ")) +
    (r.parts > 1 ? " · " + esc(w.parts(r.parts)) : "") + "</div></td><td>" + esc(w.result[r.result] || r.result) + ' <span class="meta">' + r.bossesKilled + "/" + r.bossesTotal +
    '</span></td><td class="r">' + duration(r.durationS) + '</td><td class="r">' + (r.wipes || 0) + '</td><td class="r meta">' + esc(ago(r.endedAtMs / 1000)) + "</td></tr>").join("");
  return '<section class="card"><h2>' + esc(w.lastRuns) + '</h2><div class="scroll"><table><tbody>' + rows + "</tbody></table></div></section>";
}

// Progression, above the tabs: the figures that say how far the world went, each from where it already is.
function progressStrip(w) {
  const g = VIVANT.gear || {}, eco = VIVANT.economy || {}, grp = VIVANT.groups || {}, lv = (VIVANT.world || {}).leveling, ench = (VIVANT.hourly || {}).enchanters;
  const hhmm = t => new Date(t * 1000).toLocaleString([], { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
  let median = "–";
  if (lv && lv.bots && lv.bots.length) {
    const total = lv.bots.reduce((a, b) => a + b, 0);
    let run = 0;
    for (let i = 0; i < lv.bots.length; i++) { run += lv.bots[i]; if (run >= total / 2) { median = i + 1; break; } }
  }
  const real = grp.real && grp.real.today, sim = grp.sim && grp.sim.today;
  const runs = real || sim ? num(((real && real.runs) || 0) + ((sim && sim.runs) || 0)) : "–";
  const money = v => (v === null || v === undefined ? "–" : coins(v));
  return '<section class="card progress-strip"><h2>' + esc(w.progress) + "</h2>" + vivantFigures([
    [w.maxLevel, g.maxLevel ?? "–", g.maxSince ? w.maxSince(hhmm(g.maxSince)) : ""],
    [w.medianLevel, median, ""],
    [w.dungeonsToday, runs, sim && real ? w.realSim(num(real.runs || 0), num(sim.runs || 0)) : ""],
    // Before the first survey there is no figure yet, and no reason to blame the setting; after it, the setting
    // read in the realm's worldserver.conf says whether the games are kept at all.
    [w.bgPlayed, g.bgToday === null || g.bgToday === undefined ? "–" : num(g.bgToday),
      !g.at || (g.bgToday !== null && g.bgToday !== undefined) ? "" : (VIVANT.hourly || {}).storeStatistics === "1" ? w.bgUnread : w.bgStore],
    [w.enchantsHour, ench ? num(ench.enchanted) : "–", ench ? w.hourlyAt(hhmm(ench.at)) : ""],
    [w.botsGold, money(eco.gold_bots), ""],
    [w.auctionsNow, eco.auctions === null || eco.auctions === undefined ? "–" : num(eco.auctions), ""]]) + "</section>";
}

// The random bots' equipment (webapp/gear.py: the database, once an hour), by band of 10 levels, and its daily curve.
function vivantEquipment(body, w) {
  const g = VIVANT.gear || {};
  const bands = g.bands || [];
  const head = '<section class="card"><h2>' + esc(w.gearTitle) + "</h2>";
  if (!g.at) {
    body.innerHTML = head + '<p class="empty">' + esc(g.error ? w.gearFail(g.error) : w.gearFirst) + "</p></section>";
    return;
  }
  const sum = (key, weight) => bands.reduce((n, b) => n + (b[key] || 0) * (weight ? b[weight] || 0 : 1), 0);
  const bots = sum("bots"), items = sum("items");
  const avg = (key, weight) => { const total = sum(weight); return total ? sum(key, weight) / total : null; };
  const pct = v => v === null || v === undefined ? "–" : (Math.round(v * 10) / 10) + " %";
  const qualityBar = q => {
    const total = Object.values(q || {}).reduce((a, b) => a + b, 0) || 1;
    return '<div class="qbar">' + Object.keys(q || {}).sort().map(k => '<i style="width:' + (q[k] / total * 100) + "%;background:" + (QUALITY_COLORS[k] || "#888") +
      '" title="' + esc((w.qualityNames[k] || k) + " : " + num(q[k]) + " (" + Math.round(q[k] / total * 100) + " %)") + '"></i>').join("") + "</div>";
  };
  const rows = bands.map(b => "<tr><td>" + b.from + "-" + b.to + '</td><td class="r">' + num(b.bots) + '</td><td class="r">' + (b.level ?? "–") +
    '</td><td class="r">' + (b.ilvl ?? "–") + '</td><td class="r">' + pct(b.empty) + "</td><td>" + qualityBar(b.quality) + '</td><td class="r">' + pct(b.self) +
    '</td><td class="r">' + pct(b.other) + '</td><td class="r">' + pct(b.ench) + "</td></tr>").join("");
  body.innerHTML = vivantFigures([
    [w.gearBots, num(bots), w.gearAt(ago(g.at))],
    [w.gearIlvl, items ? (Math.round(avg("ilvl", "items") * 10) / 10) : "–", ""],
    [w.gearEmpty, pct(avg("empty", "bots")), ""],
    [w.gearSelf, pct(avg("self", "items")), ""],
    [w.gearOther, pct(avg("other", "items")), ""],
    [w.gearEnch, pct(avg("ench", "items")), ""]]) +
    head + (rows ? '<div class="scroll"><table><thead><tr>' + w.gearHead.map((h, i) => "<th" + (i && i !== 5 ? ' class="r"' : "") + ">" + esc(h) + "</th>").join("") +
      "</tr></thead><tbody>" + rows + "</tbody></table></div>" : '<p class="empty">' + esc(w.gearNone) + "</p>") +
    '<p class="meta">' + esc(w.gearNote) + "</p>" + (g.error ? '<p class="meta bad-text">' + esc(w.gearFail(g.error)) + "</p>" : "") + "</section>" +
    '<section class="card"><h2>' + esc(w.gearCurve) + '</h2><div class="tabs" role="tablist">' + Object.keys(w.gearMetric).map(k =>
      '<button type="button" data-gmetric="' + k + '" aria-selected="' + (k === GEAR_METRIC) + '">' + esc(w.gearMetric[k]) + "</button>").join("") +
    '</div><div class="chart" id="vvGear"></div></section>';
  gearChart(w, g.days || []);
}

let GEAR_METRIC = "ilvl";
function gearChart(w, days) {
  const keys = [...new Set(days.flatMap(d => (d.bands || []).map(b => b.band)))].sort((a, b) => a - b);
  dayLines(document.getElementById("vvGear"), w, days, keys.map(k => ({
    name: (k * 10 + 1) + "-" + (k * 10 + 10), colour: "hsl(" + (40 + k * 40) + ", 70%, 60%)",
    get: d => { const b = (d.bands || []).find(e => e.band === k); return b ? b[GEAR_METRIC] : null; } })), w.gearMetric[GEAR_METRIC]);
}
document.addEventListener("click", event => {
  const pill = event.target.closest("[data-gmetric]");
  if (!pill) return;
  GEAR_METRIC = pill.dataset.gmetric;
  renderVivant();
});

// Curves of the daily points (webapp/gear.py keeps one a day, 90 days): the last `span` days, one line per series.
function dayLines(host, w, days, series, label, span) {
  if (!host) return;
  days = (days || []).slice(-(span || 90));
  const has = v => v !== null && v !== undefined && !Number.isNaN(v);
  const vals = days.flatMap(d => series.map(s => s.get(d)).filter(has));
  if (days.length < 2 || !vals.length) { host.innerHTML = '<p class="empty">' + esc(w.gearCurveWait) + "</p>"; return; }
  const W0 = 640, H0 = 200, L = 40, R = 8, T = 8, B = 22;
  const lo = Math.max(0, Math.min(...vals) - 1), hi = Math.max(...vals) + 1;
  const x = i => L + (W0 - L - R) * i / (days.length - 1), y = v => T + (H0 - T - B) * (1 - (v - lo) / Math.max(1, hi - lo));
  const path = s => { let pen = "M"; return days.map((d, i) => { const v = s.get(d); if (!has(v)) { pen = "M"; return ""; } const p = pen + x(i).toFixed(1) + " " + y(v).toFixed(1); pen = "L"; return p; }).join(" "); };
  const tick = v => Math.round(v * 10) / 10;
  host.innerHTML = '<svg viewBox="0 0 ' + W0 + " " + H0 + '" role="img" aria-label="' + esc(label || "") + '" style="width:100%;height:auto">' +
    [lo, (lo + hi) / 2, hi].map(v => '<line x1="' + L + '" x2="' + (W0 - R) + '" y1="' + y(v) + '" y2="' + y(v) + '" stroke="var(--hairline)"/><text x="' + (L - 4) +
      '" y="' + (y(v) + 4) + '" text-anchor="end" font-size="10" fill="var(--text-muted)">' + tick(v) + "</text>").join("") +
    series.map(s => '<path d="' + path(s) + '" fill="none" stroke="' + s.colour + '" stroke-width="2"/>').join("") +
    days.map((d, i) => series.map(s => has(s.get(d)) ? '<circle cx="' + x(i).toFixed(1) + '" cy="' + y(s.get(d)).toFixed(1) + '" r="2.5" fill="' + s.colour + '"><title>' +
      esc(d.day + " · " + s.name + " : " + tick(s.get(d))) + "</title></circle>" : "").join("")).join("") +
    '<text x="' + L + '" y="' + (H0 - 6) + '" font-size="10" fill="var(--text-muted)">' + esc(days[0].day) + '</text><text x="' + (W0 - R) + '" y="' + (H0 - 6) +
    '" text-anchor="end" font-size="10" fill="var(--text-muted)">' + esc(days[days.length - 1].day) + "</text></svg>" +
    (series.length > 1 ? '<p class="meta">' + series.map(s => '<span style="color:' + s.colour + '">■</span> ' + esc(s.name)).join(" &nbsp; ") + "</p>" : "");
}

function vivantGroups(body, w) {
  // Three writers: CoA SquidBot's real instance runs (world.json "groups", null before the first run),
  // CoA World's simulated dungeons and battlegrounds (monde.json, null when off), Dungeon Clear's finished runs (runs.jsonl).
  const d = VIVANT.groups || {};
  const real = d.real, sim = d.sim, bg = d.bg, dc = d.dc || [];
  const rt = (real && real.today) || {}, st = (sim && sim.today) || {}, bt = (bg && bg.today) || {};
  const fake = (VIVANT.demo || []).includes("groups") ? '<div class="banner">' + esc(w.demoTab) + "</div>" : "";
  const hhmm = t => new Date(t * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  const note = text => '<p class="empty">' + esc(text) + "</p>";
  const table = (head, rows) => '<div class="scroll"><table>' + (head ? "<thead><tr>" + head + "</tr></thead>" : "") + "<tbody>" + rows + "</tbody></table></div>";
  const name = r => esc(r.dungeonName || r.bgName || "#" + (r.map || r.dungeon || r.bg)) +
    (r.difficulty ? ' <span class="meta">' + esc(w.difficulty[r.difficulty] || "") + "</span>" : "") + (r.kind === "raid" ? ' <span class="meta">raid</span>' : "");
  const who = r => w.split(num(r.players || 0), num(r.alts || 0), num(r.bots || 0));
  const progress = (k, t) => t ? '<div class="bar" title="' + k + "/" + t + '"><i style="width:' + (k / Math.max(1, t) * 100) + '%"></i></div><div class="meta">' +
    k + "/" + t + " " + esc(w.bosses) + "</div>" : '<div class="meta">' + num(k) + " " + esc(w.bosses) + "</div>";
  const realRunning = real ? (real.running || []).map(r => '<div class="zone-row"><div><strong>' + name(r) + '</strong><div class="meta">' + esc(who(r)) +
    (r.leader ? " · " + esc(w.leader) + " " + esc(r.leader) : "") + " · " + esc(w.started) + " " + esc(ago(r.startedAt)) +
    (r.wipes ? " · " + r.wipes + " " + esc(w.wipes.toLowerCase()) : "") + "</div></div>" + progress(r.bossesKilled || 0, r.bossesTotal) + "</div>").join("") : "";
  const simRunning = sim ? (sim.running || []).map(r => '<div class="zone-row"><div><strong>' + name(r) + '</strong><div class="meta">' +
    esc([w.faction[r.faction] || r.faction, r.level ? w.level + " " + r.level : "", r.bots + " bots", w.phase[r.phase] || r.phase,
      r.endsAt ? w.ends + " " + hhmm(r.endsAt) : ""].filter(Boolean).join(" · ")) + '</div></div><div class="meta">' + (r.bosses ? num(r.bosses) + " " + esc(w.bosses) : "") +
    "</div></div>").join("") : "";
  const bgRunning = bg ? (bg.running || []).map(r => '<div class="zone-row"><div><strong>' + name(r) + '</strong><div class="meta">' +
    esc([r.levelMin ? w.level + " " + r.levelMin + "-" + r.levelMax : "", w.alliance + " " + num(r.alliance || 0) + " · " + w.horde + " " + num(r.horde || 0),
      w.phase[r.phase] || r.phase, r.endsAt ? w.ends + " " + hhmm(r.endsAt) : ""].filter(Boolean).join(" · ")) + "</div></div></div>").join("") : "";
  const byRows = real ? (real.byDungeon || []).map(b => "<tr><td>" + name(b) + '</td><td class="r">' + num(b.runs) + '</td><td class="r">' + num(b.cleared) +
    '</td><td class="r">' + num(b.wipes) + '</td><td class="r">' + (b.medianS ? duration(b.medianS) : "–") + '</td><td class="r">' + (b.bestS ? duration(b.bestS) : "–") + "</td></tr>").join("") : "";
  // CoA Bots 3.3: a finished run carries its group's average "level" (world.json groups.last[] for real runs,
  // monde.json dungeon_sim.last[] for simulated ones): runs by band of 10 levels. No level anywhere: no card.
  const bands = {};
  const band = level => { const k = Math.min(7, Math.floor((level - 1) / 10)); return bands[k] || (bands[k] = { runs: 0, cleared: 0, wipes: 0, sim: 0 }); };
  for (const r of (real && real.last) || []) {
    if (!(r.level > 0)) continue;
    const b = band(r.level); b.runs++; if (r.result === "clear") b.cleared++; b.wipes += r.wipes || 0;
  }
  for (const r of (sim && sim.last) || []) if (r.level > 0) band(r.level).sim++;
  const bandRows = Object.keys(bands).sort((a, b) => a - b).map(k => "<tr><td>" + (k * 10 + 1) + "-" + (k * 10 + 10) + '</td><td class="r">' + num(bands[k].runs) +
    '</td><td class="r">' + num(bands[k].cleared) + '</td><td class="r">' + num(bands[k].wipes) + '</td><td class="r">' + num(bands[k].sim) + "</td></tr>").join("");
  const realLast = real ? (real.last || []).map(r => "<tr><td>" + name(r) + '<div class="meta">' + esc(who(r)) + "</div></td><td>" + esc(w.result[r.result] || r.result) +
    ' <span class="meta">' + num(r.bossesKilled || 0) + (r.bossesTotal ? "/" + r.bossesTotal : "") + '</span></td><td class="r">' +
    (r.endedAt && r.startedAt ? duration(r.endedAt - r.startedAt) : "–") + '</td><td class="r">' + num(r.wipes || 0) + '</td><td class="r meta">' + esc(ago(r.endedAt)) + "</td></tr>").join("") : "";
  const simLast = sim ? (sim.last || []).map(r => "<tr><td>" + name(r) + '<div class="meta">' + num(r.bots) + ' bots</div></td><td class="r">' + num(r.bossesKilled || 0) + " " +
    esc(w.bosses) + '</td><td class="r">' + duration(r.durationS || 0) + '</td><td class="r meta">' + esc(ago(r.at)) + "</td></tr>").join("") : "";
  const bgLast = bg ? (bg.last || []).map(r => "<tr><td>" + name(r) + '<div class="meta">' + num(r.bots) + " bots" + (r.levelMin ? " · " + w.level + " " + r.levelMin + "-" + r.levelMax : "") +
    "</div></td><td>" + esc(r.winner ? w.won(r.winner === "alliance" ? w.alliance : w.horde) : "–") + '</td><td class="r">' + duration(r.durationS || 0) + '</td><td class="r">' +
    num(r.honor || 0) + " " + esc(w.honor) + '</td><td class="r meta">' + esc(ago(r.at)) + "</td></tr>").join("") : "";
  const ev = VIVANT.world && VIVANT.world.everyone && VIVANT.world.everyone.places;
  const all = m => (m ? (m.players || 0) + (m.alts || 0) + (m.bots || 0) : 0);
  const inReal = ev ? all(ev.dungeon) + all(ev.raid) : real ? (real.running || []).reduce((n, r) => n + (r.players || 0) + (r.alts || 0) + (r.bots || 0), 0) : null;
  const inSim = sim ? (sim.running || []).reduce((n, r) => n + (r.bots || 0), 0) : 0;
  const realOff = !d.worldOn ? w.missing(w.files.world, OPTION_KEYS.world) : !real ? w.noRealRun : "";
  const simOff = !d.mondeOn ? w.missing(w.files.monde, OPTION_KEYS.monde) : !sim ? w.simOff : "";
  // Real battlegrounds (BgSim stays off in the pack, the user 09/11): everyone's zones, else the random bots' zones.
  const evZones = VIVANT.world && VIVANT.world.everyone && VIVANT.world.everyone.zones;
  const bgZones = (evZones || (VIVANT.world || {}).zones || []).filter(z => BG_MAPS.has(z.map));
  const realBg = bgZones.map(z => '<div class="zone-row"><div><strong>' + esc(z.name || "#" + z.zone) + '</strong><div class="meta">' +
    esc(evZones ? who(z) : num(z.bots) + " bots") + '</div></div><div class="meta">' + num(evZones ? all(z) : z.bots) + "</div></div>").join("");
  const sinceFoot = t => t ? w.sinceAt(hhmm(t)) : "";
  body.innerHTML = fake + vivantFigures([
    [w.runsToday, real || sim ? num((rt.runs || 0) + (st.runs || 0)) : "–", sim ? w.realSim(num(rt.runs || 0), num(st.runs || 0)) : sinceFoot(rt.since)],
    [w.cleared, real ? num(rt.cleared || 0) : "–", real && rt.runs ? Math.round((rt.cleared || 0) / rt.runs * 100) + " %" : ""],
    [w.wipes, real ? num(rt.wipes || 0) : "–", w.realOnly],
    [w.bossKills, real || sim ? num((rt.bossKills || 0) + (st.bossKills || 0)) : "–", sim ? w.realSim(num(rt.bossKills || 0), num(st.bossKills || 0)) : ""],
    [w.running, num((real ? (real.running || []).length : 0) + (sim ? (sim.running || []).length : 0)), ""],
    [w.busy, inReal === null && !sim ? "–" : num((inReal || 0) + inSim), sim ? w.realSim(num(inReal || 0), num(inSim)) : ""]]) +
    '<div class="grid two"><section class="card"><h2>' + esc(w.realNow) + "</h2>" + (realOff ? note(realOff) : realRunning || note(w.noRun)) + "</section>" +
    '<section class="card"><h2>' + esc(w.simNow) + "</h2>" + (simOff ? note(simOff) : simRunning || note(w.noSim)) +
      (sim && st.items ? '<p class="meta">' + esc(w.simItems(num(st.items))) + "</p>" : "") + "</section></div>" +
    (byRows ? '<section class="card"><h2>' + esc(w.perDungeon) + "</h2>" + table("<th>" + esc(w.dungeon) + '</th><th class="r">' + esc(w.runs) + '</th><th class="r">' +
      esc(w.cleared) + '</th><th class="r">' + esc(w.wipes) + '</th><th class="r">' + esc(w.median) + '</th><th class="r">' + esc(w.best) + "</th>", byRows) + "</section>" : "") +
    (bandRows ? '<section class="card"><h2>' + esc(w.byBand) + "</h2>" + table("<th>" + esc(w.band) + '</th><th class="r">' + esc(w.runs) + '</th><th class="r">' +
      esc(w.cleared) + '</th><th class="r">' + esc(w.wipes) + '</th><th class="r">' + esc(w.bgSimTitle) + "</th>", bandRows) + "</section>" : "") +
    '<div class="grid two"><section class="card"><h2>' + esc(w.lastReal) + "</h2>" + (realLast ? table("", realLast) : note(realOff || w.noRealRun)) + "</section>" +
    '<section class="card"><h2>' + esc(w.lastSim) + "</h2>" + (simLast ? table("", simLast) : note(simOff || w.noSim)) + "</section></div>" +
    '<section class="card"><h2>' + esc(w.bgNow) + "</h2>" + (realBg || note(w.noRealBg)) +
      (!bg ? '<p class="meta">' + esc(w.bgSimOff) + "</p>" : '<h2 class="later">' + esc(w.bgSimTitle) + "</h2>" + (bgRunning || note(w.noBg)) +
        '<p class="meta">' + esc(w.bgToday(num(bt.matches || 0), num(bt.allianceWins || 0), num(bt.hordeWins || 0), num(bt.honor || 0))) + "</p>" +
        (bgLast ? table("", bgLast) : "")) + "</section>" +
    '<section class="card"><h2>' + esc(w.bgDays) + '</h2><div class="chart" id="vvBgDays"></div></section>' +
    (dc.length ? fold("dc", w.dcRuns, lastRunsCard(w, dc).replace(esc(w.lastRuns), esc(w.dcRuns)), true) : "");
  dayLines(document.getElementById("vvBgDays"), w, (VIVANT.gear || {}).days, [{ name: w.bgPlayed, colour: "var(--horde)", get: p => p.bg }], w.bgDays, 30);
}

// Folded cards: a <details> whose open state lives across the page's refreshes (every 15 s).
const FOLDS_OPEN = new Set();
function fold(key, title, html, card) {
  return '<details class="fold' + (card ? " card" : "") + '" data-fold="' + key + '"' + (FOLDS_OPEN.has(key) ? " open" : "") + "><summary>" + esc(title) + "</summary>" + html + "</details>";
}
function restoreFolds(root) {
  root.querySelectorAll("details[data-fold]").forEach(d => d.addEventListener("toggle", () => (d.open ? FOLDS_OPEN.add(d.dataset.fold) : FOLDS_OPEN.delete(d.dataset.fold))));
}

// Capitals (CoA SquidBot's hourly "city squares" line of CoaBots.log): bots freed from the floor or standing still.
function capitalsCard(w) {
  const c = (VIVANT.hourly || {}).capitals;
  const hhmm = t => new Date(t * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  if (!c) return '<section class="card"><h2>' + esc(w.capitalsTitle) + '</h2><p class="empty">' + esc(w.capNone) + "</p></section>";
  return '<section class="card"><h2>' + esc(w.capitalsTitle) + '</h2><p class="meta">' + esc(w.hourlyAt(hhmm(c.at))) + (c.off ? " · " + esc(w.capOff) : "") + "</p>" +
    vivantFigures([[w.capFloor, num(c.floor), ""], [w.capStill, num(c.still), ""], [w.capCapped, num(c.capped), ""], [w.capNoArrival, num(c.noArrival), ""]]) +
    (c.zones.length ? '<p class="meta">' + esc(w.capZones) + " : " + esc(c.zones.map(z => z[0] + " " + z[1]).join(", ")) + "</p>" : "") + "</section>";
}

// Auction-house buys (CoA Economy's BuyLog lines of BotLoot.log): the last hour by kind of bot, and the last buys.
function buysCard(w) {
  const b = VIVANT.buys || {}, hourly = b.hourly || {}, rows = b.rows || [];
  const hhmm = t => new Date(t * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  const head = '<section class="card"><h2>' + esc(w.buysTitle) + "</h2>";
  if (!Object.keys(hourly).length && !rows.length) return head + '<p class="empty">' + esc(w.buysNone) + "</p></section>";
  const kinds = ["classic", "selfFound"].filter(k => hourly[k]).map(k => {
    const h = hourly[k];
    return '<h3 class="later">' + esc(w.buysKinds[k]) + ' <span class="meta">' + esc(w.hourlyAt(hhmm(h.at))) + "</span></h3>" +
      vivantFigures([[w.buysVisits, num(h.visits), w.buysWhy(num(h.noBudget), num(h.nothing))], [w.buysUpgrades, num(h.upgrades), ""],
        [w.buysBags, num(h.bags), ""], [w.buysSpent, coins(h.spent), ""]]);
  }).join("");
  const list = rows.map(r => "<tr><td>" + qualityName(r.name || "#" + r.item, r.quality) + '<div class="meta">' + esc(r.upgrade ? w.buysUpgrade : w.buysBag) +
    (r.upgrade ? " · " + esc(w.buysGain(r.gain)) : "") + "</div></td><td>" + esc(r.bot) + '<div class="meta">' + esc(w.buysLevel(r.level)) + " · " +
    esc(w.buysKinds[r.selfFound ? "selfFound" : "classic"]) + '</div></td><td class="r">' + coins(r.price) + '</td><td class="r meta">' + esc(ago(r.ts)) + "</td></tr>").join("");
  return head + kinds + (list ? '<h3 class="later">' + esc(w.buysLast) + '</h3><div class="scroll loot-list"><table><tbody>' + list + "</tbody></table></div>" : "") + "</section>";
}

// Enchanters (CoA Bots 3.3.1, the user 25/11: "pouvoir follow même les top enchanteur du serveur horde/ally, les recettes rares
// apprises"): the ranking by faction and the rare formulas learned (webapp/enchanters.py), then the hourly line below.
// The feed's quality choice: every formula beyond the trainers (CoA Economy's "rare"), or blue and better (the Pilot 25/11).
let ENCH_MIN = 0;
document.addEventListener("change", event => {
  if (!event.target.matches("[data-enchmin]")) return;
  ENCH_MIN = Number(event.target.value);
  renderVivant();
});
// Whole gold pieces: a ranking reads "853 g", not "853 g 12 s 40 c" on two lines.
// Whole gold from 100 gold up; below, the coins (1 g 20 s, not a rounded "1 g").
const goldOnly = c => c == null ? "–" : c < 1000000 ? coins(c) : '<span class="coin g">' + num(Math.round(c / 10000)) + "</span>";
function vivantEnchanters(body, w) {
  const d = VIVANT.enchanters, e = w.ench;
  const classes = (typeof LAST !== "undefined" && LAST && LAST.classNames) || {};
  const who = name => PUBLIC ? esc(name) : '<a href="#armory/' + encodeURIComponent(name) + '">' + esc(name) + "</a>";
  if (!d) { body.innerHTML = '<section class="card"><p class="empty">' + esc(e.wait) + "</p></section>" + enchantersCard(w); return; }
  const side = key => {
    const rows = (d[key] || []).map((r, i) => '<tr><td class="meta">' + (i + 1) + "</td><td>" + who(r.name) + '<div class="meta">' +
      esc((classes[r.cls] || "#" + r.cls) + " · " + r.level) + '</div></td><td class="r">' + num(r.skill) + '</td><td class="r">' +
      (r.orders == null ? "–" : num(r.orders)) + '</td><td class="r nowrap">' + goldOnly(r.fees) + '</td><td class="r">' + num(r.rare) + "</td></tr>").join("");
    return '<section class="card"><h2>' + factionDot(key) + esc(e.top(e[key])) + ' <span class="sub">' + esc(e.count(num((d.count || {})[key] || 0))) + "</span></h2>" +
      (rows ? '<div class="scroll"><table><thead><tr><th></th><th></th><th class="r">' + esc(e.skill) + '</th><th class="r">' + esc(e.orders) +
        '</th><th class="r">' + esc(e.fees) + '</th><th class="r">' + esc(e.rare) + "</th></tr></thead><tbody>" + rows + "</tbody></table></div>"
        : '<p class="empty">' + esc(e.none) + "</p>") + "</section>";
  };
  const feed = ((ENCH_MIN ? d.feedBlue : d.feed) || []).map(f => '<tr><td class="meta">' + esc(ago(f.at)) + "</td><td>" + factionDot(f.faction) + who(f.name) + "</td><td>" +
    qualityName(f.formula, f.quality) + '</td><td class="meta">' + esc(e.how[f.how] || f.how) + (f.price ? " · " + goldOnly(f.price) : "") + "</td></tr>").join("");
  body.innerHTML = topicError(d) + (d.error ? '<div class="banner">' + esc(e.error) + "</div>" : "") +
    (d.orders ? "" : '<p class="meta">' + esc(e.ordersWait) + "</p>") +
    '<div class="grid two">' + side("horde") + side("alliance") + "</div>" +
    '<section class="card"><h2>' + esc(e.feed) + ' <span class="sub">' + esc(e.formulas(num(d.formulas || 0))) + '</span></h2><p class="meta">' + esc(e.feedHelp) + "</p>" +
    (d.journal ? '<div class="tabs"><select data-enchmin aria-label="quality">' + [0, 3].map(q => '<option value="' + q + '"' + (q === ENCH_MIN ? " selected" : "") + ">" +
      esc(e.feedMin[q]) + "</option>").join("") + "</select></div>" : "") +
    (feed ? '<div class="scroll"><table><tbody>' + feed + "</tbody></table></div>" : '<p class="empty">' + esc(d.journal ? e.feedNone : e.feedWait) + "</p>") + "</section>" +
    enchantersCard(w);
}

// Enchanters (CoA Economy's hourly line of CoaBots.log): what the bots' enchanters put on, and why not.
function enchantersCard(w) {
  const e = (VIVANT.hourly || {}).enchanters;
  const hhmm = t => new Date(t * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
  if (!e) return '<section class="card"><h2>' + esc(w.enchTitle) + '</h2><p class="empty">' + esc(w.enchNone) + "</p></section>";
  const why = Object.keys(w.enchReasons).filter(k => e[k]).map(k => w.enchReasons[k] + " " + num(e[k])).join(", ");
  return '<section class="card"><h2>' + esc(w.enchTitle) + '</h2><p class="meta">' + esc(w.hourlyAt(hhmm(e.at))) + "</p>" +
    vivantFigures([[w.enchOnline, num(e.online), ""], [w.enchTries, num(e.tries), ""], [w.enchPut, num(e.enchanted), ""], [w.enchDe, num(e.disenchanted), ""]]) +
    (why ? '<p class="meta">' + esc(w.enchWhy) + esc(why) + "</p>" : "") + "</section>";
}

// General loot: every find of BotLoot.log in one place (the Chat page's notable finds moved here, the user 24/11).
function vivantLoot(body, w) {
  body.innerHTML = VIVANT.loot ? lootCard(w, VIVANT.loot) : '<section class="card"><p class="empty">' + esc(w.lootNone) + "</p></section>";
}

// One loot card (BotLoot.log): where (dungeon, raid, world) and how good. Dungeons and raids show rare and epic only
// (the user: "Non, bleu et épique"); the quality choice applies to the world's finds, and "epic" to every place. The server
// keeps 100 finds for each place and quality step (vivant.py keep_loot), so an epic filter is not cut to the 100 newest finds.
let LOOT_WHERE = "", LOOT_MIN = 3;
// The badge of a find followed by CoA Economy 3.4 (item trail): its last step, the price when there is one, the buyer.
function lootFate(w, f) {
  if (!f) return "";
  const price = f.copper && ["listed", "sold", "vendor"].includes(f.step) ? " " + goldOnly(f.copper) : "";
  const by = f.step === "sold" && f.by ? " " + esc(w.fateBy[f.by] || f.by) : "";
  return ' · <span class="fate fate-' + esc(f.step) + '"' + (f.at ? ' title="' + esc(ago(f.at)) + '"' : "") + ">" + esc(w.fate[f.step] || f.step) +
    price + by + "</span>";
}
// The trails kept, by last step: how many and the gold, rares and epics side by side (the quality select hides the rares).
const FATE_STEPS = ["looted", "equipped", "unworn", "listed", "sold", "expired", "vendor", "disenchanted", "destroyed"];
function lootSummary(w, summary) {
  const cols = [["3", w.fateRare], ["4", w.fateEpic]].filter(c => Number(c[0]) >= LOOT_MIN && summary[c[0]]);
  if (!cols.length) return "";
  const cell = (q, step) => {
    const c = (summary[q] || {})[step];
    if (!c || !c.n) return '<td class="r meta">–</td>';
    const gold = c.copper && step !== "looted" && step !== "equipped" ? " · " + goldOnly(c.copper) : "";
    return '<td class="r">' + num(c.n) + gold + "</td>";
  };
  const rows = FATE_STEPS.filter(s => cols.some(c => ((summary[c[0]] || {})[s] || {}).n))
    .map(s => '<tr><td><span class="fate fate-' + s + '">' + esc(w.fate[s]) + "</span></td>" + cols.map(c => cell(c[0], s)).join("") + "</tr>").join("");
  return '<h3>' + esc(w.fateSummary) + '</h3><table class="fate-summary"><thead><tr><th></th>' +
    cols.map(c => '<th class="r">' + esc(c[1]) + "</th>").join("") + "</tr></thead><tbody>" + rows + "</tbody></table>" +
    '<p class="meta">' + esc(w.fateLegend) + "</p>";
}
const LOOT_SHOWN = 100;
function lootCard(w, loot) {
  if (!loot) return "";
  const classes = (typeof LAST !== "undefined" && LAST && LAST.classNames) || {};
  const all = (loot.rows || []).filter(r => r.quality >= (r.where === "dungeon" || r.where === "raid" ? Math.max(3, LOOT_MIN) : LOOT_MIN));
  const shown = all.filter(r => !LOOT_WHERE || r.where === LOOT_WHERE).slice(0, LOOT_SHOWN);
  const pills = '<div class="tabs" role="tablist">' + ["", "dungeon", "raid", "world"].map(k => '<button type="button" data-lwhere="' + k + '" aria-selected="' +
    (k === LOOT_WHERE) + '">' + esc(k ? w.lootWhere[k] : w.lootAll) + (k ? " · " + Math.min(LOOT_SHOWN, all.filter(r => r.where === k).length) : "") + "</button>").join("") +
    ' <select data-lmin aria-label="quality">' + [4, 3, 2].map(q => '<option value="' + q + '"' + (q === LOOT_MIN ? " selected" : "") + ">" + esc(w.lootMin[q]) + "</option>").join("") +
    "</select></div>";
  const rows = shown.map(r => "<tr><td>" + qualityName(r.item, r.quality) + (r.count > 1 ? " x" + r.count : "") +
    '<div class="meta">ilvl ' + r.ilvl + lootFate(w, r.fate) + "</div></td><td>" + esc(r.bot) + '<div class="meta">' + esc(w.lootLevel(classes[r.cls] || "#" + r.cls, r.level)) +
    "</div></td><td>" + (r.map === undefined ? '<span class="meta">' + esc(w.lootWorld) + "</span>" : esc(r.mapName || "#" + r.map) + (r.kind === "raid" ? ' <span class="meta">raid</span>' : "")) +
    (r.bossName ? '<div class="meta">' + esc(r.bossName) + "</div>" : "") + '</td><td class="r meta">' + esc(ago(r.ts)) + "</td></tr>").join("");
  const body = !loot.log ? '<p class="empty">' + esc(w.lootOff) + "</p>" : rows ? '<div class="scroll loot-list"><table><tbody>' + rows + "</tbody></table></div>" :
    '<p class="empty">' + esc(w.lootNone) + "</p>";
  return '<section class="card"><h2>' + esc(w.lootTitle) + "</h2>" + (loot.demo ? '<p class="meta">' + esc(w.lootDemo) + "</p>" : "") +
    (loot.trail ? '<p class="meta">' + esc(w.fateHelp) + "</p>" : "") + (loot.log ? pills : "") + body +
    (loot.summary ? lootSummary(w, loot.summary) : "") + "</section>";
}

document.addEventListener("click", event => {
  const pill = event.target.closest("[data-lwhere]");
  if (!pill) return;
  LOOT_WHERE = pill.dataset.lwhere;
  renderVivant();
});
document.addEventListener("change", event => {
  if (!event.target.matches("[data-lmin]")) return;
  LOOT_MIN = Number(event.target.value);
  renderVivant();
});

const KIND_COLORS = { invasion: "var(--horde)", rush: "#c96b3a", server_first: "var(--gold-bright)", guild: "var(--accent)", stuck: "#d6a03f",
  unstuck: "#7d9cc4", boss: "#b36df2", wipe: "var(--horde)", order: "var(--gold)", error: "#ff5a5a" };
let VIVANT_KIND = "";

function vivantEvents(body, w) {
  const rows = VIVANT.events || [];
  const kinds = Array.from(new Set(rows.map(e => e.kind))).sort();
  const shown = VIVANT_KIND ? rows.filter(e => e.kind === VIVANT_KIND) : rows;
  const pills = '<div class="tabs" role="tablist">' + ["", ...kinds].map(k => '<button type="button" data-vkind="' + esc(k) + '" aria-selected="' +
    (k === VIVANT_KIND) + '">' + esc(k ? (w.kind[k] || k) : w.allKinds) + (k ? " · " + rows.filter(e => e.kind === k).length : "") + "</button>").join("") + "</div>";
  const lines = shown.map(e => '<tr><td class="meta">' + esc(ago(e.at)) + '</td><td><span style="color:' + (KIND_COLORS[e.kind] || "var(--text-muted)") + '">' +
    esc(w.kind[e.kind] || e.kind) + "</span></td><td>" + (e.bot ? "<strong>" + esc(e.bot) + "</strong> " : "") + esc(e.text) + "</td></tr>").join("");
  body.innerHTML = '<section class="card"><h2>' + esc(w.journal) + '</h2><p class="meta">' + esc(w.eventsHelp) + "</p>" + pills +
    (lines ? '<div class="scroll"><table><tbody>' + lines + "</tbody></table></div>" : '<p class="empty">' + esc(w.noEvent) + "</p>") + "</section>";
}

document.addEventListener("click", event => {
  const pill = event.target.closest("[data-vkind]");
  if (!pill) return;
  VIVANT_KIND = pill.dataset.vkind;
  renderVivant();
});

function vivantHealth(body, w) {
  const d = VIVANT.world || {};
  const h = d.health || {}, tick = h.tick_ms || {}, cpu = h.bots_us_per_tick || {};
  const real = ["world", "economy", "monde"].filter(k => !(VIVANT.demo || []).concat(VIVANT.missing || []).includes(k));
  const builds = real.reduce((s, k) => s + ((VIVANT[k] || {}).buildUs || 0), 0);
  const stuck = (h.stuck || []).map(s => "<tr><td>" + esc(s.name) + '</td><td class="meta">' + esc(s.zone || "") + "</td><td>" + esc(s.why) +
    '</td><td class="r meta">' + esc(w.since) + " " + esc(ago(s.since)) + "</td></tr>").join("");
  const journal = recentEvents(["stuck", "unstuck"], DAY);
  const stuckJournal = journal.length ? '<p class="meta">' + esc(w.stuckEvents) + '</p><div class="scroll"><table><tbody>' + journal.slice(0, 20).map(e =>
    '<tr><td class="meta">' + esc(ago(e.at)) + '</td><td><span style="color:' + KIND_COLORS[e.kind] + '">' + esc(w.kind[e.kind]) + "</span></td><td><strong>" + esc(e.bot) +
    "</strong> " + esc(e.text) + "</td></tr>").join("") + "</tbody></table></div>" : '<p class="empty">' + esc(w.noStuck) + "</p>";
  const day = stuckDay();
  const stuckCount = h.stuck ? num(h.stuck.length) : day ? day.count : "–";
  const ramp = d.ramp || {};
  const left = ramp.until ? Math.max(1, Math.ceil((ramp.until - Date.now() / 1000) / 60)) : null;
  // After the ramp the module's max still holds the start-up's spikes unless it measures from the ramp's end itself.
  const maxText = tick.max == null ? null : ramp.source === "conf" ? null : num(tick.max);
  const tickTile = ramp.ramping ? [w.tick, w.ramping, ramp.doneAt ? w.rampLeft(left) : w.rampFoot(num(ramp.online || 0), num(ramp.target || 0))]
    : [w.tick, tick.avg === null || tick.avg === undefined ? "–" : num(tick.avg) + " ms", maxText !== null || tick.max == null ? w.tickFoot(tick.p95 == null ? null : num(tick.p95), maxText)
      : (tick.p95 == null ? "" : "p95 " + num(tick.p95) + " ms · ") + w.maxSinceStart + " " + num(tick.max) + " ms"];
  body.innerHTML = topicError(d) + vivantFigures([tickTile,
    [w.botsCpu, h.bots_us_per_tick ? (cpu.avg / 1000).toFixed(1) + " ms" : "–", h.bots_us_per_tick ? w.botsCpuFoot((cpu.p95 / 1000).toFixed(1)) : "PerfMon off"], [w.build, num(builds) + " µs", w.buildFoot],
    [h.stuck ? w.stuck : stuckLabel(w, (day || {}).since), stuckCount, h.stuck ? "" : day ? (day.journal ? w.fromEvents : "") : w.soon], [w.players, num(d.players), ""], [w.online, num(d.online), ""]]) +
    '<div class="grid two"><section class="card"><h2>' + esc(w.tickChart) + '</h2><div class="chart" id="vvTick"></div></section>' +
    '<section class="card"><h2>' + esc(w.botsChart) + '</h2><div class="chart" id="vvBots"></div></section></div>' +
    '<div class="grid two"><section class="card">' + fold("strat", w.strategies, '<div id="vvStrat"></div>') + "</section>" +
    '<section class="card"><h2>' + esc(w.stuckList) + "</h2>" + (!h.stuck ? stuckJournal : stuck ? '<div class="scroll"><table><tbody>' + stuck + "</tbody></table></div>"
      : '<p class="empty">' + esc(w.noStuck) + "</p>") + '<p class="meta">' + esc(w.actionsSoon) + "</p></section></div>" +
    liveLogCard(w);
  showLiveLog(w);
  const points = h.history || [];
  lineChart(document.getElementById("vvTick"), points.filter(p => p.tick != null), { value: p => p.tick, label: w.tickChart, unit: " ms", waiting: w.curveWait });
  lineChart(document.getElementById("vvBots"), points.filter(p => p.online != null), { value: p => p.online, label: w.botsChart, unit: "", color: "var(--accent)", waiting: w.curveWait });
  if (!h.by_strategy_us) { document.getElementById("vvStrat").innerHTML = '<p class="empty">' + esc(w.perfOff) + "</p>"; return; }
  rankedList(document.getElementById("vvStrat"), h.by_strategy_us.map(s => ({ name: s.name, us: s.us })),
    { value: r => r.us, unit: "µs", line2: () => "" });
}

function liveLogCard(w) {
  if (PUBLIC) return "";                 // raw log lines: the local page only
  return '<section class="card"><h2>' + esc(w.liveLog) + '</h2><p class="meta">' + esc(w.logHelp) + '</p><input id="vvLogQ" type="search" placeholder="' + esc(w.logFilter) +
    '" value="' + esc(VIVANT_LOGQ) + '"><pre class="livelog" id="vvLog"></pre></section>';
}

function showLiveLog(w) {
  const pre = document.getElementById("vvLog");
  if (!pre) return;
  const lines = VIVANT.log, q = VIVANT_LOGQ.toLowerCase();
  if (!lines) { pre.textContent = w.noLog; return; }
  const shown = q ? lines.filter(l => l.toLowerCase().includes(q)) : lines;
  pre.innerHTML = shown.length ? shown.map(l => /error|fail|crash|assert/i.test(l) ? '<span class="log-bad">' + esc(l) + "</span>" : esc(l)).join("\n") : esc(w.noMatch);
  pre.scrollTop = pre.scrollHeight;
}

document.addEventListener("input", event => {
  if (event.target.id !== "vvLogQ") return;
  VIVANT_LOGQ = event.target.value;
  showLiveLog(VW());
});

document.addEventListener("click", event => {
  const tab = event.target.closest("[data-vivant]");
  if (!tab) return;
  VIVANT_TAB = tab.dataset.vivant;
  renderVivant();
});

function showVivantPage(page) {
  clearInterval(vivantTimer);
  if (page !== "vivant") return;
  const asked = hashParts()[1];          // "#vivant/loot": open on that tab
  if (asked && VW().tabs[asked]) VIVANT_TAB = asked;
  loadVivant();
  vivantTimer = setInterval(() => { if (!document.hidden) loadVivant(); }, 15000);
}

document.getElementById("langButton").addEventListener("click", () => { if (PAGE === "vivant") renderVivant(); });
showVivantPage(PAGE);
