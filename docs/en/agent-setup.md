# Workspace setup for coding agents

This file is for a coding agent that a user asked to set up a OneKVM
extension workspace and create their first extension. People can follow
[the README](../../README.md) instead.

Paths below are relative to the workspace: the directory that contains this
`onekvm-extension-devkit` checkout. Read the skills in
`onekvm-extension-devkit/skills/*/SKILL.md` when a step names them; they hold
the details and the error tables.

## Talking to the user

Talk to the user in their language, at the level of explanation they choose
in step 1. `onekvm-extension-devkit/tools/onekvm-ext explain` prints that
level and how to explain at it; follow it in every message: questions, the
plan, errors and the hand-over.

| Level | For | The same point at that level |
| --- | --- | --- |
| `simple` | People who do not program; explained like to a five-year-old (ELI5) | "The extension may connect to other computers on your network." |
| `medium` | People who program but do not know OneKVM or Linux | "It needs the `network` permission, which lets it connect to other computers." |
| `technical` | Developers | "Permissions: `network`." |

The user can change the level at any time; save the new one with
`onekvm-ext explain <level>`.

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

Ask the user only three things up front: how to explain things, what to
build, and access to the device. Find out everything else yourself: look at the device, choose the
names and the build path, and write them into a plan. Show the plan and let
the user agree to it before you write code.

Ask what to build as a plain question and let the user type the answer.
Ask everything else with your question tool (`AskUserQuestion` in Claude
Code, or your agent's equivalent) and offer answers to pick from; if your
question tool takes no options, list them in the question text. Ask again
only when you cannot go on without the user: host software is missing, you
need `sudo`, or the feature is unclear.

Never flash images, change partitions or reboot the device.

## Steps

1. **How to explain, and what to build.** Run
   `onekvm-extension-devkit/tools/onekvm-ext explain`. If the user has not
   chosen a level yet, ask "How should I explain things to you?" with your
   question tool, offering "Simply, without technical words", "With some
   technical words" and "Technically, as to a developer", and save the
   answer with `onekvm-ext explain simple`, `medium` or `technical`. Then ask
   "What should the extension do?" in plain text, without options, and wait
   for the answer.
2. **Access.** Find the user's SSH public key (`~/.ssh/id_ed25519.pub` or
   another `*.pub`; if there is none, create an ed25519 key). Show it and
   ask one question for the device IP address and permission to install
   test builds on that device. Tell the user to add the key in the device
   web UI under **Advanced settings → Services → SSH settings → Allowed SSH
   public keys** first. Offer "Key added" and "Help me add the key"; the user
   types the IP address with their answer.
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
   programs it calls (check them with `ssh root@<device IP> 'command -v …'`),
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
5. **Host.** Light: check Python 3.10+, Git, GNU Make, GnuPG and an SSH
   client; with `--vite` also Node.js 20 or 22+ and pnpm. Full: also clone `https://github.com/onekvm/onekvm-distro.git` next to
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

   Link the devkit skills into both `.claude/skills/` and `.agents/skills/`
   of the new repository and exclude the links from Git, as in the README
   section *Agent skills*. Commit, then run `onekvm-ext check` on it;
   on the full path also `onekvm-ext register`.
7. **Build and install** the generated extension unchanged. Light:
   `ipk=$(onekvm-extension-devkit/tools/onekvm-ext pack onekvm-extension-<id>)`.
   Full: follow the `onekvm-extension-environment` skill. The first build of
   a machine takes hours: keep waiting on it or poll until it ends, and never
   start a second build to get around the lock. Then follow the
   `onekvm-extension-debug` skill: `onekvm-ext deploy` (it checks the
   signature on the device), `status`, `invoke` and `logs`.
8. **Feature.** Replace the generated counter with the plan, using
   `onekvm-extension-create` and, for the screen App,
   `onekvm-extension-screen`. Repeat check, build and deploy until every
   test in the plan passes.
9. **Limits.** The generated `resource_limits` are generous development
   limits. Run `onekvm-ext usage root@<device IP> <id> --for 120` and use
   every part of the extension while it runs, set the suggested limits,
   deploy and measure again (see `onekvm-extension-debug`). Tell the user the
   limits you chose.
10. **Hand over.** Tell the user the names you chose, what differs from the
    plan and why, which tests passed, where to open the extension (under
    **Plugins** in the web UI, and in the App list on the device screen), and
    the build and deploy commands for their next change.
11. **Security warning.** End with a clearly marked warning at the user's
    level: this computer can now log in to the device with full control (as
    root, over SSH); at the `simple` level, compare it to a spare key to the
    house. When the user is done, they
    should first run `onekvm-extension-devkit/tools/onekvm-ext untrust
    root@<device IP>` to remove the signing key, then remove the SSH key
    under **Advanced settings → Services → SSH settings → Allowed SSH public
    keys**, and, if they no longer need SSH, stop it and turn off **Start at
    boot** under **Advanced settings → Services**. Do not remove the keys or
    stop SSH yourself unless the user asks.
