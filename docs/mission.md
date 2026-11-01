# Mission

Build the best, most amazing ultimate modpack. Bones Ascension grows every day; the daily routine always adds to it.

## Daily rules
1. Check open PRs and `main` first; stack on unmerged work instead of duplicating it.
2. Add new mods every day. Verify each on Modrinth for NeoForge 1.21.1 (slug, version, required deps) before adding. CurseForge-only mods get `"source": "curseforge"`.
3. Every addition needs a `why` and should fit a progression chapter.
4. Improve, not just add: fix slugs, resolve conflicts, trim duplicates, and keep performance and stability healthy.
5. Write `docs/ideas-YYYY-MM-DD.md` with what was added, what was checked and skipped, new ideas, and a short retrospective.
6. Open a draft PR and notify the owner.

## Decisions (2026-11-01)
- **Recipe viewer: EMI, not JEI.** Better search, recipe tree and favourites; it loads JEI plugins, so Create, AE2, Mekanism and Ars keep their integrations. Next run: swap `jei` for `emi` in `pack.json` (EMI 1.1.24 for 1.21.1 verified) and confirm no mod hard-requires JEI.
- **Chapters, in build order:** Power Grid, then Logistics, Economy, Programming (CC: Tweaked), Exploration/Dungeons. Power Grid first because it gates Mekanism.
- **CC: Tweaked: yes.** Add `cc-tweaked` (1.120.2 verified) with the Programming chapter.
- **Tooling order:** `scripts/lock.py` first, then a CI workflow running `scripts/validate.py`, then a server pack export script built on the lockfile.
- **Launch testing:** once the lockfile exists, CI does a headless dedicated-server boot smoke test. Client-side checks stay manual.
- **Per-mod chapter tags:** add a `chapter` field to every mod in `pack.json` starting next run; `validate.py` will require it.
- **Config tuning:** after the first successful server boot; `almostunified` priorities and Create/Mekanism power balance first.
- **Questbook:** build our own FTB Quests chapters as SNBT in the pack, one chapter per run, in the order above.
- **Bones Core:** archive it (Fabric-only, no use in a NeoForge pack) unless the owner objects.
- **Vanilla+ variant:** postponed until the shared `lists/*.json` split exists.
