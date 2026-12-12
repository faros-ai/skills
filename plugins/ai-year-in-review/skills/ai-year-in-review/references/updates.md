# Update Year in Review

Use the installation that handled the request. Check the version with `sh ./run update --check` or `.\run.cmd update --check`. The weekly check reads the same public version file without sending session data. A failed lookup leaves the current version usable.

After the person asks to upgrade or accepts an offer, choose the matching route.

* **Direct skill**. From the parent of the installed folder run `sh ./ai-year-in-review/run update --to VERSION` on macOS or Linux or `.\ai-year-in-review\run.cmd update --to VERSION` on Windows. Substitute the exact newer tag reported by the check, including its leading `v`. If the installer detects local changes or a conflicting skill, stop and report the conflict. Leave user files and previous versions alone.
* **Codex plugin**. Run `codex plugin marketplace upgrade faros-public` followed by `codex plugin add ai-year-in-review@faros-public`.
* **Claude Code plugin**. Run `claude plugin marketplace update faros-public` followed by `claude plugin update ai-year-in-review@faros-public`.

Use the plugin manager when the skill is under `plugins/cache`. Check the installed plugin ID and version before and after. Never edit the plugin cache or install a second copy as a workaround. If the marketplace has advanced beyond the version the person approved, reconfirm before changing versions.

Verify the new installation with its `run --help` launcher. This also refreshes the shared session tools on first use. Recommend starting a new session to pick up the new instructions.
