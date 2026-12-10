# Releasing an extension

English | [简体中文](../zh/release.md)

## Versions

- `version` in the installed manifest comes from the recipe's `PV` (the
  `_<version>.bb` part of the recipe file name). Raise it for every release.
- Raise `VERSION ?=` in the Makefile and rename the recipe (`git mv`)
  together, so that `onekvm-ext pack` and the recipe agree.
- Keep the version while you develop. `deploy` replaces the installed
  package even at the same version, and the browser checks page files again
  each time the page opens.
- `PR` (package revision) is for packaging-only rebuilds of the same version.
- Working-tree builds add `.debug<UTC time>` to the revision. Do not publish
  them.
- `onekvm-ext pack` takes the version from `VERSION ?=` in the Makefile (or
  `--version`). It adds `.local<UTC time in milliseconds>` to the revision unless you pass
  `--release`. Do not publish those development packages either.

## Pinned build

A release is built from a commit, not from the working tree:

1. Commit and tag the extension (`git tag v0.2.0`).
2. Rename the recipe to the new version if `PV` changed.
3. Run `onekvm-ext register <extension directory>` to write the commit into
   `kas/components-local.lock`.
4. Build without `ONEKVM_DEBUG_WORKTREES`:
   `make ONEKVM_MACHINE=<machine> build extension <key>`.
5. Repeat step 4 for each package architecture you support (see
   [Environment](environment.md#machines)).

A web page and shell extension needs no pinned build: check out the tag and
run `tools/onekvm-ext pack --release <extension directory>`. The one package
installs on every machine.

When the repository is public, set `ONEKVM_COMPONENT_GIT_URI` in the recipe
to its HTTPS Git URL and use that URL in the lock line (`https://…`), so other
people can build the same commit.

## Ways to distribute

| Way | Who can install | What you need |
| --- | --- | --- |
| IPK file for testers | Users with root SSH access to their device | Send the `.ipk`, its `.ipk.asc` and your public key (`tools/onekvm-ext key > key.asc`). Testers run `onekvm-ext trust root@<device IP> key.asc` once, then install as in [Debugging](debugging.md#install-a-development-build) |
| Your own package source | Anyone who adds your source in the Plugin Marketplace | A web server and an OpenPGP signing key |
| OneKVM package feed | Every OneKVM user | Review by the OneKVM project |

Devices verify signatures: a normal installation accepts packages from a
package source signed by a key the device trusts, or offline bundles (IPKS)
signed with the OneKVM feed key. Unsigned packages install only after root
allows them for the current boot.

### Your own package source

A package source is an opkg feed: a directory served over HTTPS with the IPKs,
an index and a detached signature of the index.

```text
https://example.com/onekvm/aarch64_cortex-a53/
├── Packages        index of the IPKs in this directory
├── Packages.gz     the same, gzip-compressed
├── Packages.asc    ASCII-armored detached OpenPGP signature of Packages
└── onekvm-extension-weather_0.2.0-r0_aarch64_cortex-a53.ipk
```

1. Create a signing key once and keep the private key off the server:
   `gpg --quick-generate-key "Weather extension feed" ed25519 sign never`.
2. Build the index with an opkg index tool, for example `opkg-make-index`
   from opkg-utils: `opkg-make-index . > Packages && gzip -k9 Packages`.
3. Sign it: `gpg --armor --detach-sign --local-user <key ID> --output Packages.asc Packages`.
4. Export the public key: `gpg --armor --export <key ID> > feed-key.asc`.
5. Publish one directory per package architecture.

Users add the source in the **Plugin Marketplace** page with one feed line per
architecture and your public key, for example:

```text
src/gz weather https://example.com/onekvm/aarch64_cortex-a53
```

Feed lines are `src/gz <name> <URL>` (or `src`); the name may contain letters,
digits, `-`, `_` and `.`. The device refuses a custom source without a public
key that can sign. After saving, your extensions appear in the marketplace
and install and update like built-in ones.

### OneKVM package feed

Extensions in the OneKVM feed are listed in the distro's
`kas/components-extensions.lock` and signed by the OneKVM project. Open an
issue or a pull request on
[`onekvm-distro`](https://github.com/onekvm/onekvm-distro) with the
public repository, the commit, the machines you tested and what the extension
does. Expect review of permissions, capabilities and network access.

## Release checklist

1. `tools/onekvm-ext check <extension directory>` passes.
2. `resource_limits` come from measuring the extension with `onekvm-ext usage`
   ([Set resource limits](debugging.md#set-resource-limits)).
3. The pinned build succeeds for every supported architecture without QA
   warnings, or `pack --release` succeeds.
4. Fresh install, upgrade from the previous version, disable, enable and
   removal work on a device; settings and data survive the upgrade.
5. Every method, the page and the screen App work in English, Simplified
   Chinese and Traditional Chinese.
6. Permissions and capabilities are the minimum the extension needs.
7. The version is raised and the change log or release notes say what changed.
