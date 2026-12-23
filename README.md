# pmind

A second brain for product managers, run by Claude Code. Give it your calls, docs and chat threads. It remembers every fact with a link to where it came from, and drafts from there. Nothing goes out without your yes, and your files stay on your machine ([details](brain/docs/privacy.md)).

What it does for you:

- **First drafts from your own notes.** PRDs, roadmaps, decks, posts, meeting prep and prototypes
- **Checked before it goes out.** A separate review reads each draft the way its reader would
- **Tracks competitors.** One profile each, and what they ship that you don't
- **Doesn't make things up.** Every claim links to its source; with no source it says "not in the sources" instead of guessing
- **Learns from you.** Gets better with each correction you make

## See how data moves through it

[![pmind data flow map: inputs, intake, stores, transforms, checks and outputs, with one path lit](https://guy-product.github.io/pmind/flow-v11.png)](https://guy-product.github.io/pmind/)

[Open the interactive map](https://guy-product.github.io/pmind/). Click any box to light its path, from the inputs that feed it to the outputs it reaches.

## Try it (about 5 minutes)

Needs Claude Code and git, with your git name and email set (`git config --global user.name "Your Name"` and `git config --global user.email "you@example.com"`, once per machine).

```bash
git clone https://github.com/guy-product/pmind my-brain
cd my-brain
bash brain/core/scripts/deploy.sh
claude
```

On Windows in PowerShell, run the deploy line as `& "$env:ProgramFiles\Git\bin\bash.exe" brain/core/scripts/deploy.sh`: `bash` is not on the PowerShell path. In Git Bash the lines above work as they are.

Install takes under a minute. Then type `/start`: about 25 short questions, one at a time, about 4 minutes; skip any you like. After that, paste a call or a doc and say "ingest this".

Or tell Claude Code: "install pmind from https://github.com/guy-product/pmind using its brain/docs/install.md".

In Claude Cowork or the Claude desktop app, use the same brain as a plugin: [pmind-plugin](https://github.com/guy-product/pmind-plugin).

## More

[Every command](brain/docs/commands.md) · [How it works](brain/docs/how-it-works.md) · [Data and privacy](brain/docs/privacy.md) · [Connect your tools](brain/connectors/README.md) · [Upgrade](brain/docs/install.md#upgrade) · [Uninstall](brain/docs/install.md#uninstall)

MIT license ([LICENSE](LICENSE)), except `brain/core/mods/next-steps/`, a fork of next-steps by Thariq Shihipar ([its license](brain/core/mods/next-steps/LICENSE)). Contributing: [CONTRIBUTING.md](brain/docs/CONTRIBUTING.md).
