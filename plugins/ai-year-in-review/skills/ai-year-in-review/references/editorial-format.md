# Editorial input

Use `render --inventory INVENTORY --editorial STORIES`. The inventory comes from the local scanner. Each ID in `sources` must exist in its `index`. File paths are omitted from the generated HTML unless the caller explicitly uses `--include-source-links`.

The editorial file is JSON. The composer may include as few or as many supported roles as it can substantiate. Cover, counts, the AI type when enough history exists, and the ending appear automatically. Keep the unofficial promotion personal. The four-letter type comes from the inventory and has its own slide. Read the [rubric](editorial-rubric.md) for what makes each role worth including.

```json
{
  "version": 2,
  "slides": {
    "tools": {
      "title": "You turn cleanup into a tool.",
      "body": ["In two projects, you replaced a recurring manual check with a small script."],
      "sources": ["an-id-from-the-inventory", "another-id"],
      "art": {
        "file": "artwork/rehearsal-checklist.webp",
        "alt": "A rehearsal checklist beside a handwritten cue sheet.",
        "kind": "artifact"
      }
    },
    "moves": {
      "title": "The work got easier to repeat.",
      "cards": [
        {"tag": "April", "title": "Made the first rehearsal repeatable", "body": "A saved fixture let a second person repeat the same checks.", "selector": "April"}
      ],
      "sources": ["a-source-id"]
    },
    "change": {
      "title": "From answering questions to keeping the answers.",
      "moments": [
        {"label": "March", "body": "You asked for the next step in a single migration."},
        {"label": "November", "body": "You drafted a runbook for everyone who would migrate later."}
      ],
      "sources": ["another-source-id", "more-source-id"]
    }
  },
  "months": {
    "2026-04": {
      "title": "The repeatable rehearsal",
      "body": "A saved fixture and a clean rerun.",
      "sources": ["a-source-id"]
    }
  }
}
```

Roles are `catchphrase`, `tools`, `hill`, `critic`, `craft`, `privacy`, `moves`, `partner`, `cast`, `channel`, and `change`. Use one reveal per screen. A title can include a vertical bar for a deliberate line break.

- Keep titles to 68 characters and body copy to one paragraph of up to 145 characters. These limits also apply to featured months. Cite only sessions whose first and last prompt dates overlap that month. Confirm the specific event in the dated evidence.
- Moves and cast take one to three cards. Each card gets a 20-character tag, a 56-character title, and up to 120 characters of body copy.
- Change takes two or three dated moments of up to 85 characters each. A fictional channel takes two or three rows under `threads`, each an array of topic, verified result, and outstanding question. Each cell has up to 42 characters.
- Add optional artwork to `tools`, `craft`, `privacy`, or `partner`. Put a distinct JPEG, PNG, or WebP of at most 2 MB per spread inside the editorial JSON directory. Set `kind` to `artifact` for images from the work and `illustration` for generated or representative imagery. Use descriptive alt text. The renderer embeds the chosen files, so the report can open offline.
- Version 1 editorial files still render with their original copy. Old built-in artwork keys are ignored. Switch the file to version 2 to apply the shorter limits and add new imagery.

For a carousel card supported by a specific session, add an optional `sources` array inside that card. Each ID must also appear in the enclosing slide’s `sources`. Cards without their own citations offer the enclosing slide’s receipts: leave the key out for those, because an empty `sources` array is rejected.

The scanner counts dated prompts from local transcripts and supplied cloud archives. The observed span can contain gaps, and a provider session ID can occur in both sources. Preserve clear language, avoid invented rankings, and show the stage an outcome actually reached.
