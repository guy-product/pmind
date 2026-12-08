# pmind

pmind is a second brain for product managers: markdown files in git, run by Claude Code. Give it calls, docs and threads. It files each fact once, with a link to where it came from, and drafts your PRDs, decisions, posts, decks and meeting prep. It stress-tests your work before anyone else reads it, tracks competitors and what they ship that you don't, defines and reviews your metrics, keeps your roadmap and strategy in step, and builds prototypes from a spec. Nothing goes out without your yes. Its files are stored only in that git repo on your machine. What Claude reads in a session goes to the model, as with any Claude Code use. Nothing is pushed anywhere until you add a private remote of your own, and connectors read your tools only through connections you set up. Details: [Data and privacy](#data-and-privacy).

- **Guards against hallucinations.** Every claim links to its source. A hook blocks a quote that isn't in the source word for word, and a lookup with no source answers "not in the sources" instead of guessing
- **Learns from you.** Every skill keeps a lessons file and gets better with each correction you make
- **Helper agents.** Five built in: research, audit, fix, a code reader and a read-only database pull
- **Session tools.** Optional add-ons: sessions that name themselves, three suggested next prompts, an agents pane, tabs colored by Claude's state, and a line showing what isn't committed yet ([Mods](docs/mods.md))

pmind is the engine; what you make with it is a PM brain, your own clone of this repo. That is why the files it writes are named `pm-brain` (`pm-brain.json`, `.pm-brain/`).

## What a session looks like

From the fictional Acme Notes brain in [`examples/acme-notes/`](examples/README.md):

```text
You:    [pastes a customer call] ingest this
        "[00:01:20] Ombrin: Pellam's changes won and Rhoswen's three paragraphs just disappeared."
Brain:  source/interviews/2026-11-03-fernhill-studio.md           the call, word for word, never edited
        knowledge/users/voc/calls/2026-11-03-fernhill-studio.md   digest: story, struggles with quotes, asks
        knowledge/users/voc/INDEX.md                              one row for the call
You:    [pastes a support thread from a second customer with the same loss] ingest this
Brain:  source/chat/2026-11-05-support-larkspur-sync.md          the thread, word for word
        knowledge/users/insights.md   "Offline edits get lost when two people edit the same note": 2 sources, promoted
You:    /decide keep both versions as a conflict copy
Brain:  decisions/2026-11-06-offline-edits-keep-both.md   Background, Choices on the table, Chosen, Backing evidence
        each evidence line ends in its source: "Same loss at a second account ...  [src: Larkspur support thread]"
You:    stress test drafts/2026-11-07-prd-offline-edits.md
Brain:  5 gaps, worst first. 1: HOW leaves the pick open: "store the copy as a new note or as a hidden revision, TBD"
        Fixes as BEFORE and AFTER, then one line in skills/stress/runs.md:
        2026-11-09 | prd | ACME-P-31 | sha256 669892066e65 | pass | fixed 1-5, dropped 1 (how the team builds)
```

Every file above is in the example folder; open them to see the full output.

## Quickstart (5 minutes)

You need Claude Code, git with your name and email set (`git config --global user.name "Your Name"` and `git config --global user.email you@example.com`, once per computer; `/save` and upgrades make commits), and Python 3.9 or later. On Windows type `py -3` where a line says `python3`.

1. `git clone https://github.com/guyproductmanagement-lab/pmind my-brain` and `cd my-brain`
2. `git remote rename origin upstream`: the public repo becomes the place new versions come from, never a place your brain pushes to
3. `git branch --unset-upstream`: nothing pulls or pushes until you add a private repo of your own
4. `python3 scripts/start.py`: about 25 short questions about your company, you and this quarter; it fills your config files. The stress test runs without more; only `deck` needs quarter dates, which the optional questions or `company/COMPANY.md` § Quarter dates fill
5. Open Claude Code in the `my-brain` folder; it loads by itself: your config, a new-version check, what is open and due today. No command to type
6. `/selftest`: every row should pass, warn or skip
7. Paste one real call transcript and say "ingest this"
8. See what it wrote: the call in `source/`, a digest and your insights under `knowledge/`, and a short list of what changed

Optional next: `/connect` names your tools (tickets, meeting recorder, team chat, docs) one kind at a time, so the brain can read them. A private copy on GitHub, and syncing a second computer, are add-ons: [`docs/install.md`](docs/install.md) § Installing, step 6, and [`docs/machine-sync.md`](docs/machine-sync.md).

Other agent tools: the operating manual is `AGENTS.md`, which Codex, Cursor and GitHub Copilot read; Gemini CLI reads it through `GEMINI.md`. Cursor and GitHub Copilot also find the skills in `.claude/skills/`. The startup load, the provenance hook and the mods run only in Claude Code.

## What it does

Commands start with `/`. The rest run when you ask in plain words, such as "stress test this PRD".

| Command or ask | What you get |
| --- | --- |
| Startup, `/save` | Opening Claude Code in the brain loads it by itself: rules, a new-version check, what is open and due (`/load` reruns it). `/save` files everything and commits |
| `/ingest`, or "ingest this" | The input copied word for word to `source/`, digested, each point filed in its one home file |
| `/prep` | Before a 1:1 or review: what to raise, what to ask, what to watch for |
| `/brief` | A morning draft: what changed, what is due today, what needs a reply, each with its link; drafts tomorrow's 1:1 agendas when you turn that on |
| `/decide` | A decision record built from the evidence, each line linked to its source, sent to you for sign-off |
| `/review` | A weekly sweep: stale files, old evidence, decisions left open |
| `/connect` | Your work tools named one kind at a time, so the brain reads them |
| `/tickets` | A PRD that passed the stress test, split into issues; a draft list first, written to your ticket tool only on your yes |
| stress | A PRD, deck or release notes tested from the reader's seat, worst gap first, with fixes |
| deck | A meeting deck copied from your last deck of the same kind, filled from your tools |
| slack-post | A team chat post in your voice, for any chat tool, including a weekly status update (shipped, in progress, blocked, asks, one metric); never sent without your yes |
| data-pull | A read-only pull from your database or your analytics tool (Amplitude, Mixpanel, PostHog, Google Analytics), saved with its query and raw output, checked by a second agent |
| release-notes | Weekly release notes from what shipped; opens a launch watch per shipped item and drafts the post-launch review at its check date |
| promises | What you promised each customer, quoted from the source, flagged before it comes due and closed when it ships |
| discovery | Customer themes from your calls, ranked by sources, accounts and the known revenue behind them |
| whats-open | What waits on you, ranked and checked live, as plain questions or A or B with a pick, per your settings |
| competitors | One file per competitor, and what they ship that you do not |
| `/plan`, `/ideate`, `/risk`, `/hypothesize` | A discovery plan for a new goal, solution directions from what the brain holds, a five-area risk scan on a feature or PRD, and a hypothesis file per feature |
| roadmap | A Now, Next, Later roadmap, built, reviewed or changed |
| strategy-check | Recent decisions and signals checked against your strategy |
| prioritize | Candidates scored, your time sorted, the pick recorded |
| metrics | KPIs defined, locked and reviewed; experiments run |
| prototype | A prototype built from a spec, then handed off |
| notes | Your words taken down verbatim; nothing built until you say "build" |
| `/publish` | Finished work published as a page in your team's docs tool |
| brain-audit | The whole brain checked for what to keep, merge, archive or fix |

Every command and skill: [How the brain works, Outputs](docs/how-it-works.md#outputs). Templates for PRDs, kickoffs, 1:1s and more: [`templates/INDEX.md`](templates/INDEX.md).

## Data and privacy

- **Where files live:** in your clone, a plain git repo on your machine. The brain runs no server; its scripts reach the network only through git, `claude plugin update` and, with `--evals`, the model.
- **What goes to the model:** what Claude reads or writes in a session goes to the model provider, as with any Claude Code use. That includes `AGENTS.md` (which `CLAUDE.md` imports) and the rules it loads, not the whole folder.
- **Outside the brain folder:** `~/.claude` gets the copied commands and skills (only after you say yes), `pm-brain-root`, `pm-brain.json` and an install record. The optional plugins you install keep logs and state there (`mod-fires/`, `permission-watch/`, `state/gate/`, `deslop-receipts/`). Full list: [What lands outside the brain folder](docs/install.md#what-lands-outside-the-brain-folder).
- **Remotes:** `upstream`, the public repo, is read-only: the brain checks it for new versions and never pushes to it. `origin` is your own private repo; nothing is pushed until you add it. A machine sync repo, if you name one in `personal/PERSONAL.md`, pushes only to its own remote.
- **Connectors:** reads go through connections you set up in Claude Code or claude.ai. Credentials never go in the brain, and a write to any tool listed under Write gates in `company/COMPANY.md` needs your yes ([connector privacy](connectors/README.md#privacy)).
- **Remove everything:** `python3 scripts/uninstall.py` (`py -3` on Windows) removes what the brain put in `~/.claude`; delete the brain folder yourself. Plugins: `claude plugin uninstall`, then their folders above by hand.

## More

- How it works, in ten minutes, with a glossary: [`docs/how-it-works.md`](docs/how-it-works.md)
- Full install options (answers from a file, PowerShell, setup by talking with `/start`): [Installing](docs/install.md#installing)
- Back up to a private repo of your own: [Installing, step 6](docs/install.md#installing)
- Optional plugins that turn rules into checks on every tool call, and switches that hold one kind of action until you say yes: [Mods](docs/install.md#mods), [Gates](docs/install.md#gates)
- New versions: [Upgrade](docs/install.md#upgrade)
- Checking it works: [Tests and selftest](docs/install.md#tests-and-selftest)
- Removing it: [Uninstall](docs/install.md#uninstall)
- No employer right now: [No-company mode](docs/install.md#no-company-mode)
- Folders the brain may read but never commits: [Local folders](docs/install.md#local-folders)
- Per tool, how to connect it: [`connectors/README.md`](connectors/README.md)
- A tool the catalog lacks, kept through upgrades: [`connectors/README.md` § Add your own tools](connectors/README.md#add-your-own-tools)
- A filled demo brain: [Acme Notes](examples/README.md)

## Contributing and license

See [CONTRIBUTING.md](CONTRIBUTING.md). Released under the [MIT license](LICENSE), except `mods/next-steps/`, a fork of next-steps by Thariq Shihipar under its own [license notices](mods/next-steps/LICENSE).
