# Workspace setup for coding agents

This file is for a coding agent that a user asked to set up a OneKVM
extension workspace and create their first extension. People can follow
[the README](../README.md) instead.

Talk to the user in their language. Paths below are relative to the
workspace: the directory that contains this `onekvm-extension-devkit`
checkout. Read the skills in `onekvm-extension-devkit/skills/*/SKILL.md`
when a step names them; they hold the details and the error tables.

## Ask before you act

Stop and ask the user before you install host packages, use `sudo`, create
an SSH key, replace a directory that is not empty, or install anything on a
device. Never flash images, change partitions or reboot the device.

## Steps

1. **Workspace.** Clone `https://github.com/onekvm/onekvm-distro.git` next
   to `onekvm-extension-devkit` unless it is already there.
2. **Questions.** Ask the user:
   - which device model they use (README table → `ONEKVM_MACHINE`);
   - what the extension should do, its English name and optional Simplified
     and Traditional Chinese names;
   - whether it needs a screen App (Pro Desk, Go and PicoKVM have screens).
3. **Host.** Check the requirements in `onekvm-extension-devkit/docs/environment.md`
   (Linux x86_64, Git, GNU Make, Python 3.10+, GnuPG, OpenSSL, `flock`,
   Docker or Podman, well over 100 GB free disk). Report what is missing.
   Then run `bash tools/setup_env.sh --machine <machine>` in `onekvm-distro`
   and check `make config show`.
4. **Create.** Follow the `onekvm-extension-create` skill:

   ```sh
   onekvm-extension-devkit/tools/onekvm-ext new onekvm-extension-<id> \
     --name "<Name>" [--name-zh <简体>] [--name-zh-tw <繁體>] [--screen-app]
   ```

   Link the devkit skills into the new repository for the agent the user
   works with (`.claude/skills/` for Claude Code, `.agents/skills/` for
   Codex and most others) and exclude the links from Git, as in the README
   section *Coding agent skills*. Commit, then run `onekvm-ext check` and
   `onekvm-ext register` on it.
5. **Build.** Follow the `onekvm-extension-environment` skill and build the
   generated extension unchanged. The first build of a machine takes hours:
   keep waiting on it or poll until it ends, and never start a second build
   to get around the lock. Note the IPK path.
6. **Device.** Follow the `onekvm-extension-debug` skill. Ask for the device
   IP address. The user must add an SSH public key in the web UI under
   **Advanced settings → Services → SSH settings → Allowed SSH public
   keys**; show them which public key to paste. Check
   `ssh root@<device IP> onekvm-extension list`, then run
   `onekvm-ext deploy`, `status`, `invoke` and `logs`.
7. **Feature.** Replace the generated counter with what the user asked for,
   using `onekvm-extension-create` and, for the screen App,
   `onekvm-extension-screen`. Repeat check, build and deploy until it works.
8. **Hand over.** Tell the user where to open the extension (under
   **Plugins** in the web UI, and in the App list on the device screen) and
   give them the build and deploy commands for their next change.
