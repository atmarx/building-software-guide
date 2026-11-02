# Claude Code (2026)

**The Lesson:** Your build pipeline publishes what you tell it to publish.  If you don't explicitly exclude debug artifacts, they ship.

!!! terminal "Check Your Build Steps"
    No attacker was involved.  No zero-day was exploited.  A bundler generated a source map by default, nobody told it not to, and half a million lines of proprietary source code went live on npm for the world to read.  The most expensive leak of the year was a missing line in a config file.

---

## What Happened

On March 31, 2026, security researcher Chaofan Shou noticed something unusual in the npm package for Anthropic's Claude Code CLI tool: a 59.8 MB JavaScript source map file sitting right there in the published package.[^shou-discovery]  Source maps exist to help debuggers translate minified production code back to the original source — they're standard tooling for development.  They are emphatically not supposed to ship to production registries.

The source map in version 2.1.88 of `@anthropic-ai/claude-code` didn't just contain vague mappings.  It pointed to a publicly accessible zip archive on Anthropic's own Cloudflare R2 storage bucket, which contained the complete original TypeScript source — roughly 1,900 files and about 512,000 lines of code.[^venturebeat]  The discussion that surfaced it is on Hacker News.[^hacker-news]

Within hours, the codebase was mirrored across GitHub, analyzed in blog posts, and dissected by thousands of developers.  Anthropic's DMCA takedown requests arrived, but the internet had already moved on, and the mirrors collected stars at a rate that got them described as among the fastest-growing repositories GitHub had seen before they were pulled.

The version number is worth a look of its own.  `2.1.88` is not in the npm registry's version list today — but it is still in the registry's `time` map, stamped 2026-03-30, because npm records when a version was published even after it's removed.  The tombstone outlives the package.  If you ever need to establish that a release existed and was withdrawn, that's where to look.

## The Mistake

Claude Code is built with Bun, a JavaScript runtime and bundler.  **Bun generates source maps by default.**  Unless you explicitly pass `--sourcemap=none` or configure it off, every build produces a `.map` file alongside your minified output.

The rest was a packaging oversight:

- No `--sourcemap=none` flag in the production build step
- No `.npmignore` entry for `*.map` files
- No `files` field in `package.json` restricting what gets published
- No CI check validating package contents before `npm publish`

Any one of these would have prevented the leak.  None were in place.

This isn't exotic.  It's the kind of configuration gap that exists in thousands of projects right now — the difference is that most of those projects aren't shipping proprietary source code for a billion-dollar AI company's flagship developer tool.

## What Was Exposed

The leaked source revealed the full architecture of Claude Code:

- **System prompts and persona logic** — the instructions that shape how the AI behaves
- **Permission schemas** — how the tool decides what it can and can't do on your filesystem
- **Tool execution logic** — how it runs commands, edits files, and manages sessions
- **Telemetry and feature flags** — what data is collected and which features were being tested
- **Unreleased features** — including references to autonomous agent modes not yet publicly announced[^wavespeed]

For Anthropic, this was a competitive intelligence disaster.  For the broader ecosystem, it was an object lesson in what "publishing a package" actually means.

## Why It Mattered

**Build defaults are not deployment defaults.**  Bun's choice to generate source maps by default is reasonable for development.  But defaults that make sense during development can be dangerous in production.  Every tool in your build chain has defaults.  Do you know what they are?

**npm publishes everything unless told otherwise.**  Unlike Docker (where you explicitly `COPY` files into images) or Go (where binaries are self-contained), npm's default is to include everything in your project directory that isn't in `.npmignore` or `.gitignore`.  If your build step produces extra files, they go into the package.  This is [documented behavior](../concepts/build-environment.md) — and it bites people constantly.

**Source maps are a known risk.**  This wasn't a novel attack vector.  Security teams have flagged source map leaks for years.  Browser DevTools will happily fetch external source maps and reconstruct original code.  The npm ecosystem has published guides about excluding them.  The knowledge existed.  The process didn't enforce it.

**There is no "unpublish" on the internet.**  Anthropic pulled the package version.  GitHub took down mirrors.  But the code was already forked, downloaded, archived, and cached by hundreds of mirrors and individual users.  Once data is public, it's public permanently.  Your response plan needs to assume this.

## The Broader Pattern

Anthropic is not a small team.  They have security engineers, release processes, and code review.  If a 59.8 MB debug artifact can slip past their pipeline, it can slip past yours.

The fix is straightforward — but only if someone thinks to implement it:

- **Audit your bundler's defaults** — know what files your build tools produce
- **Use a `files` allowlist** in `package.json` instead of relying on `.npmignore` blacklists — it's safer to say "only include these" than "exclude everything except these"
- **Run `npm pack --dry-run`** before publishing to see exactly what will be in the package
- **Add a CI check** that fails if unexpected file types appear in the package
- **Treat package publishing as a [build pipeline security boundary](../security/security-practices.md)**, not just a deployment step

!!! terminal "The Config File That Costs Millions"
    I keep coming back to this one because it's so *mundane*.  The xz backdoor took years of social engineering.  SolarWinds required nation-state resources and build system infiltration.  This?  This was a missing line in a config file.  One line.  `--sourcemap=none`.  Or `*.map` in `.npmignore`.  Or a `files` field in `package.json`.

    And that's exactly why it matters for this guide.  Most of us aren't defending against intelligence agencies.  We're defending against our own build pipelines.  Against defaults we never questioned.  Against the gap between "it works on my machine" and "it's safe to publish."

    Every chapter in this book talks about knowing what's in your dependencies.  This incident is the mirror image: **know what's in your package.**  You're someone else's dependency too.

Seven months later the same product was back in the news for the opposite reason.  In October 2026, [tampered copies of the Claude Code extension](claude-code-extension.md) reached Cursor users under Anthropic's name, and Anthropic's own publish step wasn't involved.  This one was the publisher's mistake.  That one was someone else's shelf.

---

## Timeline

| Date | Event |
|------|-------|
| March 30, 2026 | Claude Code v2.1.88 published to npm with source map file |
| March 31, 2026 | Chaofan Shou discovers and discloses the exposed source map |
| March 31, 2026 | Mirrored repositories appear on GitHub; rapid community analysis begins |
| March 31, 2026 | Anthropic confirms the leak, attributes it to packaging error |
| April 1, 2026 | DMCA takedowns issued; GitHub removes mirrored repositories |
| April 1, 2026 | Analysis reveals unreleased features, system prompts, full architecture |

---

[^shou-discovery]: Shou, Chaofan (@Fried_rice).  Post on X (formerly Twitter).  March 31, 2026.

[^hacker-news]: "Claude Code's source code has been leaked via a map file in their NPM registry."  Hacker News discussion.  March 31, 2026.  https://news.ycombinator.com/item?id=47584540

[^venturebeat]: Franzen, Carl.  "Claude Code's source code appears to have leaked: here's what we know."  VentureBeat.  March 31, 2026.  https://venturebeat.com/technology/claude-codes-source-code-appears-to-have-leaked-heres-what-we-know — the source of the version number, the file and line counts, and 2.1.86 as the last unaffected release.

[^wavespeed]: "Claude Code Leaked Source: BUDDY, KAIROS & Every Hidden Feature Inside."  WaveSpeedAI Blog.  April 2026.  https://wavespeed.ai/blog/posts/claude-code-leaked-source-hidden-features/
