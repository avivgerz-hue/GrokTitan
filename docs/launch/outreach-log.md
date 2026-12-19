# Outreach log (2026-12-19)

Status: **nothing has been posted anywhere.** Two limits of this session blocked it (see "Blockers"). This file holds the log, the skipped list and drafts written fresh per community, ready for the maintainer or an agent with the right access.

## Preparation done

- Read `README.md`, `docs/getting-started.md` and `docs/launch/social-posts.md`.
- Ran the installer preview into an empty scratch folder: `python3 tools/install.py plan --scope agents-project --project <dir>` reported version 0.12.0-preview.1, 9 skills, 91 files to create, and "Preview only: nothing was written". The folder stayed empty. I did not run `--apply`, the doctor, or the Windows quick start, and I have not tested the skills inside a real Grok Build session. Describe the project as "documented, not live-verified" on that point, as COMPATIBILITY.md does.

## Log

| Date | Place | Link | Status | Replies |
|---|---|---|---|---|
| 2026-12-19 | Reddit, Hacker News, Dev.to, Hashnode | n/a | Not posted: hosts blocked by this session's network policy (HTTP 403 from the proxy) | n/a |
| 2026-12-19 | Awesome lists (GitHub PRs) | n/a | Not posted: this session may only read or write `avivgerz-hue/GrokTitan`, so forking other repositories and opening PRs is out of scope | n/a |

## Blockers

1. **Network:** `www.reddit.com`, `news.ycombinator.com`, `dev.to` and `hashnode.com` are refused by the session proxy. No account for any of them was provided either.
2. **GitHub scope:** read-only search works, but forks and PRs on other repositories are denied.

To proceed, the maintainer can allow those hosts and supply accounts, and add each target repository to the session. Or post by hand with the drafts below.

## Awesome-list candidates (from GitHub search, not yet vetted)

I did not open any list's CONTRIBUTING file (out of scope). Check each for activity, rules and star or age minimums before a PR. Search metadata as of 2026-12-19:

| Repo | Stars | Last push | Note |
|---|---|---|---|
| heilcheng/awesome-agent-skills | 6,514 | 2026-12-14 | Closest topical match |
| hesreallyhim/awesome-claude-code | 60,339 | 2026-12-19 | Claude Code focused; GrokTitan targets Grok, so it may not fit. Check scope |
| sickn33/agentic-awesome-skills | 51,873 | 2026-12-19 | Large; check whether it takes external links |
| RongleCat/awesome-grok-bot | 537 | 2026-10-10 | Grok Bot; check for recent merged PRs before trying |
| e2b-dev/awesome-ai-agents | 31,398 | 2026-12-05 | General agents list; likely a weak fit for a skill pack |
| travisvn/awesome-claude-skills | 16,137 | 2026-04-28 | Last push eight months ago: likely skip |

Entry to adapt to each list's format:

`- [GrokTitan](https://github.com/avivgerz-hue/GrokTitan) - Nine open-source Agent Skills for Grok Build and Grok Bot: task routing, design checks, verification and context planning, with a previewing installer.`

PR title: `Add GrokTitan (Agent Skills for Grok Build and Grok Bot)`. Keep the body to two sentences and say you are the maker. Do not add attribution footers.

## Skipped (with reasons)

- X/Twitter and Threads: excluded by the brief.
- Product Hunt, AlternativeTo, Lobsters, Discord: no access or accounts, and not checked for open-source and free-listing rules.
- Reddit r/programming: its self-promotion rules usually bar this kind of post. Verify before use.
- Anything paid: excluded by the brief.

## Draft: r/grok (one subreddit per day; read its rules first)

**Title:** I made an open-source skill pack for Grok Build, and I would like to know what is missing

**Body:**
I am the maker of this. Coding agents tend to over-plan a one-line fix and under-check a big change, and I wanted something that sizes the task first. GrokTitan is nine Agent Skills (Markdown plus small Python helpers) for Grok Build and Grok Bot:

- A core skill that picks a light or thorough workflow for the task
- Design checks, such as colour contrast and layout
- Engineering and verification guidance: acceptance criteria, typed evidence, honest completion reports
- A context planner that prints what each route would load
- An installer that previews every file, writes only with `--apply`, and uninstalls only what it wrote

Site: https://avivgerz-hue.github.io/GrokTitan/ Repo: https://github.com/avivgerz-hue/GrokTitan (MIT)

It is an independent technical preview (0.12.0-preview.1) and is not affiliated with, endorsed by or supported by xAI. Folder locations come from the official docs but are not yet verified in a live install. What would you add, change or cut?

## Draft: r/opensource

**Title:** GrokTitan: an MIT-licensed set of Agent Skills with an installer that previews before it writes

**Body:**
I maintain GrokTitan, a small open-source project: Markdown skills plus standard-library Python helpers for Grok's coding agent. The part I would most like review on is the installer. It prints every file it would create, does nothing without `--apply`, refuses to overwrite your own files silently, and its uninstall removes only files recorded in its manifest that you have not edited. There is also a read-only doctor command. The tools make no network calls and no telemetry. Known limits are listed in SECURITY.md (no sandbox for benchmark code, unsigned release files, heuristic secret detection). Repo: https://github.com/avivgerz-hue/GrokTitan. Independent preview, not from xAI. Critique of the install design is welcome.

## Draft: Show HN

**Title:** Show HN: GrokTitan, open-source Agent Skills for Grok Build and Grok Bot

**First comment:**
I made this. Agents often spend too long planning small tasks and too little checking big ones, so the core skill sizes the request and picks a light or thorough route. The other eight skills cover design checks (contrast, layout), engineering, verification (acceptance criteria and evidence, with an honest completion status), research, product briefs, context loading, local project memory, and document and data workflows. Skills load on demand, so the context planner can show what a route would pull in. The installer previews all 91 files, needs `--apply` to write, and uninstalls only what it wrote; a read-only doctor checks the result. It is a preview, unsigned, MIT, and not affiliated with xAI. Skill folder locations are from official docs but not live-verified. I would like feedback on the routing rules and on the installer's safety model. I will answer questions here.

(Post only if the maintainer can reply for the first few hours.)

## Draft: Dev.to or Hashnode outline

1. The problem: over-planning small tasks, under-verifying big ones
2. How Agent Skills load on demand (SKILL.md, references one level deep)
3. One request walked through routing, design and verify, using `tools/route.py` and `contrast.py` output and real site screenshots
4. Installer design: preview first, manifest ownership, reversible uninstall
5. How to try it, honest limits, and a request for feedback

## Next-week suggestions

- Decide whether to allow the blocked hosts and supply accounts, or post by hand.
- Run the installer with `--apply` into a throwaway project and the doctor, so posts can say you tested the quick start (also the Windows one).
- Vet two or three awesome lists first, starting with the closest topical match.
- Post to one community per day, and be available to reply.
