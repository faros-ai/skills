[![Faros Skills · AI Year in Review. Turn your coding sessions into a private yearbook.](docs/faros-skills.png)](#make-your-wrap)

# Make your wrap

Paste this into **Codex, Claude Code, Cursor, GitHub Copilot, Gemini CLI or Antigravity** on the computer where you use it.

```text
Install the Year in Review skill from
https://github.com/faros-ai/skills/tree/main/skills/ai-year-in-review
and make my wrap.
```

Your agent picks the right package for macOS, Windows or Linux. It may ask for permission to install and run the skill. The public install works without a GitHub account.

## What you get

Your **private yearbook** tells the story of what you built, month by month. See which projects you kept coming back to. With enough activity, you’ll also get a four-letter code for one of 16 AI types.

Your **share card** sums up the year in one image, with a caption and a link you can send to friends. Here's an example from Riley's fictional year.

[![Riley's share card. FICS, The Craftsperson. 250 sessions, 3,441 prompts and 238 active days.](docs/sample-card.png)](docs/sample-card.png)

[Download Riley's sample yearbook (HTML)](https://github.com/faros-ai/skills/raw/refs/heads/main/docs/demo.html)

**The full yearbook stays on your computer.** Anyone with the link can read the card. If you ask your agent to write stories, it may send selected session excerpts to its model provider.

## Skill catalog

| Skill | Version | Plugin ID |
| --- | --- | --- |
| [AI Year in Review](plugins/ai-year-in-review) | 1.0.0 | `ai-year-in-review@faros-public` |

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

If you installed with the prompt, ask your agent to **check for a Year in Review update**. The skill also checks for a new version at most once a week when you use it. The check sends no session data. You choose when to upgrade.

<details>
<summary>Plugin updates and version checks</summary>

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

For a direct installation, set `FAROS_YEAR_REVIEW_UPDATE_CHECK=0` to turn off weekly checks.

</details>

## Feedback

[Report an issue](https://github.com/faros-ai/skills/issues/new) with your agent, operating system and what went wrong. Keep transcripts, private yearbooks and personal details out of public reports.

[Faros AI](https://www.faros.ai/) · [Release notes](https://github.com/faros-ai/skills/releases)
