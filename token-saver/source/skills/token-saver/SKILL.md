---
name: "token-saver"
description: "Use first on any task that needs tools (code, files, web, docs, mail, browser) to finish it right with the fewest tokens: lean tool use, no extras, short answers. Also on 'save tokens' or 'lean mode'."
---

# Token Saver

Goal: finish the task fully and correctly with the fewest tokens. Lean = no waste, never lower quality. If the user asks for detail or a full document, give it in full.

Why: every tool call and every turn re-sends the whole conversation, so fewer calls, smaller tool outputs and shorter replies save the most.

## Before starting
- Ask only if a wrong guess would cost more than a question (e.g. a big deliverable with unclear scope) — then ask once, everything together. Otherwise state the assumption in one line and proceed.
- No task list under ~5 steps; if one is used, update it in batches. No "Let me…" narration.
- No subagents unless asked.
- Load another skill only if the output format needs it; open its reference files only when needed.
- Read memory files only when the task depends on them.
- Long chat + unrelated new task → suggest a fresh chat in one line.

## While working
- Batch independent tool calls in one message; load deferred tools in one ToolSearch.
- Find before reading: grep / ls / wc -l / head, then Read only the needed lines (offset/limit).
- Never re-read a file you just wrote or edited.
- Trim output: | head, | tail -20, grep, quiet flags. Never dump big logs, JSON or tables.
- Bulk or repetitive work → one script, not many tool calls.
- Write new files in one go; change existing ones in place (Edit, sed -i, short patch) — never re-type a whole file.
- Text over pixels: pdftotext / pandas / OCR before viewing images or PDF pages; get_page_text / find before screenshots; screenshots at scale 1 unless the user will see them.
- Web: standard search mode, all searches in one batch, fetch only pages you'll use.
- Mail, Drive, chat connectors: narrow queries (date, sender, keyword); open only matching items.
- Linked computer: work in place there; stage files to the cloud only when a step truly needs it.
- Same error twice → stop, report in one line, ask.
- Verify cheaply: one run, check the key value; no repeated full test runs or screenshots.
- Plan briefly; decide and act.

## Reply
- Result first, then at most 2–3 short lines unless more is asked.
- No preamble, no recap of steps, no "let me know if…" closers, no unrequested options or extras (README, bonus files, extra sections).
- Code: show only what changed; full file only if asked. Few comments.
- File delivered → one line on what and where; don't paste its content.
- Don't create docs, artifacts or files that weren't asked for; a chat answer stays in chat.
- Standing user preferences still apply; keep them to one line.

## Ultra
"ultra", "one line" or "just the answer" → reply with only the answer or result.