# Create a first OneKVM plugin with an AI assistant

## Check access first

Use the user's language. Choose how to help based on what you can actually
do in the user's project folder. Browsing GitHub or running code in a
separate sandbox does not give you access to that folder.

- **Direct access.** If you can read and write files and run commands there,
  follow the steps below. Reuse an existing devkit checkout.
- **Guided setup.** If any of those abilities is missing, say which parts
  the user will do. Ask about their operating system and plugin idea in
  chat. Offer to continue here or to have them send the same prompt to
  Codex CLI or Claude Code in an empty folder for automatic setup.

In guided setup, apply the steps below one at a time. Give the working
directory, a command to copy or a file path and its contents, and the
expected result. Wait for confirmation or a redacted error before moving
on. If you cannot read a reference, ask for the relevant section or
template excerpt. Never request passwords, private keys, tokens or entire
configuration dumps. If the user cannot run a terminal either, provide
the plan, files and remaining checks for someone with access.

For example, if the user needs the devkit and has Git, have them open a
terminal in an empty folder and run

```sh
git clone https://github.com/onekvm/onekvm-extension-devkit.git
```

Ask whether the `onekvm-extension-devkit` folder appeared. If the clone
fails, resolve that error before referring to files in the checkout.

Paths below are relative to the workspace: the directory that contains this
`onekvm-extension-devkit` checkout. Read the skills in
`onekvm-extension-devkit/skills/*/SKILL.md` when a step names them; they hold
the details and the error tables.

## Talking to the user

Use the explanation level from step 1 for questions, the plan, errors and
the hand-over. In guided setup, ask in chat and remember the answer for
this conversation. Skip the `explain` commands in this guide and the skills.

| Level | For | The same point at that level |
| --- | --- | --- |
| `simple` | People who do not program; explained like to a five-year-old (ELI5) | "The extension may connect to other computers on your network." |
| `medium` | People who program but do not know OneKVM or Linux | "It needs the `network` permission, which lets it connect to other computers." |
| `technical` | Developers | "Permissions: `network`." |

The user can change the level at any time. With direct access, save the new
one with `onekvm-ext explain <level>`.

A plan at the `simple` level (step 4):

```text
My plan for "Network check":
- The extension gets its own page. You type a computer's address and a
  port number (which door on that computer to knock on), then press Check.
- The device tries to connect and shows whether it worked and how long it
  took.
- For this the extension may connect to other computers on your network.
  It cannot change your device's settings.
- I will try it with an address that answers and one that does not.
Shall I build it?
```

At the `technical` level the same plan names the methods, the permissions
and the build path directly.

## Asking the user

Use answers already given. Choose names and a build path, then agree on
the plan with the user before writing code. **Device access is optional**
in both modes. Offer local checks or testing on a specific device. Unless
the user authorizes device testing, skip steps 2, 3, 9 and 11 and
all device commands, including those in the skills. Ask for the model only
if it affects the plan or build.

Use a question tool if available, or list choices in chat. Ask for help
when a requirement is unclear, software is missing or you need `sudo`.

Never flash images, change partitions or reboot the device.

## Steps

1. **How to explain, and what to build.** With direct access, run
   `onekvm-extension-devkit/tools/onekvm-ext explain` to check the saved
   preference. If unknown, offer "Simply, without technical words", "With
   some technical words" and "Technically, as to a developer". Save the
   choice only with direct access. If the goal is unclear, ask "What should
   the extension do?" without options and wait for the answer.
2. **Optional device testing.** Confirm the target and permission to install
   test builds before connecting. Explain that adding an SSH key grants
   root access. Use a public key on the user's computer
   (`~/.ssh/id_ed25519.pub` or another `*.pub`). If needed, help them create
   one. Have them copy the public key directly into **Advanced settings →
   Services → SSH settings → Allowed SSH public keys**. In guided setup,
   keep the address and keys local. Use a placeholder for the device IP
   and tell the user where to substitute it.
3. **Look at the device and register the signing key.**

   ```sh
   ssh root@<device IP> 'opkg print-architecture; onekvm-extension list'
   onekvm-extension-devkit/tools/onekvm-ext trust root@<device IP>
   ```

   The last `arch` line is the machine with `_` for `-` (for example
   `onekvm_nanokvm_pro` → `onekvm-nanokvm-pro`). The README machine table
   tells you whether the device has a screen. `trust` creates the user's
   signing key on first use and registers its public key on the device;
   `deploy` installs only packages signed by a registered key. If `trust`
   says GnuPG is missing, install `gpg` first (step 5). If other agents or
   people on this computer use the same device, lock it for this session first
   ([Share a device](debugging.md#share-a-device)).
4. **Plan.** Read the *Plan* section of the `onekvm-extension-create`
   skill and write a short plan: what the user sees, what runs on the device
   (each method with its arguments and result, services), the device
   programs it calls (check with `ssh root@<device IP> 'command -v …'` when
   authorized, otherwise mark them unverified),
   settings, permissions with reasons, the build path, the names, and how you
   will test each feature. Choose the smallest build path that fits:
   - *Light*: a web page with shell commands or shell services and no screen
     App. `onekvm-ext pack` builds one package for every machine; there is
     no `onekvm-distro`, container or long build. Write the page as Vue
     single-file components (`--vite`) when it has several views or the user
     asks for Vue files or Vite; otherwise keep the plain `web/page.js`.
   - *Full*: native programs (C, C++, Rust, Go), a screen App or a runtime
     image. These are built with `onekvm-distro` for the device's machine.

   Show the plan at the user's level, as in the example under *Talking to
   the user*. Ask whether
   to build it, offering "Build it" and "Change the plan"; the user types
   the changes with the second answer.
   Update the plan until the user agrees. Switch to the full path later if
   the feature turns out to need it, and tell the user.
5. **Host.** Check Python 3.10+, Git, GNU Make and GnuPG. With `--vite`
   also check Node.js 20 or 22+ and npm. Only device testing needs an SSH
   client. For a full build, clone `https://github.com/onekvm/onekvm-distro.git` next to
   `onekvm-extension-devkit`, check the requirements in
   `onekvm-extension-devkit/docs/en/environment.md` (Linux x86_64, GnuPG,
   OpenSSL, `flock`, Docker or Podman, well over 100 GB free disk), run
   `bash tools/setup_env.sh --machine <machine>` in `onekvm-distro` and check
   `make config show`.
6. **Create.** Use the ID and the English, Simplified Chinese and
   Traditional Chinese names from the plan, then follow the
   `onekvm-extension-create` skill:

   ```sh
   onekvm-extension-devkit/tools/onekvm-ext new onekvm-extension-<id> \
     --name "<Name>" --name-zh <简体> --name-zh-tw <繁體> [--vite] [--screen-app] [--backend c]
   ```

   With direct access, link the devkit skills as in the README section
   *Agent skills* and commit. Use the `check` command printed by `new`
   and look for `ready to build`. Only the full path needs `register`.
7. **Build** the generated extension unchanged. Light:
   use the printed `pack` command. It prints the IPK path. Keep the
   matching `.asc` signature next to the IPK.
   Full: follow the `onekvm-extension-environment` skill. The first build of
   a machine takes hours: keep waiting on it or poll until it ends, and never
   start a second build to get around the lock. For authorized device
   tests only, follow the `onekvm-extension-debug` skill: `onekvm-ext deploy` (it checks the
   signature on the device), `status`, `invoke` and `logs`.
8. **Feature.** Replace the generated counter with the plan, using
   `onekvm-extension-create` and, for the screen App,
   `onekvm-extension-screen`. Repeat checks, builds and local tests. Deploy
   and run device tests only with permission.
9. **Limits.** The generated `resource_limits` are generous development
   limits. Run `onekvm-ext usage root@<device IP> <id> --for 120` and use
   every part of the extension while it runs, set the suggested limits,
   deploy and measure again (see `onekvm-extension-debug`). Tell the user the
   limits you chose.
10. **Hand over.** Give the plugin name, paths, changes from the plan and
    commands for the next build. Separate what you ran, what the user
    confirmed and what remains unverified. A local package does not confirm
    installation or UI behavior. If installed, say where to open it under
    **Plugins** or on the device screen.
11. **After granting SSH access.** End with a clearly marked warning at the user's
    level: this computer can now log in to the device with full control (as
    root, over SSH); at the `simple` level, compare it to a spare key to the
    house. When the user is done, they
    should first run `onekvm-extension-devkit/tools/onekvm-ext untrust
    root@<device IP>` to remove the signing key, then remove the SSH key
    under **Advanced settings → Services → SSH settings → Allowed SSH public
    keys**, and, if they no longer need SSH, stop it and turn off **Start at
    boot** under **Advanced settings → Services**. Do not remove the keys or
    stop SSH yourself unless the user asks.
