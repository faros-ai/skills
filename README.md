# Faros skills

## Make your AI year in review

Paste this into Codex, Claude Code, Cursor, GitHub Copilot, Gemini CLI or Antigravity on the computer with your sessions.

> Install the Year in Review skill from https://github.com/faros-ai/skills/tree/main/skills/ai-year-in-review and make my wrap.

The first run downloads a verified package for your platform. Your agent may ask for permission to install files and run the skill. No GitHub account is required.

[See a fictional yearbook](https://faros-ai.github.io/skills/demo.html) · [Make your wrap](https://faros-ai.github.io/skills/)

The yearbook stays on your computer. Anyone with a share link can read the information on the card. Preview it before sharing. If you request written stories, the agent may send selected excerpts to its model provider.

## Browse the catalog

### [AI Year in Review](skills/ai-year-in-review) · 1.0.0

Turn your AI sessions into a private yearbook, discover your AI type and share a card with your stats.

> Install the skill from https://github.com/faros-ai/skills/tree/main/skills/ai-year-in-review and run it. Make my AI year in review.

Plugin ID `ai-year-in-review@faros-public`

## Optional marketplace install

Use this route if you prefer to manage plugins in your agent. Choose one install method per skill. Adding the marketplace lets you browse before you install anything.

### Codex

```sh
codex plugin marketplace add https://github.com/faros-ai/skills.git
codex plugin add ai-year-in-review@faros-public
```

### Claude Code

```sh
claude plugin marketplace add https://github.com/faros-ai/skills.git
claude plugin install ai-year-in-review@faros-public
```

Start a new session and ask for your wrap. To use another skill, substitute its plugin ID in the second command.

## Updates

For a direct install, ask your agent to check for a Year in Review update. When you use the skill it also checks a public version file on GitHub at most once a week. It sends no session data. You decide whether to upgrade. Set `FAROS_YEAR_REVIEW_UPDATE_CHECK=0` to disable automatic checks.

For a marketplace install, your agent manages plugin versions. To refresh manually in Codex, run `codex plugin marketplace upgrade faros-public` and then `codex plugin add ai-year-in-review@faros-public`. In Claude Code, run `claude plugin marketplace update faros-public` and then `claude plugin update ai-year-in-review@faros-public`. You can turn on automatic updates under `/plugin` → Marketplaces in Claude Code. Start a new session after an update.
