# eMudhra (2026)

**The Lesson:** One of the private keys was the number 4.  It wasn't an attack.  It was a one-off Python script, run once during a key migration, with a single line that cut a 48-byte key down to one byte.  Nothing checked the key's strength.  Then the fix taught a second lesson: the trust store your code ships with is a dependency too.  It has versions, it gets pinned, it goes stale inside your base image, and its emergency patch broke Python at American universities for a day.

---

## What Happened

eMudhra is an Indian certificate authority.  Its roots were in every major trust store: Mozilla, Chrome, Apple, Microsoft.  Sectigo had cross-signed some of its CAs as well.[^bz-0]  One of its roots, G1, mainly served a single North American customer: InCommon, the certificate service Internet2 runs for many US research universities.[^bz-82][^incommon]

On October 17, 2026, a researcher sent proof to the root programs that he held the private keys for eight eMudhra intermediate CAs.  Six could issue TLS certificates trusted by every major browser.  The other two were code-signing CAs trusted by Microsoft.[^bz-0]  Scott Helme found that one of the keys was the integer **4**.  He also pulled 56 and 115 out of public certificates.[^register]  Others found the rest, and all eight were below 256.[^bz-5]

Times in UTC:

| When | Event |
|---|---|
| 30 Apr 2025 | Key ceremony: 24 intermediates generated.  A migration script truncates eight of them.[^bz-82] |
| Jun 2025 | CRLs for six of those intermediates fail to verify.  Fixed by re-signing, "at the symptom level."[^bz-82] |
| 17 Oct 2026, 20:06 | Report reaches Mozilla, forwarded by the Chrome Root Program, with proof of key control[^bz-0] |
| 17 Oct, 21:48 | Mozilla recovers the keys itself, without the reporter's method[^bz-0] |
| 17 Oct, 22:59 | Firefox blocks the six TLS intermediates[^bz-0] |
| 18 Oct, 09:24–09:38 | eMudhra revokes all eight[^bz-44] |
| 18 Oct, 16:21 | `certifi` 2026.10.18 removes **every** emSign root[^pypi] |
| 19 Oct | Michigan, InCommon, and Arizona State report Python breaking[^certifi-439] |
| 20 Oct, 02:24 | `certifi` 2026.10.19 restores the unaffected roots[^pypi][^certifi-440] |
| 20–21 Oct | 107,107 certificates signed with six of the compromised keys show up in Certificate Transparency logs[^bz-44] |
| 10 Nov | eMudhra's incident report: a script bug.  It is leaving public TLS.[^bz-82] |
| 16 Nov | InCommon's deadline to replace affected certificates.  Issuance moved to SSL.com.[^incommon] |

The keys were 8-bit numbers.  Mozilla's investigator noted they could be found "by just generating the 'first' 256 P384 keys."  He added that local AI agents recovered them on the first try when told it was a CTF.[^bz-5]

## The Script

eMudhra's own account is in its incident report on Mozilla's bug tracker, and it's worth reading in full if you've ever written a script you meant to run once.[^bz-82]

The keys for its new US and EU facilities were supposed to be generated on hardware security modules (HSMs) in those facilities.  The US HSMs were delayed by supply-chain problems.  So eMudhra generated the keys on HSMs it already had and planned to move them by wrapping, meaning encrypting each key for transport.  That needed a custom Python script to drive the HSM.  In eMudhra's words, it was "the first and only time this process has been used."[^bz-82]

The HSM generated the keys correctly.  Then the script read each unwrapped key back into host memory and created a new key object from that value.  For the eight elliptic-curve keys:

> a single line in that read-back truncated the private value to its leading byte, so the re-created object held a scalar below 256; this re-created object (not the originally generated key) was used to produce the CSR and was certified.[^bz-82]

The Register's summary: eMudhra "ignored 47 of the 48 bytes."[^register-script]

Every signature those keys made was valid.  Certificates issued, chains validated, browsers drew padlocks.  A key of 4 works exactly like a strong key.  The only difference is that anyone can compute it.  No functional test can see that, because nothing is functionally wrong.

There was one early warning.  In June 2025, the first CRLs from these CAs failed to verify, because they'd been signed by the original HSM keys while the certificates named the truncated ones.  eMudhra fixed it by re-signing with the other key object.  It went no further, and its report lists that among the contributing factors.  The first one listed is shorter: "The ceremony had no key-strength verification step."[^bz-82]

None of this is exotic.  A one-off script.  A migration the process was never designed for.  A property nobody tested, because the code ran without errors.  A strange symptom fixed where it showed up instead of where it came from.  This guide's chapter on [how scripts become software](../concepts/scripts-become-software.md) is about research code, but a CA's key ceremony is subject to the same rules.

!!! note "The bigger curve didn't help"
    The truncated keys were on **P-384**, the larger of the two curves CAs commonly use.  Its strength assumes the private key is a random 384-bit number.  These were 8-bit numbers.  Picking a stronger algorithm protects you from better math.  It does nothing about a key that was never strong.

## Revocation Didn't Reach Anyone

eMudhra revoked the intermediates the morning after the report.  Two days later, someone used six of the leaked keys to sign 107,107 certificates and logged them publicly.  Most were proof-of-concept certificates for `google.com`.  None pointed to eMudhra's revocation servers, and all but two had no revocation pointer at all.[^bz-44]

That's the problem with revoking an intermediate.  Most clients check revocation only for the leaf certificate, if they check at all.  A leaf with no revocation pointer gives them nothing to check.  The bad certificates were rejected only by clients that check every CA in the chain, receive a pushed blocklist (Firefox's OneCRL, Chrome's CRLSet), or no longer trust the root.[^bz-44]

Browsers have the first two.  Your Python script has only the third.

## The Fix That Broke the Universities

`certifi` is the package that gives `requests`, `urllib3`, and `pip` their list of trusted CAs.  It is Mozilla's root list, repackaged as a Python package.  Your code probably depends on it, though you probably never chose it.  It comes in through `requests`.

GitHub's advisory marked **every `certifi` release from 2019.03.09 on** as vulnerable.[^ghsa]  That's every one of them shipped in the last seven years.  If your lockfile pins one, your code trusts eMudhra's roots until you change that line.

`certifi` had one tool for the job.  As a maintainer explained on the issue tracker:

> there's no facility for revoking an intermediate only.  Given the alternate of exposing every user of certifi to MITM attacks, there was no better choice.[^certifi-439]

So 2026.10.18 removed every emSign root.  That included G1, the root behind InCommon, whose intermediates were never compromised.  The next day the issue tracker filled up:[^certifi-439]

> This will break quite a bit of Python software in the US Research & Education community.  Internet2's InCommon certificate service uses the emSign root CA, and that service is used by quite a few Research & Education institutions across the US.

University of Michigan and Arizona State both reported in.  Within a day, 2026.10.19 restored the unaffected roots.[^certifi-440]  A third release on the 23rd trimmed the list again.[^pypi]

Look at this from the reader's chair.  A grad student's analysis script fetches data from their own university's server.  It stopped working over a weekend, and nothing in the script or the server had changed.  The failing dependency was one they didn't know they had, and the update that broke it was a security fix.  A day later the same `pip install -U` fixed it.

That was only the first wave.  When eMudhra left public TLS, every certificate under its remaining root had to be replaced on a short deadline.[^bz-82][^incommon]  Higher ed institutions were scrambling.  Responses from eMudhra and its subsidiaries were underwhelming.

## Which Trust Store?

"Update your CA certificates" sounds like one task.  In a typical research Python container it's at least four, and each has its own owner:

| Who's asking | Where it looks | Who updates it |
|---|---|---|
| `requests`, `pip`, `urllib3` | `certifi`'s bundled list | You, when you bump `certifi` in your lockfile |
| `uv` | Its own bundled roots[^uv-22760] | You, when you upgrade `uv` |
| `curl`, `git`, Python's `ssl` without `certifi` | The OS `ca-certificates` package | The distro, then you, when you rebuild the image[^uv-22789] |
| Java | The JRE's own `cacerts` keystore | The JDK vendor, and on some distros a separate regeneration step[^problem] |

These layers didn't get fixed together.  Astral updated `uv`'s bundled roots on October 20.  The Docker images it published that afternoon were built on a Python base image from October 6, so they still had the old system `ca-certificates`.  In the issue's words, `curl`, `git`, and Python's `ssl` without `certifi` "still trust the affected eMudhra chain."  The images were rebuilt the next day.[^uv-22789]  The application layer was patched.  The layer under it wasn't.

There's a reason the OS bundle matters so much.  Sonatype's remediation script puts it in one line: OpenSSL, libcurl, and git "apply no blocklist to certificates a server sends, so the roots themselves must be gone from the PEM bundle."[^nexus]  For most of what runs in your container, the only fix is a root removed from a file, in a layer you have to rebuild.

CPython added a last line of defense.  Its emergency releases block the compromised keys inside the `ssl` module itself, so `pip` is safe "even if `pip` hasn't been updated yet."[^cpython]  That only helps if you're on one of those releases.

## What Would Have Held

**A test for the property you need, not just whether the code ran.**  The attack was trying the smallest keys.  That's also the cheapest check that would have caught this.  On the public key it takes milliseconds:

```python
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives import serialization as s

def point(key):
    return key.public_bytes(s.Encoding.X962, s.PublicFormat.UncompressedPoint)

def small_scalar(pub, curve=ec.SECP384R1(), limit=2**16):
    """Return k if pub == k*G for some small k, else None."""
    target = point(pub)
    for k in range(1, limit):
        if point(ec.derive_private_key(k, curve).public_key()) == target:
            return k
    return None
```

It doesn't prove a key is good.  It proves the key isn't broken in this one cheap way.  That would have been enough.  The general rule matters more than the snippet.  When a script handles something whose correctness you can't see, such as a key, a checksum, a random seed, or a unit conversion, assert the property you need.  Don't settle for "it ran without errors."

**Knowing which trust stores you have.**  You can't patch a dependency you don't know about.  Look at the table above for your own containers.  For each row, know what version you ship and how it gets updated.

**Pinning, with someone responsible for the update.**  This guide tells you to [pin your base image by digest](../concepts/build-environment.md#tags-move-digests-dont) and [lock your dependencies](../concepts/versioning-and-lockfiles.md).  That's still right.  But a pinned `certifi` and a pinned base image are both pinned trust.  When the trust changes, nothing reaches you until you rebuild.  Pinning moves the update from someone else's schedule to yours, and then you have to actually do it.

**A build-time test of what you trust.**  Sonatype's response shows how.  The Nexus image deletes the four eMudhra roots from the JRE's keystore and adds them to Java's `blocked.certs`.  Then a check fails the build if the JRE still accepts any chain from the advisory's test hosts.[^nexus]  The fix gets tested in CI like any other code.

## Why It Mattered

**A key can be valid and worthless.**  Every signature verified.  The certificate chains were correct.  Functional tests can't catch a weak key, because a weak key works.

**Trust stores are dependencies.**  They ship as packages (`certifi`, `ca-certificates`, `webpki-roots`), get pinned in lockfiles, and get baked into images.  They go stale the same way your other dependencies do.  Seven years of `certifi` releases became vulnerable in one evening.

**The fix can break you too.**  The cheapest correct response, dropping the root, broke legitimate certificates at universities whose CA had done nothing wrong.  That was the right call, and it still cost them.  If you depend on a smaller CA, ask what happens when someone else's mistake takes down its root.

**Fixes land one layer at a time.**  `uv` was patched before its base image.  The OS bundle needed a rebuild.  Java needed its own step.  "We updated" only covers the layer you updated.

## Where It Sits

| | [OVHcloud CLI](ovhcloud-cli.md) | [tj-actions](tj-actions.md) | eMudhra |
|---|---|---|---|
| **What broke** | Release files swapped | Git tags repointed | CA keys trivially recoverable |
| **Attacker needed?** | Yes | Yes | No, just a script bug |
| **Signatures valid?** | Checksums matched (swapped too) | N/A | **Every one** |
| **Your exposure** | Downloads in a 90-minute window | Workflows using the tag | Every client trusting the roots, for about 18 months |
| **What you had to update** | The binary | The pin | **A list of CAs you probably didn't know you had** |

The other two are about names that point at the wrong bytes.  Here the bytes were what they claimed to be, the CA's own keys, and the keys were simply too small to protect anything.  The [trust section](../security/trust/index.md) argues that every trust chain is a lease with an expiry date.  This one lasted about eighteen months.

---

[^bz-0]: "eMudhra: Compromised private keys for intermediate certificates." Mozilla Bugzilla, bug 2083449, comment 0.  18 October 2026.  https://bugzilla.mozilla.org/show_bug.cgi?id=2083449#c0 — report timeline, the eight intermediates, Mozilla's independent recovery and OneCRL block.

[^bz-5]: Mozilla, preliminary investigation.  Bug 2083449, comment 5.  18 October 2026.  https://bugzilla.mozilla.org/show_bug.cgi?id=2083449#c5 — the 30 April 2025 batch of 24, all eight impacted keys below 256, recovery by "generating the 'first' 256 P384 keys," and the AI-agent test.

[^bz-44]: Bug 2083449, comment 44.  25 October 2026.  https://bugzilla.mozilla.org/show_bug.cgi?id=2083449#c44 — eMudhra's revocation times, the 107,107 certificates logged 20–21 October, and why leaf-only revocation checking misses them.

[^bz-82]: eMudhra, full incident report.  Bug 2083449, comment 82.  10 November 2026.  https://bugzilla.mozilla.org/show_bug.cgi?id=2083449#c82 — the key-migration script, the truncating line, the HSM supply delay, contributing factors, revocation of the RSA intermediates, and the exit from public TLS.

[^register]: Simon Sharwood.  "Indian certification authority eMudhra's private keys compromised – one of them was the number 4."  The Register.  20 October 2026.  https://www.theregister.com/security/2026/10/20/indian-certification-authority-emudhras-private-keys-compromised-one-of-them-was-the-number-4/5304312

[^register-script]: Simon Sharwood.  "Disgraced former CA eMudhra blames buggy script for hopelessly weak certificates."  The Register.  12 November 2026.  https://www.theregister.com/security/2026/11/12/disgraced-former-ca-emudhra-blames-buggy-script-for-hopelessly-weak-certificates/5309244

[^incommon]: "Moving Forward Together: InCommon Certificate Service Update."  InCommon.  Updated 12 November 2026.  https://incommon.org/about/news/incommon-certificate-service-update — issuance moved from emSign to SSL.com, and the 16 November replacement deadline.

[^pypi]: `certifi` release history.  PyPI JSON API.  https://pypi.org/pypi/certifi/json — upload times for 2026.10.18 (18 Oct, 16:21 UTC), 2026.10.19 (20 Oct, 02:24 UTC) and 2026.10.23.

[^certifi-439]: "Why was emSign removed?"  python-certifi issue #439.  19 October 2026.  https://github.com/certifi/python-certifi/issues/439 — the maintainer's explanation and reports from Michigan, InCommon/Internet2 and Arizona State.

[^certifi-440]: "Restore unaffected emSign roots."  python-certifi pull request #440.  https://github.com/certifi/python-certifi/pull/440

[^ghsa]: "certifi bundles emSign root CAs with compromised intermediate CA keys."  GitHub Security Advisory GHSA-6q48-6c7w-9gw2.  20 October 2026.  https://github.com/advisories/GHSA-6q48-6c7w-9gw2 — affected range `>= 2019.03.09, < 2026.10.18`, and "rebuild container images that vendor certifi."

[^uv-22760]: "Bump webpki-root-certs to 1.0.10."  astral-sh/uv pull request #22760.  20 October 2026.  https://github.com/astral-sh/uv/pull/22760

[^uv-22789]: "Rebuild 0.13.4 Docker images to pick up patched ca-certificates (eMudhra CA compromise)."  astral-sh/uv issue #22789.  https://github.com/astral-sh/uv/issues/22789 — image build times and the stale base layer.

[^cpython]: "Python 3.15.2, 3.14.10, 3.13.18, 3.12.16 and 3.11.18 are out."  Python Discourse.  https://discuss.python.org/t/python-3-15-2-3-14-10-3-13-18-3-12-16-and-3-11-18-are-out/109678 — CVE-2026-115557, keys blocked in the `ssl` module.

[^nexus]: `revoked-certs/distrust-emudhra-roots.sh` and `revoked-certs/emudhra/EmudhraChainCheck.java`.  sonatype/docker-nexus3.  https://github.com/sonatype/docker-nexus3/tree/4cfad10cca7e797d1882ded066be7bcc3b4ab8bb/revoked-certs

[^problem]: "eMudhra: we have a problem."  Community remediation page.  https://emudhra.we-have-a-problem.com/ — per-platform steps, including regenerating the Debian/Ubuntu Java keystore.
