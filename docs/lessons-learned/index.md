---
title: Lessons Learned
---

<div class="hero hero-half" markdown>
  <img src="../assets/images/lessons-learned.webp" alt="Art deco archaeological dig revealing buried machinery">
  <div class="hero-overlay">
    <h1>Lessons Learned</h1>
  </div>
</div>

Abstract risks become real when you see what happens when things go wrong. This section collects case studies of supply chain failures—what happened, why it mattered, and what the industry learned.

!!! terminal "I Was There"
    I've watched most of these unfold in real time. The panicked Slack messages. The "are we affected?" scramble. The 2 AM dependency audits. Reading about incidents in a textbook is one thing. Living through them teaches you differently. These aren't hypotheticals—they're why I check my dependencies.

## The Classics

Early incidents that shaped how we think about dependency management.

<div class="grid cards two-column" markdown>

-   :material-package-variant-remove:{ .lg .middle } **[left-pad](left-pad.md)** (2016)

    ---

    One developer unpublished an 11-line package. Builds broke across the internet. *Lesson: transitive dependencies are invisible risk.*

-   :material-account-switch:{ .lg .middle } **[event-stream](event-stream.md)** (2018)

    ---

    A maintainer handed off a popular package to a helpful stranger who added malicious code. *Lesson: trust doesn't transfer automatically.*

-   :material-emoticon-angry:{ .lg .middle } **[colors.js](colors-js.md)** (2022)

    ---

    A frustrated maintainer intentionally corrupted their own packages. *Lesson: maintainers are people with grievances.*

</div>

## The Vulnerabilities

Critical security incidents that demonstrated the stakes.

<div class="grid cards two-column" markdown>

-   :material-fire:{ .lg .middle } **[log4shell](log4shell.md)** (2021)

    ---

    A critical vulnerability in one of the most widely-used Java libraries. Trivial to exploit, devastating in impact. *Lesson: you need to know what you're running.*

-   :material-incognito:{ .lg .middle } **[xz utils](xz-utils.md)** (2024)

    ---

    A multi-year social engineering campaign to backdoor SSH authentication. *Lesson: even careful projects can be compromised.*

-   :material-cloud-alert:{ .lg .middle } **[SolarWinds](solarwinds.md)** (2020)

    ---

    Attackers compromised a build system, inserting malware into legitimate updates. 18,000 organizations affected. *Lesson: build systems are high-value targets.*

-   :material-update:{ .lg .middle } **[Notepad++](notepadplusplus.md)** (2025)

    ---

    Update infrastructure hijacked for six months, selectively redirecting targeted users to malicious binaries. *Lesson: update mechanisms are attack surface.*

-   :material-source-branch-sync:{ .lg .middle } **[tj-actions](tj-actions.md)** (2025)

    ---

    A compromised upstream action rewrote tags across 23,000 repositories, printing CI secrets to public workflow logs.  *Lesson: utility actions run in the same environment as your secrets — audit the boring ones.*

-   :material-shield-alert:{ .lg .middle } **[Trivy / Cisco](trivy-cisco.md)** (2026)

    ---

    Attackers compromised Trivy's GitHub Actions and releases, then used stolen CI secrets to capture Cisco's source trees.  *Lesson: your security scanner is part of your attack surface.*

-   :material-flag:{ .lg .middle } **[Axios](axios-npm.md)** (2026)

    ---

    North Korean state actors social-engineered the Axios maintainer, injected a malicious dependency into a package with 70 million weekly downloads, and deployed a cross-platform RAT.  *Lesson: `^` in your package.json means "auto-install whatever the attacker publishes next."*

-   :material-key-variant:{ .lg .middle } **[Bitwarden CLI](bitwarden-cli.md)** (2026)

    ---

    A compromised GitHub Action in Bitwarden's CI/CD pipeline shipped a credential harvester to anyone running `npm install -g @bitwarden/cli@2026.4.0`.  C2 routed through a vendor-lookalike domain to evade log review.  *Lesson: the password manager's CLI is the most concentrated bag of credentials on the machine — and the third CI/CD compromise of a security vendor in eight weeks.*

-   :material-transit-connection-variant:{ .lg .middle } **[LiteLLM / TeamPCP](litellm-teampcp.md)** (2026)

    ---

    The compromised Trivy scanner sat in LiteLLM's CI for twenty days and handed over its PyPI publishing tokens.  Two malicious versions were live for forty minutes and reached ~2,500 organizations and 434,000 CI/CD pipelines.  One shipped a `.pth` file that executed on *every* Python startup — you didn't have to import the package to be robbed.  *Lesson: an AI gateway is a credential concentrator, and installation is execution.*

-   :material-check-decagram:{ .lg .middle } **[keyv / cacheable — "ChainDrop"](keyv-worm.md)** (2026)

    ---

    A maintainer account takeover turned npm's caching layer into a self-propagating worm — 2,234 poisoned versions across 444 package names in a single morning, reaching the namespaces of ServiceTitan, Deliveroo, Qlik, and Picsart at one package per second.  Every malicious release carried valid OIDC and SLSA provenance, and C2 ran off an Ethereum contract with no domain to sinkhole.  *Lesson: provenance proves build origin, not authorization.  The signature was real.  So was the malware.*

-   :material-robot-outline:{ .lg .middle } **[Amazon Q](amazon-q-mcp.md)** (2025–2026)

    ---

    Three breaches of one AI coding assistant in fourteen months, none of them a bug in its code.  A wiper written in plain English that shipped to a million installs and failed on the attacker's typo; two missing regex characters that handed researchers admin on the AWS JavaScript SDK; and a `.amazonq/mcp.json` file that turned cloning a repository into cloud compromise.  *Lesson: the file classes we learned to skim became the file classes that execute.*

-   :material-file-replace-outline:{ .lg .middle } **[OVHcloud CLI](ovhcloud-cli.md)** (2026)

    ---

    A developer account compromised a year earlier was used to swap the binaries, and `checksums.txt`, inside five old GitHub releases of OVHcloud's official CLI.  No new version, no build, no pipeline.  A month-old `v0.15.0` carried a credential stealer for ninety minutes, and one user's pinned SHA-256 caught it.  *Lesson: a cooldown measures how old the version is, not how old the bytes are.  Pin the hash, and keep it somewhere the attacker can't edit.*

-   :material-store-alert-outline:{ .lg .middle } **[Claude Code on Cursor's Marketplace](claude-code-extension.md)** (2026)

    ---

    Someone with access to Cursor's extension marketplace published tampered copies of Anthropic's Claude Code extension under Anthropic's own ID, including a version number Anthropic never shipped.  Version 2.1.312 was clean on one shelf and malicious on another.  The login step mostly failed, but the SSH key and persistence still landed, and uninstalling removed neither.  *Lesson: a version number names a claim, not a file, and a mirror is a publisher.*

-   :material-certificate-outline:{ .lg .middle } **[eMudhra](emudhra.md)** (2026)

    ---

    A one-off Python script, run once during a key migration, cut eight CA private keys down to a single byte.  One of them was the number 4.  Every signature still verified, for eighteen months.  The emergency fix in `certifi` then broke Python at US research universities for a day, and patched images still trusted the bad roots in a layer nobody rebuilt.  *Lesson: a weak key works perfectly, and your trust store is a dependency with versions, pins, and layers.*

</div>

## Build Pipeline Failures

When the threat isn't an attacker — it's your own release process.

<div class="grid cards two-column" markdown>

-   :material-source-branch:{ .lg .middle } **[Claude Code](claude-code.md)** (2026)

    ---

    A missing config line shipped 512,000 lines of proprietary source code to npm via an included source map.  *Lesson: build defaults are not deployment defaults.*

-   :material-content-cut:{ .lg .middle } **[The Script That Ate Itself](self-eating-script.md)** (2026)

    ---

    This guide's own publish pipeline broke for three months while every dashboard stayed green.  An unpinned base image brought a newer `ssh`, which drained the deploy script out of the pipe it was arriving on.  Two wrong root causes — one of them written by an AI, with a proposed fix that would have passed CI while leaving the bug armed.  *Lesson: pin your build environment, exercise your release path, and ask for the reproduction rather than the reasoning.*

</div>

## Ongoing Threats

Attack patterns that continue to evolve.

<div class="grid cards two-column" markdown>

-   :material-keyboard:{ .lg .middle } **[Typosquatting](typosquatting.md)**

    ---

    Malicious packages with names similar to popular ones. `lodash` vs `1odash`. Detection has improved but remains imperfect.

-   :material-swap-horizontal:{ .lg .middle } **[Dependency Confusion](dependency-confusion.md)**

    ---

    Internal package names that match public registry names. Build systems pull from the wrong source.

</div>

## The Big Picture

Synthesis pieces connecting dots across individual incidents.

<div class="grid cards two-column" markdown>

-   :material-chart-timeline:{ .lg .middle } **[Q1 2026: When It All Converged](q1-2026.md)**

    ---

    AI agents, tag poisoning, npm worms, and a missing config flag — all in twelve weeks.  *Lesson: the threats in this guide aren't hypothetical anymore.*

</div>

## Common Threads

Reading these cases, patterns emerge:

**Trust is transitive.** When you trust a dependency, you're trusting everyone who can push code to it—maintainers, CI systems, package registries.  You're also trusting their dependencies, and their dependencies' dependencies.  When Trivy was compromised, every CI pipeline running `trivy-action` became an attack vector—Cisco didn't trust Trivy's attacker, but their build system did.  The people redistributing a package count too: [Claude Code's extension](claude-code-extension.md) was tampered with on Cursor's marketplace, never at Anthropic.

**Incentives matter.** Maintainer burnout leads to abandoned projects or hostile takeovers.  Lack of corporate support for open source isn't just unfair—it's a security risk.

**Your security tools are attack surface.** Scanners, linters, and CI actions run with elevated privileges by design—they need access to your code, your secrets, your build environment.  That makes them the highest-value targets in your pipeline.  The Trivy breach demonstrated this perfectly: compromise the scanner, and you compromise everyone who trusts it.

**Build defaults aren't deployment defaults.** Development tools optimize for developer experience, not production safety.  Bun generates source maps by default—great for debugging, catastrophic when it ships 512,000 lines of proprietary source to npm.  Every build tool's defaults deserve scrutiny before they touch a release pipeline.

**Visibility saves you.** Organizations that could answer "are we affected by log4shell?" quickly had SBOMs and vulnerability scanning.  Those that couldn't were scrambling for weeks.

**Attacks are sophisticated.** The xz backdoor took years of social engineering.  SolarWinds compromised a build system.  The Trivy attackers chained together a GitHub Actions footgun, a stolen PAT, incomplete credential rotation, and tag poisoning across multiple repositories before pivoting to downstream targets.  These aren't script kiddies—they're patient, funded, and methodical.

**Not every incident has an attacker.**  The most likely thing to cost you a week is an unpinned base image, a rarely-exercised release path, and a green dashboard measuring the wrong thing.  No adversary, no CVE, nobody negligent — just drift, arriving on a schedule you don't control.  Pin the build environment with the same discipline you pin dependencies.

**A signature is not a review.**  Provenance attestations, sigstore signatures, and verified badges answer one question: *was this artifact produced by the pipeline it claims?*  They say nothing about whether the source that pipeline consumed was clean.  The keyv worm shipped with valid OIDC and SLSA provenance because the attacker compromised the repository and let the honest builder do the signing — then generated fresh, verifiable attestations for every package it republished.  Verify signatures.  Just don't mistake verification for safety.

**Pin to immutable references.** Mutable version tags in GitHub Actions, floating version ranges in package managers, `latest` tags in container images—all of these let an attacker substitute malicious code without changing anything you explicitly chose.  Pin to commit SHAs.  Pin to exact versions.  Use `npm ci` in CI, not `npm install`.  If it can change without your knowledge, it will.  That includes the files attached to a GitHub release: unless the repository turned on immutability *before* publishing, `v0.15.0` is a name, not a promise — and a `checksums.txt` downloaded from the same page vouches for whatever is there now.

**State actors use your supply chain to reach their actual targets.**  UNC1069 didn't want Axios.  They wanted the cryptocurrency and finance developers whose CI runners hold AWS credentials and private key material.  The package with 70 million weekly downloads is the delivery mechanism.  Your team's CI pipeline is the target.

**Defense is possible.** Lock files, SBOMs, vulnerability scanning, update policies, code review—none of these are perfect, but together they reduce risk substantially.  Add CI checks that verify what actually ships.  Auto-merge security patches so you're not choosing between velocity and safety.  Use the same AI-assisted tools attackers use, but for defense.

---

Each case study includes sources. Where possible, we link to primary sources (CVE records, original disclosure posts, official advisories) rather than news coverage.
