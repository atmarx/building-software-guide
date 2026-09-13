# Node.js and npm

Node.js and npm form one of the largest software ecosystems. This appendix covers npm-specific dependency management, security practices, and common pitfalls.

!!! terminal "Beautiful Chaos"
    npm is chaos. Beautiful, productive chaos. Two million packages. Anyone can publish. left-pad and event-stream happened here. But also: incredible velocity, a package for everything, and an ecosystem that moves faster than any other. You just have to be careful. `npm ci`, audit religiously, and know what you're installing.

---

## The npm Ecosystem

npm hosts over 2 million packages. This abundance is both a strength and a risk—there's a package for everything, but quality varies wildly.

### Package Sources

**npm registry (registry.npmjs.org):** The default public registry. Anyone can publish.

**Scoped packages:** `@organization/package-name`. Can be public or private. Provides namespace protection.

**Private registries:** Enterprise alternatives (Artifactory, Verdaccio, npm Enterprise).

### Package Anatomy

```
my-package/
├── package.json        # Metadata, dependencies
├── package-lock.json   # Locked versions
├── node_modules/       # Installed dependencies (not committed)
├── index.js            # Main entry point
├── lib/                # Source code
└── README.md
```

## Dependency Management

### package.json

```json
{
  "name": "my-project",
  "version": "1.0.0",
  "dependencies": {
    "express": "^4.18.2",
    "lodash": "~4.17.21"
  },
  "devDependencies": {
    "jest": "^29.0.0",
    "eslint": "^8.0.0"
  },
  "optionalDependencies": {
    "fsevents": "^2.3.0"
  }
}
```

**Dependency types:**

| Type | When Installed | Use For |
|------|----------------|---------|
| `dependencies` | Always | Runtime requirements |
| `devDependencies` | `npm install` (not `--production`) | Build tools, tests |
| `optionalDependencies` | When available | Platform-specific |
| `peerDependencies` | User must install | Plugin compatibility |

### Version Specifiers

| Specifier | Meaning | Example |
|-----------|---------|---------|
| `^4.18.2` | Minor updates OK | 4.18.2 to <5.0.0 |
| `~4.17.21` | Patch updates OK | 4.17.21 to <4.18.0 |
| `4.18.2` | Exact version | Only 4.18.2 |
| `>=4.0.0` | Minimum | 4.0.0 or higher |
| `*` | Any | Anything (dangerous) |

**The `^` default is dangerous:**

```bash
# When you install
npm install lodash
# package.json gets: "lodash": "^4.17.21"
# Tomorrow, 4.18.0 could install instead
```

**Use exact versions for production:**

```bash
npm install --save-exact lodash
# package.json gets: "lodash": "4.17.21"
```

### Lock Files

`package-lock.json` records exact versions of everything installed:

```json
{
  "name": "my-project",
  "lockfileVersion": 3,
  "packages": {
    "node_modules/lodash": {
      "version": "4.17.21",
      "resolved": "https://registry.npmjs.org/lodash/-/lodash-4.17.21.tgz",
      "integrity": "sha512-..."
    }
  }
}
```

**Always commit package-lock.json.**

### Installing Dependencies

```bash
# Development: uses lock file, may update it
npm install

# CI/Production: uses lock file exactly
npm ci

# Add a package
npm install express

# Add as dev dependency
npm install --save-dev jest

# Add exact version
npm install --save-exact lodash@4.17.21
```

**`npm ci` vs `npm install`:**

| | npm install | npm ci |
|---|-------------|--------|
| Uses lock file | Yes, may update | Yes, strict |
| Speed | Slower | Faster |
| node_modules | Preserves | Deletes first |
| Use in CI | No | Yes |

## Security

### npm audit

```bash
# Check for vulnerabilities
npm audit

# JSON output for automation
npm audit --json

# Auto-fix where possible
npm audit fix

# Force fixes (may include breaking changes)
npm audit fix --force
```

### Vulnerability Response

When `npm audit` finds issues:

```bash
# See what's affected
npm audit

# Check if update is safe
npm outdated vulnerable-package

# Update specific package
npm update vulnerable-package

# If transitive dependency, use overrides
```

**Overrides for transitive dependencies:**

```json
{
  "overrides": {
    "vulnerable-package": "2.0.1"
  }
}
```

This forces a specific version even if a direct dependency requests something else.

### Supply Chain Security

**Block install scripts.**  The single highest-value setting on this page.  Most npm malware executes from a `preinstall`/`postinstall` hook the moment you resolve the package — you never have to import it.

```bash
# npm 12+ does this by default. Everything older does not:
npm config set ignore-scripts true

# Packages that legitimately compile native code need an explicit rebuild:
npm rebuild sharp
```

npm's flag is blunt — it disables *all* scripts, including your own project's, and there's no per-package allowlist.  pnpm 10+ handles this better: blocked by default, with an allowlist — `onlyBuiltDependencies` in pnpm 10, renamed `allowBuilds` in 10.26 and later.

Note the limit: this stops lifecycle hooks, not malicious code in the module body.  A payload in the package's exports runs at `require()` time regardless.

**Set a release cooldown.**  Refuse to install anything published in the last day, and let the rest of the internet find the malware for you.  Most registry compromises are caught in hours.

```ini
# .npmrc — npm 11.10.0+. The unit is DAYS.
min-release-age=1
```

```yaml
# pnpm-workspace.yaml — pnpm 10.16+. The unit is MINUTES.
# (pnpm 11 defaults this to 1440 already.)
minimumReleaseAge: 1440
```

Yarn Berry uses `npmMinimalAgeGate` in minutes; Bun uses `minimumReleaseAge` in seconds.  Every manager picked a different name and unit — check yours.  See [Time as a Control](../security/security-practices.md#time-as-a-control-caching-and-cooldowns) for the reasoning and the trade-offs.

**Verify package provenance:**

npm supports provenance attestations for packages published from CI:

```bash
# Check if package has provenance
npm view lodash --json | jq '.attestations'
```

**Use scoped packages for internal code:**

```bash
# Publish under your org scope
npm publish --access public  # @yourorg/package

# This prevents dependency confusion attacks
```

**Lock registry:**

```ini
# .npmrc
registry=https://registry.npmjs.org/
@yourorg:registry=https://npm.yourcompany.com/
```

### Dependency Review

Before adding a package:

```bash
# Check package info
npm view package-name

# Check download stats
npm view package-name downloads

# Check repository
npm view package-name repository

# Check for known vulnerabilities
npm audit package-name
```

**Red flags:**

- :material-close-circle:{ .red-flag } Very few downloads
- :material-close-circle:{ .red-flag } No repository link
- :material-close-circle:{ .red-flag } Recent ownership change
- :material-close-circle:{ .red-flag } Name similar to popular package (typosquatting)

## Alternative Package Managers

### Yarn

```bash
# Install
yarn install

# Add package
yarn add lodash

# CI install (like npm ci).  --frozen-lockfile is Yarn 1 syntax;
# Yarn 2+ renamed it, and implies it whenever CI is set.
yarn install --immutable

# Uses yarn.lock instead of package-lock.json
```

### pnpm

```bash
# Install
pnpm install

# Add package
pnpm add lodash

# Uses pnpm-lock.yaml
# Saves disk space via hard links
```

**Feature comparison:**

| Feature | npm | Yarn | pnpm |
|---------|-----|------|------|
| Lock file | package-lock.json | yarn.lock | pnpm-lock.yaml |
| Workspaces | Yes | Yes | Yes |
| Plug'n'Play | No | Yes | No |
| Disk efficiency | Low | Medium | High |
| Speed | Good | Good | Better |

## Common Issues

### Phantom Dependencies

```javascript
// Works because lodash is a transitive dependency
const _ = require('lodash');

// But if the parent dependency removes lodash, this breaks
// Solution: Declare all dependencies you use directly
```

### Peer Dependency Warnings

```
npm WARN react-dom@18.2.0 requires react@^18.2.0
```

Fix: Install the peer dependency yourself.

```bash
npm install react@18.2.0
```

### Engine Requirements

```json
{
  "engines": {
    "node": ">=18.0.0",
    "npm": ">=9.0.0"
  }
}
```

Enforce with:

```ini
# .npmrc
engine-strict=true
```

### Cleaning Up

```bash
# Remove unused packages
npm prune

# Clear cache
npm cache clean --force

# Check for outdated
npm outdated
```

## Best Practices Checklist

- [ ] `package-lock.json` committed
- [ ] Using `npm ci` in CI/CD
- [ ] Install scripts blocked (`ignore-scripts`, or npm 12+ default)
- [ ] `min-release-age` set to at least 1
- [ ] `npm audit` in CI pipeline
- [ ] No `*` or unbound versions
- [ ] Direct dependencies explicitly declared
- [ ] `.npmrc` locks registry configuration
- [ ] Security updates applied promptly
- [ ] Private packages use scoped names

## Quick Reference

### Essential Commands

```bash
npm ci                    # CI install (use in pipelines)
npm audit                 # Check vulnerabilities
npm outdated              # Check for updates
npm update package-name   # Update specific package
npm ls package-name       # See dependency tree
npm view package-name     # Package info
```

### Version Cheat Sheet

| Want | Use |
|------|-----|
| Exact version | `1.2.3` |
| Patch updates | `~1.2.3` |
| Minor updates | `^1.2.3` |
| Latest | `*` (don't) |

### File Purposes

| File | Purpose | Commit? |
|------|---------|---------|
| package.json | Dependencies you want | Yes |
| package-lock.json | Dependencies you got | Yes |
| node_modules/ | Installed code | No |
| .npmrc | npm configuration | Usually yes |
