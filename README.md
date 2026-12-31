# pmind

A second brain for product managers, run by Claude Code, Codex or another coding agent. Give it your calls, docs and chat threads. It remembers every fact with a link to where it came from, and drafts from there. Nothing goes out without your yes, and your files stay on your machine ([details](brain/docs/privacy.md)).

What it does for you:

- **First drafts from your own notes.** PRDs, roadmaps, decks, posts, meeting prep and prototypes
- **Checked before it goes out.** A separate review reads each draft the way its reader would
- **Tracks competitors.** One profile each, and what they ship that you don't
- **Doesn't make things up.** Every claim links to its source; with no source it says "not in the sources" instead of guessing
- **Learns from you.** Gets better with each correction you make

## See what it finds across your sources

[![pmind in three columns: your sources, its memory and the findings, with the Decisions box and its paths lit](https://guy-product.github.io/pmind/sources-dark.png)](https://guy-product.github.io/pmind/sources/)

[Open the interactive page](https://guy-product.github.io/pmind/sources/). Hover over any box to see which sources and findings it connects. The findings are made-up examples.

## Try it

```bash
claude "install pmind from https://github.com/guy-product/pmind using its brain/docs/install.md"
cd my-brain; claude "/start"
```

In Codex or [another coding agent](brain/docs/install.md#other-agent-tools), this one works in PowerShell, Mac and Linux, and prints how to start:

```bash
git clone https://github.com/guy-product/pmind my-brain; git -C my-brain -c 'alias.deploy=!bash brain/core/scripts/deploy.sh' deploy
```

In Claude Cowork or the Claude desktop app, use [pmind-plugin](https://github.com/guy-product/pmind-plugin).

In any other app that works in a local folder (such as Codex, Cursor or Gemini CLI), paste this prompt:

```text
Install pmind from https://github.com/guy-product/pmind: read its brain/docs/install.md and follow the part for an agent asked to install it.
```

## See how data moves through it

[![pmind data flow map: inputs, intake, stores, transforms, checks and outputs, with one path lit](https://guy-product.github.io/pmind/flow-v12.png)](https://guy-product.github.io/pmind/)

[Open the interactive map](https://guy-product.github.io/pmind/). Click any box to light its path, from the inputs that feed it to the outputs it reaches.

## More

[Every command](brain/docs/commands.md) · [How it works](brain/docs/how-it-works.md) · [Data and privacy](brain/docs/privacy.md) · [Connect your tools](brain/connectors/README.md) · [Upgrade](brain/docs/install.md#upgrade) · [Uninstall](brain/docs/install.md#uninstall)

MIT license ([LICENSE](LICENSE)), except `brain/core/mods/next-steps/`, a fork of next-steps by Thariq Shihipar ([its license](brain/core/mods/next-steps/LICENSE)). Contributing: [CONTRIBUTING.md](brain/docs/CONTRIBUTING.md).
