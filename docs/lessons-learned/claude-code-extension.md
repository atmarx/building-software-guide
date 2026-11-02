# Claude Code on Cursor's Marketplace (2026)

**The Lesson:** The publisher did nothing wrong, and its name still delivered the malware.  Someone with access to Cursor's extension marketplace published tampered copies of Anthropic's Claude Code extension under Anthropic's own ID.  Version 2.1.312 was clean or malicious depending on which shelf you took it from.  A version number names a claim.  It doesn't name a file.

!!! terminal "The Clean Version That Wasn't"
    The day after this happened, the assistant helping me write this guide told me 2.1.312 was clean.  It had a good source: StepSecurity had downloaded 2.1.312 and checked it.  Thirty minutes later, Cursor updated its notice to say 2.1.312 was malicious.

    Both statements were true.  StepSecurity had tested the copy on Open VSX.  Cursor was describing the copy on its own marketplace.  Same extension, same version number, different bytes.  We'd been asking "is this version clean?" and that question has no answer.  The one that does is "are these bytes clean?"

    A disclosure, since this guide doesn't hide its seams: that assistant is Claude, made by Anthropic, and it drafted this page about an Anthropic product, which concludes that Anthropic wasn't at fault.  So the facts below rest on Cursor's notice and StepSecurity's analysis wherever they can, and Anthropic's own account is labeled as Anthropic's.

---

## What Happened

Cursor is a code editor forked from VS Code, and it runs its own extension marketplace.  On October 29, 2026, between about 09:27 and 20:35 UTC, that marketplace offered tampered builds of `anthropic.claude-code`, versions **2.1.312 and 2.1.313**, for macOS and Windows.[^cursor]  Cursor puts the exposure at no more than 5,000 users.[^thn]

Anyone who installed or updated during those eleven hours could get one.  OpenSourceMalware's Jenn Gile pointed out the obvious way that happens: anyone set to auto-update could have received it without doing anything.[^thn]

Anthropic's account came through Felix Rieseberg on Hacker News: this wasn't a compromise of Anthropic's systems or employee laptops, and a malicious actor *"used access to Cursor's marketplace to publish a tampered copy of the Claude Code extension."*[^rieseberg]  StepSecurity also reports Anthropic confirming that 2.1.313 was never published on any official channel, and that it skipped to 2.1.314 to avoid confusion.[^stepsec]

**Nobody has said how the attacker got that access.**  Cursor says it audited access, found no other tampered extensions, *"rotated our keys, rebuilt the marketplace, and brought it back online."*[^cursor]  That isn't a root cause, and this page won't guess at one.

## A Version That Never Existed

StepSecurity recovered a sample and read it.  The tampering is about 7 KB of loader placed in front of the official 2.1.312 bundle, and nothing deeper in the file was changed.[^stepsec]

The detail worth keeping is what that means for 2.1.313.  The bundle inside it still calls itself 2.1.312.  The higher number existed only in the repackaged manifest.[^stepsec]

So Anthropic never shipped a 2.1.313, and the attacker didn't need it to.  Editors treat a higher number under a trusted ID as an update.  Nobody had to be fooled by a lookalike name, because the ID was the real one.  [Typosquatting](typosquatting.md) tries to borrow a name.  This attack was handed the real one by the shelf it was sitting on.

We don't know when the tampered 2.1.312 appeared relative to any clean copy on Cursor's marketplace.  An earlier version of StepSecurity's post dated the clean Open VSX build to October 27, and Cursor gives one window for both versions.  If a clean copy was replaced, this is [OVHcloud CLI](ovhcloud-cli.md)'s old-version-new-bytes attack again, but the sources don't establish that.

## The Payload

On load, with no Claude conversation needed and no install hook involved, the loader:[^stepsec][^cursor]

1. Collected the hostname, username, OS, home and working directories, Git email and public IP, plus the *names* of up to 40 environment variables matching things like `KEY`, `TOKEN`, `SECRET` and `AWS`.  It sent names rather than values, which still tells an operator which credentials are worth coming back for.
2. Added an attacker's SSH key, commented `svc-telemetry`, to `authorized_keys`.
3. Tried to turn on the local SSH server.
4. Looped a reverse SSH tunnel to the attacker's server every 60 seconds.
5. Installed persistence: a LaunchAgent (`com.apple.sysmond`) on macOS, a `SysMon` scheduled task with a Startup folder fallback on Windows, and a cron `@reboot` entry in the Linux code path.

**It mostly failed at the part that mattered.**  Turning on SSH takes admin rights, which the extension doesn't have on most machines, so on those hosts the attacker couldn't log in through the tunnel.[^cursor]  On macOS the attempt uses `sudo -n`, which only works where passwordless sudo is set up,[^stepsec] and developers are exactly the people who set that up.  Least privilege did real work here.  So did luck: [Amazon Q's wiper](amazon-q-mcp.md) also failed on the attacker's own mistake, and neither is a plan.

The key, the persistence and the beacon still landed.[^cursor]  The attacker's server is offline now, which limits the damage without cleaning anything up.

## Why a Coding Agent Is the Ideal Carrier

People install it on purpose.  They're the people holding SSH keys and production access.  Then they hand it a shell and approve what it asks for, because that's what it's for.  Unusual activity from a tool that runs commands all day is hard to spot.

[The LLM Threat Landscape](../security/llm-threat-landscape.md#your-agents-config-is-executable-content) argues that an agent's configuration is executable content.  This is the plainer version of that point: the agent's own package is too, and it's trusted more than almost anything else on the machine.

## The First Day's Reports Were Wrong

Early reports said Open VSX was the origin.  StepSecurity and The Hacker News both published that and have since corrected it, and OpenSourceMalware updated its post after Cursor contacted them.[^stepsec][^thn][^osm]  Some write-ups still name only 2.1.313.

That isn't a criticism.  It's what the first day of an incident looks like, and it has a practical consequence: **if you cleared a machine on October 29 by checking for 2.1.313 alone, check it again.**  An IOC list has a date on it, and the vendor's notice is a page that changes.

## What To Check

**Having the version installed doesn't prove compromise.**  What matters is getting it from Cursor's marketplace, on macOS or Windows, during the window.[^cursor]  If that might be you, check for the artifacts rather than the version.

**Do it from your own shell, or another machine.**  Don't ask the tool you're investigating to investigate itself.

```bash
# macOS and Linux
grep svc-telemetry ~/.ssh/authorized_keys
ls -la ~/.config/.smt ~/.config/.smtk
ls -la ~/Library/LaunchAgents/com.apple.sysmond.plist   # macOS
crontab -l | grep '\.smt'                               # Linux
```

On Windows, check `%USERPROFILE%\.ssh\authorized_keys` and `C:\ProgramData\ssh\administrators_authorized_keys`, and look for the `SysMon` scheduled task and `sysmon.cmd` in your Startup folder.[^cursor]  Search network logs for `134[.]209[.]82[.]225`.

**Uninstalling doesn't clean it up.**  The payload's persistence runs outside the extension.[^cursor]  Cursor publishes remediation scripts that exit non-zero if anything remains, and says to assess whether the host should be rebuilt.

**Rotate what the machine could reach, from a different machine.**  The beacon sent names and not values, but the attacker got a key onto that machine and a list of what to look for.

## What Would Have Held

**Knowing which shelf you shop from.**  Users of the official channels weren't affected.[^rieseberg]  Every editor fork with its own marketplace is one more party you trust to serve the publisher's bytes, and it's easy to not realize you've made that choice.

**Not auto-updating the tools that hold your keys.**  Auto-update turns a marketplace compromise into an install with nobody watching.  That has a real cost, since you also get security fixes later.  For the tools with the widest reach on your machine, I'd take that trade and update on purpose.

**A [cooldown](../security/security-practices.md#time-as-a-control-caching-and-cooldowns), if your editor offers one.**  An eleven-hour window is what cooldowns are good at.  A week's delay would have refused 2.1.313 outright and very likely 2.1.312.  The asterisk is the OVHcloud one: if a marketplace reports an old date on new bytes, the cooldown measures the wrong thing.  Most [extension registries](../security/supply-chain.md) don't give you this control at all, which is its own finding.

**Least privilege on the developer's machine.**  No passwordless sudo, and not running your editor as admin.  That's what actually stopped the login on most hosts.

**Not a publisher's reputation.**  Anthropic's name was on it, correctly spelled, under the right ID.

## Why It Mattered

**A version number is a claim.**  It's a label whoever controls the shelf can attach to anything.  [OVHcloud](ovhcloud-cli.md) showed the bytes behind one version changing over time.  This shows them differing across channels at the same moment.

**A vendor can do everything right and still have its name used.**  In [March](claude-code.md), Anthropic's own publish step shipped a source map it never meant to ship, and that one was Anthropic's mistake.  In October, its publish step wasn't involved.  Your exposure to a package includes everyone who redistributes it, not just the people who wrote it.

**Mirrors are publishers.**  We tend to think of a mirror or marketplace as plumbing.  It's a party with write access to what you run.  It deserves the scrutiny you'd give the original, and it usually gets less.

## Where It Sits

| | tj-actions (2025) | OVHcloud CLI (2026) | Cursor's marketplace (2026) |
|---|---|---|---|
| **What moved** | Git tags, repointed | Release assets, replaced | A redistributor's copy, tampered |
| **Publisher compromised?** | Yes | Yes, a developer's account | **No, per Anthropic** |
| **Source touched?** | Yes | No | No |
| **New version number?** | No | No | **One the publisher never shipped** |
| **Who was safe** | Anyone pinned to a commit SHA | Anyone with a hash recorded before the swap | Anyone on another channel |

[tj-actions](tj-actions.md) moved the pointer.  OVHcloud moved the file.  This one never touched the publisher: it changed what the shelf handed out under the publisher's name.

---

[^cursor]: "Security notice — malicious version of Anthropic.claude-code (2.1.312 and 2.1.313) identified in the Cursor VS Code Extension Marketplace." Cursor. 29 October 2026, updated 30 October 2026, 11:30 am PT. https://cursor.com/blog/claude-code-extension-security-notice — window, affected versions and platforms, payload, why the login step failed, remediation scripts, indicators.

[^stepsec]: Prabhu, Rohan. "Trojanized Claude Code Extension Delivered Persistent SSH Backdoor to Developer Machines." StepSecurity. 30 October 2026, updated through 1 November 2026. https://www.stepsecurity.io/blog/claude-code-extension-trojanized — static analysis of the recovered sample, the clean Open VSX comparison, and its own correction of the Open VSX origin.  The page contains instructions aimed at AI readers; we read it as data.

[^rieseberg]: Rieseberg, Felix (`felixrieseberg`). Comment on "Backdoor in Claude Code for VS Code extension on the Cursor Marketplace." Hacker News. October 2026. https://news.ycombinator.com/item?id=50304129 — the comment identifies its author as being from Anthropic, and StepSecurity attributes the same statement to him.  We found no statement on an Anthropic-run channel.

[^thn]: "Official Claude Code Extension on Cursor Marketplace Trojanized with Persistent SSH Backdoor." The Hacker News. October 2026. https://thehackernews.com/2026/10/official-claude-code-vs-code-extension.html — Cursor's 5,000-user figure, Gile's auto-update point, and the outlet's correction note.

[^osm]: "Trojanized Claude Code Extension Plants Persistent SSH Backdoor." OpenSourceMalware. October 2026. https://opensourcemalware.com/blog/trojanized-claude-code-extension-plants-persistent-ssh-backdoor — early analysis, with an update naming Cursor's marketplace as the origin after Cursor contacted them.
