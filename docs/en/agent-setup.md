# Workspace setup for coding agents

## Check the mode before starting

Identify the app and active mode from the session before asking questions
or running commands. A model name alone cannot identify the app. For
example, a Claude model in Copilot uses Copilot's controls. Respond in the
user's language with **only the relevant suggestion**. Never return a list
of clients, walk the user through manual setup or ask for credentials.

**Ordinary web chat.** Say in one sentence that this environment cannot
handle the task and the user needs a coding agent. Name one suitable tool
and stop. Examples include ChatGPT → Codex CLI, Claude → Claude Code,
Gemini → [Antigravity CLI](https://antigravity.google/docs/getting-started/?tab=cli),
Grok → [Grok Build](https://docs.grok.com/build/agents-window/agent/overview),
Qwen → [Qwen Code](https://qwenlm.github.io/qwen-code-docs/en/users/overview/)
and Kimi → [Kimi Code CLI](https://moonshotai.github.io/kimi-cli/en/).

**Chat, read-only or planning modes in a desktop app, editor or terminal.**
Tell the user how to switch modes in their current app, open the local
project folder and resend the prompt. Then stop. For example, “In Cline,
switch from Plan to Act, open your project folder and resend this prompt.”

| Current app | Mode or control |
| --- | --- |
| [Claude Desktop](https://code.claude.com/docs/en/desktop-quickstart) | **Code** in the sidebar |
| [ChatGPT desktop](https://learn.chatgpt.com/docs/quickstart) | **Codex** in the product selector |
| [Cursor](https://cursor.com/docs/agent/modes) or [Grok Build](https://docs.grok.com/build/agents-window/agent/plan-mode) | **Agent** in the mode picker |
| [VS Code with GitHub Copilot](https://code.visualstudio.com/docs/agents/run/agent-harnesses) | **Agent** in the agent picker |
| [Gemini Code Assist](https://docs.cloud.google.com/gemini/docs/codeassist/use-agentic-chat-pair-programmer) | **Agent** toggle in VS Code or **Agent** tab in IntelliJ |
| [JetBrains AI Chat](https://www.jetbrains.com/help/ai-assistant/ai-chat.html) | Choose an available coding agent under **Agents** |
| [TRAE](https://docs.trae.ai/ide/get-started-with-the-agent-window) | **Agent** window |
| [Devin Local](https://docs.devin.ai/desktop/devin-local/modes) or [Windsurf Cascade](https://docs.devin.ai/desktop/cascade) where available | **Code** |
| [Cline](https://docs.cline.bot/core-workflows/plan-and-act) | **Act** |
| [OpenCode](https://opencode.ai/docs/agents/) | **Build** |
| [Zed](https://zed.dev/docs/ai/agent-profiles) | **Write** profile in the Agent Panel |

Use the controls available in the installed version, including for other
apps. If the client or switch is unknown, recommend a coding agent with
project access and stop without guessing menu names.

**Coding mode.** Check that you can read and write files and run commands
in the user's project folder. GitHub access or a separate sandbox is
insufficient. If access is missing, state only what is missing and stop.
Normal per-command approval prompts are fine. Continue below when ready.

Paths below are relative to the workspace: the directory that contains this
`onekvm-extension-devkit` checkout. Read the skills in
`onekvm-extension-devkit/skills/*/SKILL.md` when a step names them; they hold
the details and the error tables.

## Talking to the user

Use the user's language and the explanation level from step 1 for
questions, the plan, errors and the hand-over.

| Level | For | The same point at that level |
| --- | --- | --- |
| `simple` | People who do not program; explained like to a five-year-old (ELI5) | "The extension may connect to other computers on your network." |
| `medium` | People who program but do not know OneKVM or Linux | "It needs the `network` permission, which lets it connect to other computers." |
| `technical` | Developers | "Permissions: `network`." |

The user can change the level at any time. Save the new one with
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

Use answers already given. Choose names and a build path, then agree on
the plan with the user before writing code. **Device access is optional.**
Offer local checks or testing on a specific device. Unless the user
authorizes device testing, skip steps 2, 3, 9 and 11 and
all device commands, including those in the skills. Ask for the model only
if it affects the plan or build.

Use a question tool if available, or list choices in chat. Ask for help
when a requirement is unclear, software is missing or you need `sudo`.

Never flash images, change partitions or reboot the device.

## Steps

1. **How to explain, and what to build.** Run
   `onekvm-extension-devkit/tools/onekvm-ext explain` to check the saved
   preference. If unknown, offer "Simply, without technical words", "With
   some technical words" and "Technically, as to a developer". Save the
   choice with `onekvm-ext explain <level>`. If the goal is unclear, ask
   "What should the extension do?" without options and wait for the answer.
2. **Optional device testing.** Confirm the target and permission to install
   test builds before connecting. Explain that adding an SSH key grants
   root access. Use a public key on the user's computer
   (`~/.ssh/id_ed25519.pub` or another `*.pub`). If needed, help them create
   one. Have them copy the public key directly into **Advanced settings →
   Services → SSH settings → Allowed SSH public keys**.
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

   Link the devkit skills as in the README section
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
