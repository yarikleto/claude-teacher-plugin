---
name: reset-progress
description: Clear the student's saved learning progress by moving it into a dated archive, after showing exactly what is affected and getting a typed confirmation. Use only when the student clearly asks to erase, reset, wipe or start over with their saved progress.
user-invocable: false
---

# Reset saved progress

Saving and loading progress: in this turn, before you run the save helper or read any of this plugin's files, load the save-progress skill; it is what allows both. Follow `${CLAUDE_PLUGIN_ROOT}/references/saving-progress.md` (read it once per session). Session id: `${CLAUDE_SESSION_ID}`.

A reset does not delete anything. It renames the progress folder to a dated archive beside it, so a reset made by mistake can be undone.

## 1. Show what is affected

Call `status` and read the `folder` it returns. If nothing has been saved, say so and stop.

Tell the student:

- the exact folder;
- that it holds their profile, topics, quiz results, review cards and session history for **every** course they study with this tutor, not only this folder's;
- that it will be moved to an archive next to it, not deleted;
- that the files in this learning folder (their notes and diagrams in `docs/`, and the folder's setup) stay as they are.

## 2. Ask for a typed confirmation

Ask: "Type YES to archive this progress folder." Wait for a new message. Only `YES`, in any letter case, confirms. The request that started this skill is not the confirmation, and neither is anything said earlier. Any other reply cancels: say nothing was changed.

## 3. Archive

Call `archive` with `confirm_path` set to exactly the folder shown in step 1. Use only this operation: never remove or move the folder with shell commands.

Report the `archived_to` path from the answer. Explain that renaming that folder back restores everything, and that they can delete the archive themselves when they are sure. If the helper refuses, tell them why and change nothing.

After a reset, the next lesson starts fresh; this folder stays a learning folder.
