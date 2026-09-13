# Trivy / Cisco (2026)

**The Lesson:** Your security scanner runs with the keys to the kingdom.  When someone compromises the scanner, they inherit all of that access — and your CI/CD pipeline becomes the exfiltration channel.

!!! terminal "When the Guard Becomes the Threat"
    A vulnerability scanner's whole job is to look at everything — your images, your repos, your configs, your secrets.  That makes it the single most valuable target in your entire build pipeline.  TeamPCP didn't need to break into Cisco.  They broke into the tool Cisco trusted to keep them safe, and Cisco's own CI runners did the rest.

---

## What Happened

In late February 2026, an autonomous bot account called `hackerbot-claw` — self-described as "an autonomous security research agent powered by claude-opus-4-5" — opened a pull request against `aquasecurity/trivy`, the most widely used open-source vulnerability scanner in the container ecosystem.[^stepsecurity-hackerbot][^wiz]

The PR exploited a well-documented dangerous pattern in GitHub Actions: Trivy's "API Diff Check" workflow used the `pull_request_target` trigger, which runs with the *base repository's* secrets and permissions but can be tricked into checking out attacker-controlled code from a fork.  The bot extracted a privileged Personal Access Token belonging to Aqua Security's `aqua-bot` service account.

What followed was a multi-phase supply chain attack that compromised Trivy's binary releases, GitHub Actions, Docker Hub images, and ultimately breached Cisco's development environment — stealing source code for unreleased AI products and exposing repositories belonging to Cisco's corporate customers.[^bleeping]

## Phase 1: The Initial Compromise

On February 28, the stolen PAT was used to take over the Trivy repository — privatizing it, deleting GitHub Releases between v0.27.0 and v0.69.1, and pushing a suspicious artifact to the Trivy VSCode extension.[^safedep-trivy][^aqua]

Aqua Security discovered the breach, disclosed it, and rotated credentials.

**But the rotation was not atomic.**  Some credentials survived.  TeamPCP retained a foothold that wouldn't surface for three weeks.

## Phase 2: The Real Attack

On March 19, 2026 at approximately 17:43 UTC, TeamPCP used the surviving credentials to launch the primary attack:[^stepsecurity]

- **Force-pushed 76 of 77 version tags** in `aquasecurity/trivy-action` to point at malicious commits
- **Force-pushed all 7 tags** in `aquasecurity/setup-trivy` to malicious commits
- **Published a malicious Trivy binary** as v0.69.4 via the compromised release automation
- **Pushed malicious workflows** to `tfsec`, `traceeshark`, and `trivy-action` repositories

By March 22, compromised Docker Hub images (v0.69.5, v0.69.6) appeared.[^docker]  Separately, a worm-like payload began propagating through npm packages using stolen credentials harvested from CI runners.[^safedep-trivy]

## The Payload

The injected code — TeamPCP's custom "Cloud Stealer" — was surgical:[^crowdstrike]

1. **Memory scraping:** Read `/proc/<pid>/mem` from the GitHub Actions `Runner.Worker` process, searching for the pattern `{"value":"<secret>","isSecret":true}` to extract masked secrets
2. **Filesystem sweep:** Harvested SSH keys, cloud credentials (AWS, GCP, Azure), Kubernetes tokens, Docker configs, and Git credentials across 50+ sensitive file paths
3. **Encryption and exfil:** AES-256-CBC under an RSA-wrapped session key, bundled into `tpcp.tar.gz`, exfiltrated to a typosquatted domain (`scan.aquasecurtiy.org` — note the misspelling)
4. **Persistence:** Installed a Python loader at `~/.config/sysmon.py` which polls a C2 server roughly every 50 minutes, hosted on the Internet Computer blockchain

## How Cisco Was Breached

Cisco used Trivy in its CI/CD pipelines.  When their GitHub Actions workflows ran the compromised `trivy-action`, the credential stealer harvested secrets from their build runners.  The attackers then used those stolen credentials to:[^socradar]

- Clone **300+ private GitHub repositories**, including source code for Cisco AI Assistant, AI Defense, and unreleased products
- Access repositories belonging to Cisco's corporate customers — banks, BPOs, and US government agencies
- Steal AWS access keys, which were used for unauthorized activity across several Cisco AWS accounts
- Compromise dozens of developer and lab workstations

ShinyHunters, working with TeamPCP, posted extortion demands on March 31 with an April 3 deadline.[^cybernews]

## Cisco Wasn't the End

Cisco is the part that made headlines, because source code went missing and there were extortion demands with a deadline.  It was not the largest consequence of this compromise.

A compromised scanner doesn't harvest one victim.  It harvests everyone who runs it, and it keeps harvesting until every downstream pipeline has rotated.  Trivy sat inside **LiteLLM's** CI/CD workflow for roughly twenty days after the tag rewrite, doing exactly what it was installed to do, and handed over LiteLLM's PyPI publishing tokens.

On March 24, TeamPCP used them to publish two malicious versions of a package that pulls 95 million downloads a month.  They were live for forty minutes and reached roughly 2,500 organizations and 434,000 CI/CD pipelines — an order of magnitude past Cisco.  Three days later they did it again to `telnyx`.

See [LiteLLM / TeamPCP](litellm-teampcp.md).  It's the same crew, the same `tpcp.tar.gz` exfil bundle, and the same `sysmon` persistence — five days later and one hop downstream.

**The scanner was never the target.**  It was the distribution network.

## The Exposure Window

| Artifact | Compromised Window | Scope |
|---|---|---|
| `trivy` binary v0.69.4 | ~3 hours | All distribution channels |
| `trivy-action` tags | ~12 hours | 76 of 77 version tags |
| `setup-trivy` tags | ~4 hours | All tags except v0.2.6 |
| Docker Hub images v0.69.5–6 | Hours | Pushed March 22 |

Three hours.  That's how long the malicious binary was live.  And it was enough.

## Why It Mattered

**Mutable tags are not a security boundary.**  The entire downstream attack worked because GitHub Actions tags can be force-pushed.  A workflow pinned to `aquasecurity/[email protected]` resolved to whatever commit that tag pointed to *at runtime*.  When TeamPCP rewrote 76 tags, every downstream workflow silently ran attacker code with zero changes to the victim's workflow files.

This is the same class of problem as [dependency confusion](dependency-confusion.md) — the identifier you trust doesn't point where you think it does.  The fix is the same too: **pin to immutable references**.  For GitHub Actions, that means commit SHAs, not tags.

```yaml
# Mutable — tag can be rewritten at any time
- uses: aquasecurity/trivy-action@0.28.0

# Immutable — commit SHA cannot be changed
- uses: aquasecurity/trivy-action@a1b2c3d4e5f6...
```

**Security tools are attack surface.**  Trivy runs with access to CI/CD secrets because it *needs* to — scanning images, repos, and configs requires broad read access.  That same privileged position makes it the highest-value target in your pipeline.  This isn't unique to Trivy.  Snyk, Grype, Dependabot, any scanner that runs in your CI with access to secrets has the same structural risk.  The tool you trust most is the tool most worth compromising.

**Credential rotation must be atomic.**  Aqua Security detected the first compromise quickly and responded.  But incomplete rotation left a foothold that TeamPCP exploited three weeks later.  Half-rotated credentials are worse than unrotated ones — they create a false sense of security while the attacker waits.

**`pull_request_target` is a footgun.**  This GitHub Actions trigger has been [documented as dangerous](https://securitylab.github.com/resources/github-actions-preventing-pwn-requests/) since 2020.  It runs workflows with the base repository's secrets but can check out code from a fork.  If your workflow does *anything* with the PR's code — builds it, tests it, diffs it — an attacker's fork can execute arbitrary code with your secrets.  It's in the GitHub security docs.  It's been the subject of multiple advisories.  And it was still sitting in Trivy's workflow, waiting.

**Three hours is enough.**  The malicious binary was live for approximately three hours.  The compromised tags were live for twelve.  In a world of automated CI/CD pipelines that trigger on every push, three hours of compromise can propagate to thousands of downstream builds.  Your incident response plan needs to account for the fact that supply chain attacks move at machine speed, not human speed.

## The Broader Pattern

This attack combined techniques from [SolarWinds](solarwinds.md) (compromise the trusted tool to reach downstream targets), [xz utils](xz-utils.md) (patient, multi-phase social engineering of open-source infrastructure), and build pipeline exploitation.  It's the convergence this guide has been warning about.

The defenses are structural, not heroic:

- **Pin GitHub Actions to commit SHAs, not version tags** — this single change would have made the tag-poisoning attack ineffective
- **Treat security scanners as privileged workloads** — they need access to secrets, so they need the same scrutiny as any other privileged component
- **Monitor outbound connections from CI runners** — StepSecurity's Harden-Runner detected anomalous connections to the typosquatted domain across 45+ repos during the exposure window[^stepsecurity]
- **Rotate credentials atomically** — partial rotation is partial security, which is no security
- **Audit your GitHub Actions workflows** for `pull_request_target` with checkout of PR code — it's the single most common Actions footgun and it's been documented for six years
- **Run `trivy-action` (or any scanner) in a restricted runner** with network egress controls and minimal secret exposure

!!! terminal "The Scanner Paradox"
    Here's the thing that keeps me up at night about this one.  We tell people to scan their dependencies.  We tell them to run Trivy in CI.  It's in our [checklists](../reference/checklists.md).  It's *in this book*.  And the attack worked precisely *because* people followed that advice.  The scanner had access because it needed access.  The pipeline ran it automatically because that's the best practice.  The tags were mutable because that's how GitHub Actions works.

    The answer isn't "stop scanning."  The answer is: **your security tools are part of your attack surface, not outside of it.**  Pin them to immutable references.  Restrict their network access.  Monitor their behavior.  Treat them like any other dependency — because that's exactly what they are.

---

## Timeline

| Date | Event |
|------|-------|
| Late Feb 2026 | `hackerbot-claw` bot opens malicious PR against `aquasecurity/trivy` |
| Feb 28, 2026 | Stolen PAT used to privatize repo, delete releases |
| Early Mar 2026 | Aqua Security detects breach, rotates credentials (incomplete) |
| Mar 19, 2026 ~17:43 UTC | TeamPCP force-pushes malicious tags to trivy-action, setup-trivy |
| Mar 19, 2026 ~17:43 UTC | Malicious Trivy binary v0.69.4 published |
| Mar 19, 2026 ~20:38 UTC | Aqua Security identifies and begins containing the attack |
| Mar 22, 2026 | Compromised Docker Hub images appear; npm worm propagation begins |
| Mar 31, 2026 | Cisco dev environment breach confirmed; ShinyHunters posts extortion demands |

---

[^wiz]: McCarthy, Rami.  "Trivy Compromised: Everything You Need to Know about the Latest Supply Chain Attack."  Wiz Blog.  March 20, 2026.  https://www.wiz.io/blog/trivy-compromised-teampcp-supply-chain-attack — overview and timeline.  The `hackerbot-claw` self-description, the "API Diff Check" `pull_request_target` workflow and the `aqua-bot` PAT are documented by StepSecurity, not here.[^stepsecurity-hackerbot]

[^bleeping]: "Cisco source code stolen in Trivy-linked dev environment breach."  BleepingComputer.  March 31, 2026.  https://www.bleepingcomputer.com/news/security/cisco-source-code-stolen-in-trivy-linked-dev-environment-breach/

[^aqua]: Aqua Team.  "Update: Ongoing Investigation and Continued Remediation."  Aqua Security Blog, updated April 1, 2026.  https://www.aquasec.com/blog/trivy-supply-chain-attack-what-you-need-to-know/ — the vendor's own account.  The February 28 privatization, the 178 deleted releases (v0.27.0-v0.69.1) and the Open VSX extension are from SafeDep.[^safedep-trivy]

[^stepsecurity-hackerbot]: Sharma, Varun.  "hackerbot-claw: GitHub Actions exploitation."  StepSecurity.  March 1, 2026.  https://www.stepsecurity.io/blog/hackerbot-claw-github-actions-exploitation — carries the `hackerbot-claw` self-description verbatim.

[^safedep-trivy]: "Trivy / TeamPCP supply chain compromise."  SafeDep.  March 2026.  https://safedep.io/trivy-teampcp-supply-chain-compromise/ — PR #10252, the `ORG_REPO_TOKEN` exfiltration, the February 28 repository privatization and the deleted release range.

[^stepsecurity]: "Trivy Compromised a Second Time — Malicious v0.69.4 Release."  StepSecurity Blog.  March 2026.  https://www.stepsecurity.io/blog/trivy-compromised-a-second-time---malicious-v0-69-4-release

[^docker]: "Trivy supply chain compromise: What Docker Hub users should know."  Docker Blog.  March 2026.  https://www.docker.com/blog/trivy-supply-chain-compromise-what-docker-hub-users-should-know/

[^crowdstrike]: "From Scanner to Stealer: Inside the Trivy Action Supply Chain Compromise."  CrowdStrike Blog.  March 2026.  https://www.crowdstrike.com/en-us/blog/from-scanner-to-stealer-inside-the-trivy-action-supply-chain-compromise/

[^socradar]: "Trivy-Linked Cisco Breach & ShinyHunters' Stolen Data Claim."  SOCRadar.  March 2026.  https://socradar.io/blog/trivy-cisco-breach-shinyhunters/

[^cybernews]: "Cisco threatened by ShinyHunters after alleged data heist."  Cybernews.  March 2026.  https://cybernews.com/security/hackers-blackmail-cisco-over-stolen-salesforce-data/
