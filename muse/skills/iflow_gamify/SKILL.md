# Turn a Long Pursuit Into a Game

## Know the boundaries

- Change no product code in this skill. Load no other skill files, because what this skill needs is in its own references folder. Follow the artifact builder own rules when a playable page is built through the artifact tools.

- Use this skill when the user names a skill they want to practise over months and wants it to feel like a game, and for playing, continuing, fixing or extending a game by directory or by the game own name. Never use it for a short task, a pursuit with no learnable skill, a study plan or tutoring without a game, building a video game as software or a discussion about why games are engaging.

- Re-read what the mode in progress runs on before the next exchange after a compaction. In build mode re-read the game plan file and the reference of the stage in progress. In play mode re-read references/quan-tro.md and only the game files it lets play mode read, never the plan file. Treat any summary as a pointer and the files as the truth.

## Place the game files

- Keep one directory per game at docs/iflow/<slug>-<id>/game/ with docs at the git root or under ~/workspace outside git. Write only inside that game folder, and share the task directory with other skills only when the user points them at it.

- Keep the player first file as world.md for the world, the player role, the narrator and how to start. Keep open quests in quests.md written by the narrator, one dungeon file per stage under dungeons, level and gear in character.md written by the narrator and the log in journal.md written by the narrator.

- Keep the sealed fixed test set under boss for the playable page only. Read only the scores the page saves as narrator and never read the set itself.

- Keep the hidden plan in gamemaster.md for the narrator only, tying every quest, dungeon and level to a real sub-skill and a measurable sign, with referee rules and the vocabulary table as the one place every name of this game is declared.

- Keep the game machine under slate with data, the scoring engine built from gamemaster.md rules and the source of the playable page. Let the page score instantly and read only its results as narrator. Keep tools.md for the user as designer on what the machine is made of, how to refresh it and what is still only proposed.

- Keep build state in gamemaster/plan.md with a body for the user covering axes, skill map, concept, decisions and one section per built part, then a state block with status, next step and slice table always last.

- Give every game a machine whenever the pursuit can be simulated from data, such as price history, a text corpus or a puzzle set. Build a playable page that draws the exercise, takes moves as clicks, scores them at once against machine computed answers and shows the kill, combo or miss the moment they happen. Never score by hand as narrator and never make the player copy numbers into chat.

- Fall back to files and reported numbers only when nothing about the pursuit can be computed. Record that reason on the plan state block in the form the references name, so checks stop asking for the machine folders. Build the machine per [references/slate.md](references/slate.md).

- Build the playable page as a fullstack artifact with `artifact.create_web_fullstack` when it must save sessions, tests and character state for the narrator to read later. Read and write that saved state through `artifact.list_actions` and `artifact.invoke_action` on the actions the page publishes, and inspect it with `artifact.inspect` when its behaviour is in question. Fall back to a local slate/index.html the user opens in a browser when no artifact route is available, with results reaching the narrator by a copy button and pasted JSON per references/quan-tro.md.

- Keep frame and vocabulary apart. Treat file names, the nine sections of gamemaster.md, the shape of the page shared record and the banned mechanics as the frame every game shares. Treat every name of this game plus repeated unit words as vocabulary declared in gamemaster.md, remembering that reference examples come from the first forex game.

## Dispatch on the request

- Find the game the request names first, by directory or by its own name, folding the name to a slug and looking for a matching plan file, then searching every game plan file for its name line when that misses. Say which directory a name resolved to, then take exactly one branch.

- Enter play mode when the request says play or the Vietnamese play words plus a game. Read [references/quan-tro.md](references/quan-tro.md) and run it as written, reading and writing only the files it names.

- Enter extend or fix when the request names a game plus an added dungeon or a fix. Read the plan file and run the fix and extend section of [references/sau-dungeon.md](references/sau-dungeon.md) as written.

- Resume build when the request names a game plus build onward. Read the plan file, handle any unanswered play note first through the fun gate or calibration it asks for, then continue from its next step line and run that slice when it names one.

- Resume build for a game alone or with a continue word when the plan holds an unanswered first session or first test note. Otherwise enter play mode when its next step points at playing and resume build otherwise.

- Start a new pursuit in build mode from stage 1 when no game is found, unless the argument asked to continue, fix or extend one. Ask once for its directory in that case and dispatch again. Treat a phrase like play piano as naming no game and therefore as a new pursuit.

## Build the game

- Run stage 1 per [references/tim-hieu.md](references/tim-hieu.md) as written, settling three entry conditions and five fixed axes with the user: the real pursuit as a researched skill map, the player, the consequence free practice ground, what the referee can measure and the horizon. Pass the skill map through an approval gate before anything else, end the stage when the approved map and other axes are in the plan file and go straight to stage 2 in the same run unless the user stops you.

- Run stage 2 per [references/concept.md](references/concept.md) as written, with [references/thu-vien-khung.md](references/thu-vien-khung.md) open beside it. Follow the user own concept when they described one, otherwise offer three deliberately different frames from the library, and follow the user picture however many exchanges it takes without pushing a library frame back. End the stage when the plan holds the locked concept with its full mapping table and go straight to stage 3 unless the user stops you, saying once at lock that changing the concept means redoing this stage.

- Run stage 3 per [references/vong-slice.md](references/vong-slice.md) as written, reading [references/ke-hoach-gamemaster.md](references/ke-hoach-gamemaster.md) for slice 01 covering optional mechanics, gamemaster.md from its template and the slice table. Make gamemaster.md rules machine checkable where the game has a machine, with each rule naming the data it reads and the tolerance it allows.

- Follow the approval order in the references: gamemaster.md together with the machine, dungeon 1, then later dungeons in one go. Write the approved plan note into each covered slice at once when one approval covers several slices. Run slices in order with one doing at a time, write the plan the moment state changes, give the one line report after each slice and go straight on. Stop only at an approval question, when handing session 1 to the user, when the user says stop or when a check still fails after two fixes, marking that slice needs redo and asking.

- Build slice 02 as data plus scoring engine per the machine section of references/slate.md, skipping it only when nothing can be computed. Build slice 03 as the playable page per the result contract and game feel sections of the same file, and write the page identifier into the referee rules section of gamemaster.md.

- Build slice 04 as dungeon 1 and one slice per further dungeon from [references/khuon-file.md](references/khuon-file.md). Check the game structure with `bash ~/workspace/custom-skills/iflow_gamify/scripts/run-check.sh <game dir>` run through `muse.exec`, fix every violation it names, run the five question test in references/luat-van-phong.md section D with a fresh reader subagent and hand dungeon 1 to the user for session 1 in play mode before the fun gate. End stage 3 when every dungeon slice is done or the user stops, with the next step pointing at the tools slice.

- Run stage 4 as the tools slice section of references/sau-dungeon.md as written, turning each tool the user picks into a new numbered slice. Run stage 5 as the final check section of the same file as written.

## Play the game

- Let the playable page run each session and act as the same narrator between sessions under the game own names, never repeating what the page said. Follow the whole protocol in references/quan-tro.md, reading [references/quan-tro-moc.md](references/quan-tro-moc.md) when a new fixed test exists or a region deadline arrives.

## Hold the game rules

- Keep player facing files and every word the page shows as pure game, never saying what a quest trains in real life. Keep the real calculation in gamemaster.md and hold the banned words line there for all player text.

- Give characters, lands, items, moves, the page and the fixed test English names or short coined Latin letter names in the frame source game flavour, never Vietnamese, never a real person name and never with an article. Use plain user language words from the game world for repeated unit words, never the real pursuit words, one word per thing.

- Write for understanding as the core rule. Use proper names sparingly in the frame language, give each name a half sentence saying what it is at first appearance and carry everything else in plain user language prose. Treat a paragraph the reader cannot follow without holding a handful of new names as wrong however good the names are.

- Ban luck in a score, a counted daily streak, a leaderboard and money, profit or loss anywhere in scoring or rewards, always. Invent every name in the concept stage, declare it in the gamemaster.md vocabulary table and use only that in the page, player files and narration. Treat a name from the forex example appearing in a non forex game as a defect.

- Never ask about the player taste in games to generate concepts. Draw concepts from the frame library when left to itself, and treat a picture the user volunteers as their decision that wins, asking where they want story inspiration from only on that road.

- Never re-ask what the plan file already records. Treat approval as a direct yes only, and treat a question, praise, silence or a timed out or declined choice as approving nothing.

- Name the game directory with the pursuit in kebab-case ASCII folded short form plus four hex characters from `openssl rand -hex 2`, drawn when the task directory is created, unless the user names an existing task directory to build in. Never join an existing directory by guessing it is the same pursuit. Ask once whether to use a different slug or overwrite when that game folder exists without a plan file, and move existing files into a version folder first when overwriting so nothing is lost. Create the directory only after entry conditions pass.

- Follow the user language for game content while keeping file names inside a game as the fixed English game terms. Tell the user plain things and explain skill own words where first used. Write the plan body for someone who has not seen the chat in plain words with one idea per sentence, keeping slice and stage words only in its state block.

- End the run with the plan file path and the stage facts the references require, including skill map sources with tiers for stage 1, frames offered and locked for stage 2, estimates to recalibrate and check results per slice for stage 3 and tool picks plus final check lines for stages 4 and 5. Give no summary of the map or concept itself, because the file is the summary.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Use iflow_flow instead when the user wants video game software built rather than a practice game run by a narrator. Use iflow_explore instead when the user wants to discuss why games engage without building one.
