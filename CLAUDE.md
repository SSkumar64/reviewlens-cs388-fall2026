@AGENTS.md

## Claude Code notes
- Start from the repository root. `.claude/settings.json` anchors file-tool read-deny rules to the project location; do not work around them.
- These rules are not an OS sandbox. Approved pipeline scripts can process local inputs and return summaries; never echo protected contents into chat.
- Use Sonnet for routine task work and Opus for reviews (B2, report review). `/clear` between tasks.
- Open PRs with `gh`; end PR bodies with the Claude Code attribution line.
