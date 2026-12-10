# Debugging on a device

English | [简体中文](../zh/debugging.md)

Any OneKVM device works. Installing a development build needs root access over SSH, set up below.

## Prepare the device

1. Sign in to the web UI as an administrator.
2. Open **Advanced settings → Services → SSH settings**, add your public key
   under **Allowed SSH public keys** and save. Password login is disabled, so
   an empty list means no SSH access. Make sure the SSH service is running.
3. Check access: `ssh root@<device IP> onekvm-extension list`.
4. Let the device install packages signed with your key:
   `tools/onekvm-ext trust root@<device IP>`. The first `trust`, `pack` or
   `sign` creates your key in `~/.local/share/onekvm-ext/gnupg`
   (`$ONEKVM_EXT_HOME/gnupg` if that variable is set);
   `tools/onekvm-ext key` prints its public key. The device keeps the key in
   `/data/onekvm-devkit/` and uses it only for `onekvm-ext deploy`.

`onekvm-ext` uses your normal `ssh` client. Add `-p <port>` or
`-i <key file>` after the command name when you need them, or set up a host
alias in `~/.ssh/config`.

## Share a device

When other people or coding agents on your computer use the same device, lock
it for your session first:

```sh
eval "$(tools/onekvm-ext lock root@<device IP> --owner "<your name or task>")"
```

While the lock is held, `deploy`, `invoke`, `trust` and `untrust` from other
sessions stop with exit code 75 and say who holds the device; `status`,
`logs` and `screen` still work. `lock` sets `ONEKVM_EXT_SESSION` in your shell,
which lets your own commands through. A coding agent whose shell does not keep
variables puts `ONEKVM_EXT_SESSION=<token>` in front of each command.

| Command | Effect |
| --- | --- |
| `lock <dest> --for 30m` | Hold the device for 30 minutes (default 2 hours, at most 24); run it again in your session to extend |
| `lock <dest> --wait 600` | Wait up to 10 minutes for another session to end |
| `lock --status <dest>` | Show who holds the device |
| `unlock <dest>` | End your session |
| `unlock --force <dest>` | End another session; only for one that was abandoned |

Without a session, each of these commands holds the device only while it
runs. Sessions see each other only when they use the same lock directory,
`~/.local/share/onekvm-ext/locks/` by default; set `ONEKVM_EXT_LOCK_DIR` to
share another one. SSH aliases and addresses of the same device share a lock.

## Install a development build

```sh
tools/onekvm-ext deploy root@<device IP> onekvm-extension-weather_0.1.0-r0.debug20261209101500_aarch64_cortex-a53.ipk
```

`deploy` sends the package and its signature, `<package>.asc`, which `pack`
and `tools/onekvm-ext sign` write. If there is no signature, `deploy` signs
the package with your key first. On the device it checks the signature
against the keys registered with `trust` and installs nothing if none of them
signed the package.

The device itself installs only packages signed with the keys in its image,
unless root allows unsigned local packages for the current boot. After the
check, `deploy` does this for one installation:

```sh
install -m 0600 /dev/null /run/onekvm/allow-unsigned-extension-packages
onekvm-extension install-local --enable-after-install=true < package.ipk
rm -f /run/onekvm/allow-unsigned-extension-packages
onekvm-extension status <id>
```

If the file already exists, `deploy` neither creates nor removes it.
`deploy`, `trust` and `untrust` on the same device run one at a time; a
second command waits until the first one ends.

`--no-enable` installs without enabling. `--release-bundle` installs an IPKS
signed with the device image's keys, such as an official release bundle, as
it is: without your signature and without the marker file.

While the file in `/run/onekvm`
exists, **Plugins → Install local IPK or IPKS** in the web UI also accepts
unsigned packages (up to 32 MiB). A reboot removes the file.

## The edit–build–install loop

1. Edit the extension.
2. Build the working tree: `ipk=$(tools/onekvm-ext pack <extension directory>)`
   for a web page and shell extension, otherwise
   `ONEKVM_DEBUG_WORKTREES=<repository> make ONEKVM_MACHINE=<machine> build extension <key>`.
3. `tools/onekvm-ext deploy root@<device IP> <new IPK>`.
4. Check the result, as below.

What happens to each part after an install:

| Part | After installing a new build |
| --- | --- |
| Command methods | The next call runs the new program |
| Services and controllers | The host restarts them with the new version |
| Web page | Leave the page and open it again; page files are not cached |
| Screen App | Return to the App list and open the App again; the new bundle starts |
| Screen widgets and homes | Reload automatically when their bundle changes |

## Inspect

| Command | Shows |
| --- | --- |
| `tools/onekvm-ext status <dest> <id>` | Installed version, enabled and running state, and details |
| `tools/onekvm-ext invoke <dest> <id> <method> ['<json>']` | Calls a method like the web page does and prints its JSON result |
| `tools/onekvm-ext logs <dest> <id> [-n 200] [-f]` | Journal of the extension's units and of the extension host |
| `tools/onekvm-ext usage <dest> <id> [--for 60]` | CPU, memory, tasks and open files of the extension, and suggested `resource_limits` |
| `tools/onekvm-ext screen <dest>` | Screen App registration errors, App faults and catalog errors |

A method's stderr is not in `logs`. When the method exits with a non-zero
status, `invoke` and the web page get that text as the error message;
otherwise it is discarded. Only the main process and services write to the
journal.

On the device itself:

```sh
onekvm-extension list
onekvm-extension detail <id>            # manifest, state, methods
onekvm-extension health <id>
printf '{"amount":2}' | onekvm-extension invoke <id> <method>
echo '{"settings":{"step":3}}' | onekvm-extension configure <id>
onekvm-extension restart <id>
systemctl status 'onekvm-extension-<id>*'
journalctl -u 'onekvm-extension-<id>*' -u onekvm-extension-host.service -f
```

The main process runs in `onekvm-extension-<id>.service` (with
`onekvm-extension-<id>.socket` for socket activation) and command methods in
`onekvm-extension-<id>@helper.service`;
`systemctl list-units 'onekvm-extension-<id>*'` lists all of them.
`configure` takes `{"settings": {...}}` and optionally `"enabled": true|false`.

## Run a method by hand

A command method gets the request JSON on stdin and the declared non-secret
arguments on its command line, and prints one JSON value. To test the program
without the host, run it with the same environment:

```sh
mkdir -p /tmp/ext-data /tmp/ext-config
printf '{"step":2}' >/tmp/ext-config/config.json
printf '{}' | ONEKVM_EXTENSION_DATA=/tmp/ext-data \
  ONEKVM_EXTENSION_CONFIG=/tmp/ext-config \
  /data/onekvm/apps/<id>/<version>/bin/<program> increment
```

Inside the host the program runs as an unprivileged extension account with
the manifest's `resource_limits`; the installed version directory is
read-only and only `$ONEKVM_EXTENSION_DATA` and `$ONEKVM_EXTENSION_SOCKET`
are writable. A method that works by hand but fails
from the host usually writes outside the data directory, exceeds its memory
limit (the journal shows the OOM kill), runs too slowly under `cpu_quota`
(`command timed out`), or prints more than one JSON value. A run by hand has
none of these limits.

## Set resource limits

New extensions start with generous limits so that nothing slows them down
while you develop them: 32 MiB of memory, one whole CPU (`100%`), 32 tasks
and 64 open files. When the extension works, measure what it needs and set
`resource_limits` before you release it:

1. Deploy the extension with the development limits.
2. Run `tools/onekvm-ext usage root@<device IP> <id> --for 120`. While it
   runs, use every part of the extension: open its page, call each method and
   let its services do their usual work.
3. Copy the suggested `resource_limits` into `manifest.json.in`. If the report
   says that a limit was reached, raise that limit, deploy and measure again.
4. Deploy with the new limits and measure again. Check that methods still
   answer quickly enough; the report estimates how long the busiest second's
   work takes at the suggested `cpu_quota`.

| Column | Meaning |
| --- | --- |
| CPU peak | Most CPU used in one second, as a share of one CPU |
| CPU avg | Average CPU while measuring |
| Throttled | Time `cpu_quota` held the extension back |
| Memory peak, Tasks peak | Highest values since the unit started |
| Open files | Most files one process had open |

The suggestion adds headroom: CPU peak x1.5 but at least 25% (below that,
methods that run a few programs answer noticeably slower), memory x1.5 but at
least 8 MiB, tasks and open files x2. `pack --release` warns while the
development limits are still in place.

## Web page

Open the browser developer tools on the extension page. Errors thrown while
the page script loads appear in the console; `props.host.invoke()` failures
reject with the host's message. The page script is loaded again when you
leave and reopen the page.

## Screen App

- `tools/onekvm-ext screen <dest>` lists why an App did not register (for
  example a missing `icon.bin` or an unknown `required_features` entry) and
  recent guest faults.
- In the web UI, **Screen display → Remote display** shows the real screen
  and accepts touch and knob input.
- **Screen display → Developer** shows the component tree of a running App,
  its console output and errors, evaluates JavaScript, and pauses or steps
  frames.

See [Screen](screen.md#debugging) for details.

## Common problems

| Symptom | Cause and fix |
| --- | --- |
| `deploy`: the device trusts no signing key yet | Run `tools/onekvm-ext trust root@<device IP>` |
| `deploy`: the `.asc` file does not match the package | The package was rebuilt after it was signed; run `tools/onekvm-ext sign <package>` |
| `deploy`: the device does not trust the key that signed the package | Register that public key with `trust root@<device IP> <key file>`, or delete the `.asc` file so that `deploy` signs the package with your key |
| `install-local` rejects an unsigned package | The marker file is missing; use `onekvm-ext deploy`, or create it as root first |
| Install fails with an architecture error | Build for the device's machine (see [Environment](environment.md#machines)) |
| Method returns `decode method response` | The program printed nothing, text, or more than one JSON value on stdout; print diagnostics to stderr |
| Method returns `command timed out` | The method ran past `timeout_seconds` (default 10 s, up to 30), a background process it started still holds stdout or stderr open, or `cpu_quota` is too low (see [Set resource limits](#set-resource-limits)). Move long work to a service |
| `method … is unavailable while extension … is disabled` | Enable the extension or set `available_when_disabled` |
| Page shows an old version | Leave and reopen the page; the host serves the installed version only |
| App missing from the screen | Check `onekvm-ext screen`; the extension must be enabled |
| App shows `?` or empty boxes | Characters are missing from the bundle fonts; see [Screen](screen.md#text-and-fonts) |

## Clean up

```sh
ssh root@<device IP> onekvm-extension remove <id>   # keep settings and data
ssh root@<device IP> onekvm-extension purge <id>    # also delete them
```

Remove `/run/onekvm/allow-unsigned-extension-packages` if you created it by
hand, or reboot the device. End your session with
`tools/onekvm-ext unlock root@<device IP>` if you locked the device.

When you no longer debug on the device, first remove your signing key while
SSH still works: `tools/onekvm-ext untrust root@<device IP>`. Then remove
your SSH key under **Advanced settings → Services → SSH settings → Allowed SSH
public keys**. If you no longer need SSH, stop it and turn off **Start at
boot** under **Advanced settings → Services**. Every allowed key and a running
SSH service is a way into the device as root.
