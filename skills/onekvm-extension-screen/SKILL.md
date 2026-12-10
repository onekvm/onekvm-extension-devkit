---
name: onekvm-extension-screen
description: Build or fix a OneKVM device screen App (PocketJS, Vue Vapor TSX, @onekvm/screen-ui) contributed by an extension through screen-display.app - layout for 320x172, 284x240 and 240x240, touch and rotary input, backend calls, refresh notifications, fonts and glyphs, registration errors. Use for screen-app/ code and screen contributions in manifests.
---

# OneKVM screen App

Paths are relative to the devkit root (the checkout with `tools/onekvm-ext`).
The full guide is `docs/en/screen.md`; a working App is
`examples/hello/screen-app/`. Upstream contract:
https://github.com/onekvm/onekvm-screen-display/blob/main/docs/extension-points.md
and `packages/screen-ui/README.md` in the same repository.

Explain things to the user at the level they chose: run
`tools/onekvm-ext explain` once per session and follow what it prints. If
the user has not chosen yet, ask with the answers it lists and save the
answer with `tools/onekvm-ext explain <level>`.

## Shape

- `screen-app/Makefile` includes `$(SCREEN_UI)/screen-app.mk`;
  `src/main.tsx` mounts `App.tsx`; `src/messages.ts` holds en/zh/zh_tw text;
  `src/glyphs.txt` lists run-time characters; `src/logo.png` is 64×64 RGBA.
- The recipe inherits `onekvm-screen-app`; the Makefile installs
  `$(SCREEN_APP_DIR)/main.vue-vapor.js`, `main.vue-vapor.pak` and `icon.bin`
  into `<prefix>/screen-app/`. Never commit built files.
- Manifest contribution `screen-display.app` with `icon: "icon.bin"`,
  `bundle: "screen-app"`, `controls`, `runtime: "pocketjs-vue-vapor"`,
  `bridge_version: 2`, `required_features`, `permissions.rpc[].methods`,
  `order`. Add a new screen App with `tools/onekvm-ext new --screen-app` or
  copy from the example.

## Rules

- Use `@onekvm/screen-ui`: `AppHeader`, `StatusCard`, `ActionBar` +
  `useActions`, `useExtension(config)`, or `ExtensionApp` for the standard
  layout. Use `screenSize()`; support 320×172 (Pro Desk), 284×240 (Go),
  240×240 (PicoKVM) and rotated panels.
- Back stays available while busy; every action works with the knob alone;
  long knob press goes home (`device().set("launch", "shell")`), Back to the
  list (`"launcher"`).
- Call only methods listed in `permissions.rpc`, through `useExtension`
  (bridge v2, one call at a time, 20 s screen-side limit).
- The backend calls
  `busctl --system call org.onekvm.ScreenDisplay /org/onekvm/ScreenDisplay org.onekvm.ScreenDisplay Refresh || true`
  after saving state the App shows; require `state-events`. No polling.
- Fonts contain only characters visible at build time: keep the manifest
  `title`/`i18n` strings literally in the App source, and put characters of
  run-time text in `src/glyphs.txt`.
- Limits: 32 MiB heap, 1 MiB stack, 3 s boot, 250 ms frame budget; three
  failures in 30 s block that revision for 30 s.

## Check

1. `tools/onekvm-ext check <extension dir>` (titles present in sources, logo
   size, manifest).
2. Build and deploy (`onekvm-extension-environment`, `onekvm-extension-debug`).
3. `tools/onekvm-ext screen <dest>`: no `app_registration_errors`,
   `app_errors` or `catalog_errors` for the extension.
4. Web UI **Screen display → Remote display**: open the App, use touch and
   knob, switch languages, check both sizes if devices are available.
5. **Screen display → Developer** for tree, console, eval and frame stepping.
