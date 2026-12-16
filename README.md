[![Faros Skills · AI Year in Review. Turn your coding sessions into a private yearbook.](docs/faros-skills.png)](#make-your-wrap)

# Make your wrap

Paste this into **Codex, Claude Code, Cursor, GitHub Copilot, Gemini CLI or Antigravity** on the computer with your sessions.

```text
Install the Year in Review skill from
https://github.com/faros-ai/skills/tree/main/skills/ai-year-in-review
and make my wrap.
```

Your agent picks the right package for macOS, Windows or Linux. It may ask for permission to install and run the skill. The public install works without a GitHub account.

## What you get

Your **private yearbook** tells the story of what you built, month by month. See which projects you kept coming back to. With enough activity, you’ll also get a four-letter code for one of 16 AI types.

Your **share card** shows your session, prompt and active day counts, plus your title and AI type if available. You get an image, a caption and a link. Here’s Riley’s fictional example.

[![Riley's share card. FICS, The Craftsperson. 250 sessions, 3,441 prompts and 238 active days.](docs/sample-card.png)](docs/sample-card.png)

[Open Riley’s sample yearbook](https://faros-ai.github.io/skills/demo.html) · [Try the install page](https://faros-ai.github.io/skills/#install)

**The full yearbook stays on your computer.** If you ask your agent to write stories, it may send selected session excerpts to its model provider. Preview your card before sharing. Opening the link or fetching its preview sends the visible year, type, counts and optional title to Faros to render the card. Anyone with the link can read it.

## Skill catalog

| Skill | Version | Plugin ID |
| --- | --- | --- |
| [AI Year in Review](plugins/ai-year-in-review) | 1.0.3 | `ai-year-in-review@faros-public` |

## Optional marketplace install

Already used the prompt above? You're all set. If you prefer to manage plugins through your agent, choose one of the options below.

<details>
<summary><strong>Codex</strong></summary>

```sh
codex plugin marketplace add https://github.com/faros-ai/skills.git
codex plugin add ai-year-in-review@faros-public
```

</details>

<details>
<summary><strong>Claude Code</strong></summary>

```sh
claude plugin marketplace add https://github.com/faros-ai/skills.git
claude plugin install ai-year-in-review@faros-public
```

</details>

Start a new session and ask your agent to **make my AI year in review**.

## Updates

Ask your agent to **check for a Year in Review update**. When you use the skill, it also reads a public version file on GitHub at most once a week. That check sends no session data. Set `FAROS_YEAR_REVIEW_UPDATE_CHECK=0` to turn it off.

<details>
<summary>Plugin updates</summary>

**Codex**

```sh
codex plugin marketplace upgrade faros-public
codex plugin add ai-year-in-review@faros-public
```

**Claude Code**

```sh
claude plugin marketplace update faros-public
claude plugin update ai-year-in-review@faros-public
```

You can also enable automatic updates under `/plugin` → Marketplaces in Claude Code. Start a new session after updating a plugin.

</details>

## Feedback

[Report an issue](https://github.com/faros-ai/skills/issues/new) with your agent, operating system and what went wrong. Keep transcripts, private yearbooks and personal details out of public reports.

[Faros AI](https://www.faros.ai/) · [Release notes](https://github.com/faros-ai/skills/releases)
