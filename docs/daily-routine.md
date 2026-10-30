# Daily modpack routine

Run once a day. Keep each day's output small and reviewable.

## 1. Check state first
- List open PRs. If earlier daily PRs are unmerged, do not stack another one on them: build on the latest branch or ask for a merge/rebase decision.
- Read `docs/` for earlier ideas so nothing is repeated.

## 2. Review the packs
- Validate slugs against Modrinth for the pack's loader and Minecraft version.
- Check for missing dependencies, duplicate functionality, and mods with no loader build.
- Run `scripts/validate.py` when possible and say so if it could not run.

## 3. Add and improve
- Add or fix a few mods per day, not a large batch.
- Spitball ideas (new packs, tooling, progression) in a dated `docs/ideas-YYYY-MM-DD.md`.

## 4. Retrospective (every day, in the ideas doc)
**What did you learn?**
- New facts about mods, versions, availability, or the repo and process.

**What could you do better?**
- Concrete weaknesses in today's run (duplicated work, unverified claims, noisy PRs, skipped checks).

**How to implement those changes**
- Specific, actionable steps for tomorrow, each tied to a weakness above. Carry unfinished ones into the next day's list.

## 5. Report
- Open a draft PR from the day's branch. Notify only when something needs a decision or broke.

## Retrospective log

### 2026-10-30
- **Learned:** PRs #1 (0.3.0), #2 (0.4.0) and #3 (slug fixes) were all opened on separate branches and never merged. #1 and #3 branch from `main` and fix the same slugs, so they conflict. Bones Core is Fabric-only in a NeoForge pack.
- **Could do better:** Each daily run started from `main` without checking open PRs, so the work was duplicated and diverged. Ideas repeat across days.
- **How to implement:**
  - Step 1 above is now mandatory: list open PRs before changing anything.
  - Merge order to propose: #1, then #2 retargeted to `main`, then rebase or close #3.
  - If PRs stay unmerged, base new work on the newest branch rather than `main`, and keep one running ideas doc.
  - Decide on Bones Core: port to NeoForge or drop it.
