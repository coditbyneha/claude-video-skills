# Claude skills for reels and videos

You give Claude your raw clips or photos and one line of text. The skill tells Claude how to edit them, and you get a finished video.

Made by **Neha Rajput** ([CoditByNeha](https://www.coditbyneha.com)). Free to use.

[Workflow](#workflow) · [Skills](#skills) · [Add all skills with one link](#add-all-skills-with-one-link) · [Common problems](#common-problems)

## Workflow

![Choose a skill, download it, add it to Claude, send your raw files, get the edited video](images/workflow.png)

1. **Choose a skill** from the list below. Open its folder and look at the raw and edited video.
2. **Download** the `.skill` file from that folder.
3. **Add it to Claude.** On a computer, open [claude.ai/plugins](https://claude.ai/plugins). Click **Add**, then **Upload plugin**, and choose the file. You do this only once for each skill.
4. **Send your raw files.** Open a new chat, attach your files and send the “Say this” line from the skill's page.
5. **Get your edited video.** Download it from the chat. Watch it once with sound before you post it.

Before the first time, open **Settings › Capabilities** in Claude and turn on **Code execution and file creation** (it can also be called **Create and edit files**). Skills work on the Free plan and on all paid plans.

## Skills

<table>
<tr>
<td width="50%"><a href="sketch-reel-editor"><img src="images/sketch-reel-editor.gif" width="100%" alt="Raw drawing clips next to the edited reel"></a></td>
<td><h3><a href="sketch-reel-editor">sketch-reel-editor</a></h3>Turns your drawing clips and one song into a reel, with cuts on the beat.<br><br><a href="sketch-reel-editor">See how it works</a><br><a href="https://github.com/coditbyneha/claude-video-skills/raw/main/sketch-reel-editor/sketch-reel-editor.skill">Download the skill</a></td>
</tr>
<tr>
<td width="50%"><a href="step-photos-reel"><img src="images/step-photos-reel.gif" width="100%" alt="Six recipe photos next to the finished reel"></a></td>
<td><h3><a href="step-photos-reel">step-photos-reel</a></h3>Turns one photo for each step into a RAW and AFTER EDIT reel. Good for recipes and DIY.<br><br><a href="step-photos-reel">See how it works</a><br><a href="https://github.com/coditbyneha/claude-video-skills/raw/main/step-photos-reel/step-photos-reel.skill">Download the skill</a></td>
</tr>
<tr>
<td width="50%"><a href="raw-vs-edit-reel"><img src="images/raw-vs-edit-reel.gif" width="100%" alt="A raw store photo, the AI clip and the finished side-by-side reel"></a></td>
<td><h3><a href="raw-vs-edit-reel">raw-vs-edit-reel</a></h3>Shows your raw photo or clip and the AI-edited clip side by side in one reel.<br><br><a href="raw-vs-edit-reel">See how it works</a><br><a href="https://github.com/coditbyneha/claude-video-skills/raw/main/raw-vs-edit-reel/raw-vs-edit-reel.skill">Download the skill</a></td>
</tr>
<tr>
<td width="50%"><a href="insta-reel-captions"><img src="images/insta-reel-captions.gif" width="100%" alt="A talking video without captions next to the same video with captions"></a></td>
<td><h3><a href="insta-reel-captions">insta-reel-captions</a></h3>Adds clean white captions to a video of you talking. Hindi words are written in English letters.<br><br><a href="insta-reel-captions">See how it works</a><br><a href="https://github.com/coditbyneha/claude-video-skills/raw/main/insta-reel-captions/insta-reel-captions.skill">Download the skill</a></td>
</tr>
<tr>
<td width="50%"><a href="event-film-playlist"><img src="images/event-film-playlist.gif" width="100%" alt="Raw phone clips next to the edited event film"></a></td>
<td><h3><a href="event-film-playlist">event-film-playlist</a></h3>Turns a folder of event videos into one full film and a playlist of short parts.<br><br><a href="event-film-playlist">See how it works</a><br><a href="https://github.com/coditbyneha/claude-video-skills/raw/main/event-film-playlist/event-film-playlist.skill">Download the skill</a></td>
</tr>
<tr>
<td width="50%"><a href="event-video-studio"><img src="images/event-video-studio.gif" width="100%" alt="One long recording next to the short highlights video"></a></td>
<td><h3><a href="event-video-studio">event-video-studio</a></h3>Edits one long event recording into highlights, a full video or one clip for each activity.<br><br><a href="event-video-studio">See how it works</a><br><a href="https://github.com/coditbyneha/claude-video-skills/raw/main/event-video-studio/event-video-studio.skill">Download the skill</a></td>
</tr>
<tr>
<td width="50%"><a href="smart-video-editor-pro"><img src="images/smart-video-editor-pro.gif" width="100%" alt="A 30-second film next to the 20-second edited film"></a></td>
<td><h3><a href="smart-video-editor-pro">smart-video-editor-pro</a></h3>Cuts, joins, crops, resizes or speeds up any video. You only say what to change.<br><br><a href="smart-video-editor-pro">See how it works</a><br><a href="https://github.com/coditbyneha/claude-video-skills/raw/main/smart-video-editor-pro/smart-video-editor-pro.skill">Download the skill</a></td>
</tr>
<tr>
<td width="50%"><a href="token-saver"><img src="images/token-saver.png" width="100%" alt="A long normal answer next to a one-line answer"></a></td>
<td><h3><a href="token-saver">token-saver</a></h3>Claude does the same work with fewer steps and shorter answers. It works with any task.<br><br><a href="token-saver">See how it works</a><br><a href="https://github.com/coditbyneha/claude-video-skills/raw/main/token-saver/token-saver.skill">Download the skill</a></td>
</tr>
</table>

Coming next: perfect-shots, product-short-video, memory-dust-reel, raw-to-smooth-reel.

## Add all skills with one link

You can also add the skills from this page without downloading any file:

1. Open [claude.ai/plugins](https://claude.ai/plugins). Click **Add**, then **Add marketplace**.
2. Paste this link:

   ```text
   https://github.com/coditbyneha/claude-video-skills
   ```

3. Choose the skills that you want.

When a skill here gets better, click **Check for updates** in Claude to get the new version.

## Common problems

| Problem | What to do |
|---|---|
| The skill does not start | Type `/` in the chat and choose the skill. Also check that code execution is on |
| Your menu says Customize, not Plugins | Open Customize, then Skills, and click **Upload skill** |
| Claude cannot download a font or a speech model | Open Settings › Capabilities and turn on **Use the internet while making files** |
| Your video is too big to attach | Make it shorter, or export it in 1080p |
| You reach your Claude limit | Video work uses more of your limit than a normal chat. Try a shorter video first |

## Before you post

- Use only songs that you are allowed to use.
- Ask people before you post a video that shows their face. For children, ask the parents or the school.

## Licence and credits

- The skills are free to use, change and share under the [MIT licence](LICENSE). Please keep the name Neha Rajput (CoditByNeha) with them.
- The sample photos and videos belong to Neha Rajput. Use them only to test the skills.
- event-film-playlist includes the Lato fonts by Łukasz Dziedzic (SIL Open Font License).
- The stickman film in smart-video-editor-pro was made with prompts from [Stickman Video Director](https://github.com/kaomei/stickman-video-director) by kaomei. It is a free skill for stickman stories, and it is not made by me.
- This is not an official Claude or Anthropic project.

Questions or ideas? Open an [issue](https://github.com/coditbyneha/claude-video-skills/issues) here.
