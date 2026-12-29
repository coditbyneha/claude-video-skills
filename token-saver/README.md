# token-saver

Claude does the same work with fewer steps and shorter answers. It works with any task.

![A long normal answer next to a one-line answer](preview.png)

## Files in this folder

| File | What it is |
|---|---|
| [**token-saver.skill**](https://github.com/coditbyneha/claude-video-skills/raw/main/token-saver/token-saver.skill) | The skill. Download this file and add it to Claude |
| [source](source/skills/token-saver) | The same skill, open, so you can read what is inside |

## What you give and what you get

- **You give:** Nothing extra. Use it with any task.
- **You get:** The same result with a short answer, so you use less of your Claude limit.

## Say this

```text
Lean mode.
```

## How this skill works

1. Claude asks a question only when a wrong guess would cost more than the question.
2. It does several small steps together, not one by one.
3. It opens only the part of a file that it needs.
4. It gives the result first, then 2 or 3 short lines.

## Tips for a better result

- Say “just the answer” to get only the answer.
- Ask for more detail when you need it.

---

New here? The [workflow on the main page](../README.md#workflow) shows how to add a skill and use it.
