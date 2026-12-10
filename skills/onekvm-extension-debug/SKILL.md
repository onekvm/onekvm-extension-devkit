---
name: onekvm-extension-debug
description: Install, run and debug a OneKVM extension on a device over SSH - register a signing key, deploy a signed IPK, call methods, read logs, check health and screen App registration, and clean up. Use when testing an extension build on hardware or diagnosing a failing method, page, service or screen App.
---

# Debug a OneKVM extension on a device

Paths are relative to the devkit root (the checkout with `tools/onekvm-ext`).
The full guide is `docs/en/debugging.md`. `<dest>` is an SSH destination such
as `root@<device IP>`; add `-p`/`-i` after the subcommand when needed.

Explain things to the user like to a five-year-old (ELI5): everyday words,
short sentences, and what it means for them. Keep commands, file names and
menu paths exact.
When something fails, first say what happened and what you will do next;
show error text only after that.

## Before you start

- The user's SSH public key must be in the web UI under
  **Advanced settings → Services → SSH settings → Allowed SSH public keys**.
  Check with `ssh <dest> onekvm-extension list`.
- Register the signing key once per device: `tools/onekvm-ext trust <dest>`.
  It creates the user's key on first use; `deploy` refuses packages that no
  registered key signed.
- Only use the device the user gave you.
- If other people or agents on this computer may use the device, lock it:
  `tools/onekvm-ext lock <dest> --owner "<task>"` prints
  `export ONEKVM_EXT_SESSION=<token>`. Put `ONEKVM_EXT_SESSION=<token>` before
  every later `onekvm-ext` command (each shell call starts fresh), and
  `--for 4h` or `lock` again for long work. Exit code 75 means another session
  holds the device: tell the user or wait with `lock --wait <seconds>`; never
  `unlock --force` a session that is not yours.
- Build the IPK first: `ipk=$(tools/onekvm-ext pack <extension dir>)` for a
  web page and shell extension (one package for every machine), otherwise
  for the device's architecture with the `onekvm-extension-environment` skill.

## Loop

```sh
tools/onekvm-ext deploy <dest> <ipk>                  # check the signature, install and enable
tools/onekvm-ext status <dest> <id>                   # version, enabled, health
tools/onekvm-ext invoke <dest> <id> <method> '<json>' # call like the web page
tools/onekvm-ext logs <dest> <id> -n 200              # unit and host journal
tools/onekvm-ext usage <dest> <id> --for 120          # CPU, memory, tasks, files; suggested limits
tools/onekvm-ext screen <dest>                        # screen App registration and faults
```

`deploy` sends `<ipk>.asc` (from `pack` or `tools/onekvm-ext sign`; it signs
the IPK itself if the file is missing) and checks it on the device against
the keys in `/data/onekvm-devkit/trusted.kbx`. Then it creates
`/run/onekvm/allow-unsigned-extension-packages` if it is missing, runs
`onekvm-extension install-local --enable-after-install=true` and removes the
file it created, even on failure. Commands on one device wait for each
other. It replaces the installed
package even when the new one has the same or an older version.
`deploy --release-bundle` installs an IPKS signed with the image's keys
without a developer signature or the marker.

After a new install: methods use the new program immediately, services are
restarted by the host, the web page needs to be left and reopened, the screen
App needs to be reopened from the App list.

## Diagnose

| Symptom | Check |
| --- | --- |
| `deploy`: device trusts no signing key | `tools/onekvm-ext trust <dest>` |
| `deploy`: `.asc` does not match the package | Rebuilt after signing: `tools/onekvm-ext sign <ipk>` |
| `deploy`: key that signed the package is not trusted | Someone else signed it: `trust <dest> <their public key file>`, or delete the `.asc` to sign with the user's key |
| Install rejected | Architecture matches the device (`pack` packages are `all`); unsigned marker present (use `deploy`) |
| `decode method response` | Program must print exactly one JSON value on stdout; diagnostics to stderr |
| `command timed out` | Past `timeout_seconds` (default 10 s, max 30); a background child holding stdout/stderr; `cpu_quota` too low (`usage` shows Throttled). Long work belongs in a service |
| Method error text | Method stderr is returned only on non-zero exit and is never in `logs`; reproduce by hand to see it |
| Unavailable while disabled | Enable it or set `available_when_disabled` |
| Permission or write errors | Only `$ONEKVM_EXTENSION_DATA` is writable; installed files are read-only |
| Killed process | `resource_limits` too small; `usage` reports OOM kills and reached limits |
| Setting limits before a release | Deploy with the development limits, run `usage <dest> <id> --for 120` while using every feature, copy the suggested `resource_limits`, deploy and measure again |
| App not on screen | `tools/onekvm-ext screen` errors; extension enabled; icon.bin and bundle installed |
| `?` glyphs on screen | Add characters to `screen-app/src/glyphs.txt` or source literals |

Reproduce a method outside the host on the device:
`printf '{}' | ONEKVM_EXTENSION_DATA=/tmp/d ONEKVM_EXTENSION_CONFIG=/tmp/c /data/onekvm/apps/<id>/<version>/bin/<prog> <args>`.

Useful device commands: `onekvm-extension detail|health|restart <id>`,
`echo '{"settings":{…}}' | onekvm-extension configure <id>`,
`systemctl list-units 'onekvm-extension-<id>*'`,
`journalctl -u 'onekvm-extension-<id>*' -f`.

For the screen use the web UI: **Screen display → Remote display** (live
screen with touch and knob input) and **Screen display → Developer**
(component tree, console, eval, pause/step).

## Finish

Remove test installs the user did not ask to keep:
`ssh <dest> onekvm-extension remove <id>` (keeps data) or `purge <id>`.
Make sure the marker file is gone, and `unlock <dest>` if you locked the
device. Do not reboot, change the kernel,
partitions or boot loader unless the user asked for it.

When the user is done, warn them that their key gives root SSH access: they
should first remove the signing key with `tools/onekvm-ext untrust <dest>`,
then remove the SSH key under **Advanced settings → Services → SSH settings →
Allowed SSH public keys** and, if they no longer need SSH, stop it and turn
off **Start at boot** under **Advanced settings → Services**.
