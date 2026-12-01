# Changelog

## 3.4.1 (for CoA Bots 3.4.1)

- **IA Legends (new, from the Minds page)**: the legends the CoA Mind bots know and praise when a player names one. See the list (name, aliases, story, and whether each is shipped, edited, deleted or yours), add, edit, delete, and restore the shipped text. An update only adds the new legends: what you edit or delete stays as you left it, and a deleted legend stays listed, marked deleted. Names are kept to 24 characters, stories to 300, on one line; the bots read the list again within a minute.
- **IA Legends, warnings**: a story with the word "bot" or a sentence over 110 characters is flagged while you type and in the list: the reply filter refuses them in game.
- **Alts' personality (new, on the Minds page)**: when one of your own alts joins your group, the server gives it a profile with a mood of its own. The page lists these profiles: pick one of 8 moods (grumpy, kind, joker, shy, proud, curious, stoic, cheerful), write a few words of role play (200 characters, one line) or click a ready-made one, save, set it back to random, or turn it off. Your alts take it within a minute, or at once through the console.
- **Minds, new settings**: My guild's bots answer me in /g (Guild), My alts talk with IA MIND+ (IncludeAlts), My alts have a personality (AltPersonality), how many bots answer a line to the whole raid (RaidRepliesMax 1 to 3, RaidRepliesMin never above it), and My alts chat in party now and then (AltChatter, every 5 to 10 minutes by default: AltChatterMinMinutes 1 to 60, AltChatterMaxMinutes up to 120, never below Min).

## 3.4.0 (for CoA Bots 3.4)

- **Loot, what became of each epic and rare**: with CoA Economy 3.4, each find the module follows (the bots' epics
  and rares bound when equipped) carries a badge: in the bag, worn, at the auction house (price), sold (price, to a player, a bot or the AH
  bot), auction expired, sold to a vendor (price), disenchanted, destroyed, unworn (taken off after being worn), or unknown when the item left the paths that
  are followed. The dashboard keeps each item's trail itself, so a sale days after the loot still shows.
  A summary under the card counts the items followed by what became of them, rares and epics side by side, with the
  gold received (sold, sold to a vendor) or asked (auction house, expired); the quality select hides the rares.
- **General loot**: collection items (quality 6 on CoA, such as companions) and heirlooms are no longer shown as
  better than epic; they are left out of the card like the event items.
- **Minds** (private page): connects the dashboard to CoA Mind, the bots that answer players with a language model
  you run yourself in Ollama. The page tests the Ollama address (http only) and lists its models, writes the
  AiPlayerbot.CoaMind.* settings within their bounds (CoA Mind stays off until you turn it on), shows the module's state,
  and lists what each bot remembers of a player for 30 days, with an Erase button (.coamind forget, through the console).
  The dashboard never installs Ollama or a model, and the page is never in the public copy.
- **Accents in the database**: the dashboard now asks MySQL for UTF-8. A bot's memory in French or a character's
  name with an accent no longer breaks a page (Minds showed "No memory table yet", the armory could fail the same way).
- **Minds, memory**: "No memory table yet" only when the table is really missing; any other error is shown. The
  player filter takes the first word, so a name shown with a nickname ("Aldo Rex") finds the character.
- **Minds, without F5**: the memory card is read again every 15 s with the state and the conversations (it waits
  while you type in its filter and keeps its page), and a Refresh button reads all three at once.

## 3.3.1 (for CoA Bots 3.3.1)

- **Armory, gold**: each sheet shows the character's gold, as of its last save, and a small curve of it with one value
  a day, kept 90 days. The curve fills in from the dashboard's first survey of the day.
- **Armory, latest changes**: the last 10 changes to a character's gear, newest first: a piece put on and where it came
  from, an enchantment applied, or a bot's automatic regear (« 23/11 11:00 enchant Crusader on [Item] »). With
  CoA Bots 3.3 only, the block shows when each piece still owned was first put on; an older server shows no block.
- **Armory**: a piece the character made itself reads « Self-craft » there too.
- **General loot**: 100 finds per tab instead of 40, and an "Epic and better" choice. The dashboard keeps its finds
  across restarts and keeps epics apart, so an epic from days ago is still there behind hundreds of newer rare finds.
- **Armory, where each piece came from**: "Dungeon loot" for a dungeon, real or simulated, "Raid loot", and with CoA Bots
  3.3.1 also received by mail, traded, taken from the guild bank, an invasion reward or a gift from another
  character of the same player ("Gift from <name>"). "Looted" now means the open world. A piece with no origin was
  acquired before CoA Bots tracked it, and now says "Acquired before tracking" instead of "Origin unknown".
- **Coins**: below one gold, a sum with no copper reads "30 s" instead of "30 s 0 c"; the enchanters' gold shows
  "1 g 20 s" below 100 gold instead of a rounded "1 g".
- **Realm name**: a dashboard with a single realm now names it in its header and in the browser tab ("Malfurion –
  SquidBots"), read from the realm list of the auth database when dashboard.json gives no name.
- **Updates show at once**: the page asks its scripts and style sheet with a version mark, so a browser shows the new
  dashboard after an update without a forced reload.
- **General loot, gear only**: a find with no item level (an event or quest object such as The "Kodo Egg", which the
  realm's data marks quality 6) no longer shows under "Epic and better".
- **A dashboard bound to its realm**: with "realmId" or "realmName" in dashboard.json, the dashboard lists and serves
  that realm only, whatever ?realm= or the realm picked last asks (two showcase dashboards on one server showed the
  same realm). A player's dashboard, with the launcher's realms, is unchanged. Its server state (running, memory, uptime) comes
  from the realm it shows: "worldPort"/"raPort" in dashboard.json, else the worldserver.conf of its Royaumes folder
  (named by "realmKey" or by the folder of its logs, realm.json or not), else the launcher realm with its id. Before,
  it read the repack's CoA realm and said "server stopped".
- **Server state without the launcher's record**: a world started by hand or by a script is found by its world port,
  so its memory and CPU show.
- **Armory sheet**: the character's gold sits at the top, beside the stats; "Latest changes" moves up beside the
  professions; the Gold card below keeps the 90-day curve. Achievements show for a player's character only, at the
  bottom: the core keeps none for bots.
- **Living world, Enchanters** (new tab): the realm's top 10 enchanters, Horde and Alliance apart, with their skill, the
  orders they served, the gold those orders paid them and how many formulas they know that no trainer teaches; then
  the 20 latest formulas learned that no trainer teaches, and how (from bags, need roll, daily draw, auction house,
  vendor), every quality or blue and better only. Each name opens its armory sheet. Orders and formulas come with CoA Bots 3.3.1; before, the tab says so.
- **Armory, enchanters**: an enchanter's sheet lists the formulas it knows that no trainer teaches and the last orders it
  served; a piece enchanted on order reads "Enchanted by <name>".

## 3.3.0 (for CoA Bots 3.3)

- **Living world, Gear tab**: every hour the dashboard surveys what the bots wear, by band of 10 levels: average item
  level, empty slots, pieces they made themselves or got from another crafter, and the share of enchanted pieces.
- **Day-by-day curves**, kept 90 days: item level, empty slots and enchanted share by band, the bots' gold, and how
  high the bots have levelled (10th, 50th and 90th percentiles). The survey also runs when nobody has the page open,
  as long as the realm is up, so a night without a visitor leaves no hole in the curves.
- **Leveling**: the highest level a bot has reached and when it first got there, and a level curve that goes back
  further than the last 72 hours.
- **General loot**: a new tab with the bots' latest blue and epic finds in dungeons and raids, read from the loot
  journal; with the journal off, the tab says where to turn it on.
- **Activities**: what the bots do is grouped into 6 families; the 14 detailed activities stay one click away.
- **Armory**: enchanted pieces carry a mark on their slot and the enchantment's name in the tooltip, and each sheet
  says how many of its pieces are enchanted.
- **Armory, where each piece came from**: looted, quest reward, bought from a vendor or at the Auction House (AH),
  simulated dungeon loot or starting gear, instead of "Origin unknown". CoA Bots 3.3 notes it when a green or
  better piece is put on, so pieces worn before the update stay unknown until they are replaced.
- **Groups & dungeons, by level band**: finished dungeon runs, real and simulated, counted by the group's average level.
- **Bots page**: an item level column; name, level, item level and zone sort from their column heads, and a second
  click reverses the order.
- A card that depends on an option that is off by default says so and names it instead of staying blank: auction-house
  buys (`AiPlayerbot.CoaEconomy.BotAuctions.BuyLog`), battlegrounds per day (`Battleground.StoreStatistics.Enable`),
  the cost by strategy (`AiPlayerbot.PerfMonEnabled`). Simulated battlegrounds, off by default, show as off.

## 3.1.0 (for CoA Bots 3.1)

- **Economy**: an empty sales, crafts or orders list says "nothing yet in the last 24 h" when CoA Bots says the
  feature is on, and which option turns it on only when it is off (`features` in economy.json). A 3.0 economy.json,
  which has no `features`, reads as before.

## 3.0.0 (for CoA Bots 3.0)

- **Living world**, a new page fed by the files CoA Bots 3.0 writes in `<LogsDir>/squidbot/` while the page is open
  (nothing is written when nobody looks):
  - **Population**: everyone online (players, their alts and bots, random bots), where they are (arena, battleground,
    raid, dungeon, capital, world), by faction and zone, what they do, souls and surnames, and the **XP catch-up**
    (players' front, random bots by level, hourly percentiles).
  - **World life**: invasions, rushes, the capital raid, guilds and guild orders, server firsts, stuck bots over 24 h.
  - **Economy**: auction house, crafting, gathering, smelting, disenchanting, prospecting, the auction clock and the
    auction house bot over 24 h.
  - **Groups & dungeons**: real bot groups, simulated dungeons and battlegrounds, the last in-game dungeon runs.
  - **Health**: the bots' tick outside the ramp-up, and CoaBots.log live with a filter.
  - **Journal**: the world's events.
  - A file a realm does not write says which option turns it on; no made-up figures (`"vivantDemo": true` shows
    them on a test realm only). Curves over 6 h are kept on disk.
- **Server page**: tick and players from CoA Bots when the world console is off; a stop and start between two
  rounds (a new worldserver put in place) is recorded as a restart.
- **World page**: the hours of this run of the server (the total underneath), and the bots online at the level cap.
- **Realms**: a realm of a mode the dashboard does not list yet (Squid World, the launcher's own levelling and living-world realm) is shown from its own
  `realm.json` and configs; with the CoA realm stopped and a single other realm running, the page opens that one.
- `dashboard.json`: paths written with forward slashes work.
- An existing `dashboard.json` needs no change: the new keys (`squidbotDir`, `vivantDemo`) have working defaults.

## 2.9.3 (for CoA Bots 2.9.3)

- Version aligned with CoA Bots 2.9.3 for the CoA Server Manager; no functional change.

## 2.9.2 (for CoA Bots 2.9.2)

- Version aligned with CoA Bots 2.9.2 for the CoA Server Manager; no functional change.

## 2.8.2 (for CoA Bots 2.8.2)

- **Armory from the Bots page**: an Armory button on each bot's row opens its sheet (gear, item tooltips) in a
  window over the list; "Full page" opens the usual Armory page. Escape, the close button, a click outside or a page
  change closes it.
- **Dawnrise (Free Pick)**, the launcher's fourth realm (experimental): found like the others (`Royaumes\dawnrise`,
  realm id 4, bots `RNDFP…`), with its own colour in the realm picker.

## 2.8 (for CoA Bots 2.8)

- **Every realm of the server.** Beside the CoA realm, the Wildcard (Darkmoon) and Warcraft Reborn (Bronzebeard)
  realms the launcher adds are found on their own (`Royaumes\<key>`, read only): a realm picker in the side bar,
  each page on the realm picked (`?realm=wildcard` opens it), its own databases, journals, live map and PvP. A new
  **Realms** page shows them side by side: online or not, bots and players online, average level, tick, memory,
  crashes and the bots of the last hours. A server without extra realms looks exactly as before.
- Fixed for the extra realms: their bots (`RNDWC…`, `RNDWR…` accounts) counted as players; "online" and the
  memory followed any worldserver.exe (all realms run the same one); the server hours added up every realm's
  uptime; a crash report (the realms share one Crashes folder) now goes to the realm that went down, and a world
  gone down without one counts as a crash too.
- **The settings are the launcher's**: it writes every .conf file again at each start, so the dashboard no longer
  edits them. The Settings page and the cards that wrote a .conf (bot arenas, the bots' chat language, turning the
  journals on) are gone; the map extraction moved to the World page. `"settingsPage": true` in dashboard.json
  brings them back for a server run without the launcher (a realm's settings then go to its `settings.json`).
- **Server health** page: tick (the world's update time), players, bots, memory, processor and crashes now, curves
  over 24 hours and 7 days, the realm's starts, stops and crash reports, and plain advice when something is off.
  Measured once a minute at almost no cost: the process figures come from Windows directly, one `server info` on
  the realm's console, never the database (`monitorEvery`, 0 turns it off).
- **Auction house** page: auctions by house, by seller (auction house bot, random bots, players), by quality and by
  kind of item, the most expensive ones, the week's curve, and the auction house bot's own commands (run a cycle,
  reload its settings, empty its auctions).
- **Game master** page, on this PC only: a message to every player (chat or screen), save every character, and for a
  player of the list kick, revive, unstuck, mute, set the level, send gold or an item, ban or unban the account,
  set its GM level. Each action is the server's own console command (the repack's console account), checked
  first and kept in `data\gm-actions.jsonl`. `"gmTools": false` in dashboard.json removes it.
- **The launcher's look**: deep navy and teal light, the gold octopus crest, the launcher's line icons, Inter and Cinzel,
  rounded glass panels; the realms keep the launcher's colours (gold CoA, violet Wildcard, orange Reborn).
- Lighter: a tab in the background asks nothing, the names shared by every realm are read once, and the public copy
  and the local network page carry every realm (`realms.json`, `stats-<key>.json`; `publicRealms` limits them).

## 2.1 (for CoA Bots 2.1)

- **Turn the journals on** writes the repack's `Settings\worldserver.conf.template`: the repack rebuilds both
  `worldserver.conf` files from it at every start, and the button looked for it in the wrong folder, so
  `Battleground.StoreStatistics.Enable` (battlegrounds on the PvP page) went back to 0 (also shipped as 2.0.1).
- When the database is down, the Armory and the other pages say so ("The database is not answering: is MySQL
  running?") instead of showing mysql.exe's warning about a password on the command line.

## 2.0 (for CoA Bots 2.0)

- **Armory** page on the dashboard: search any character, bot or player, by the start of its name and
  open its sheet (`#armory/Name`): gear in paper-doll order with quality colours, item level and
  tooltips (damage, stats, enchantment, gems), average item level, stats (saved by the server, or
  added up from the gear), professions and the latest achievements.
- Item icons: the name from `world.itemdisplayinfo_dbc` (CoA's own looks) or `ItemDisplayInfo.dbc`,
  the picture from a game client on this PC (`gameClient`, or one found beside the repack or in a usual
  folder; kept in `icons/`, never published), else from wow.zamimg.com in the browser (`"webIcons": false`
  turns that off), else the quality frame.
- Shown in the CoA Server Manager's Dashboard tab too (it displays the dashboard's own page).
- Works without extras: without the server's DBC files (`dbcDir`) names fall back to numbers, without a
  client items keep their coloured frames, and with the database down the page says so.
- Read-only, through the dashboard's own mysql client; typed names are letters (one space at most), sent as hex
  literals. The public copy and the LAN page leave the armory out.
