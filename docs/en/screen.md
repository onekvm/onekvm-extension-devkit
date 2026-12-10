# Screen Apps

English | [简体中文](../zh/screen.md)

NanoKVM Pro Desk, NanoKVM Go and PicoKVM have a small screen, operated by
touch or a rotary knob depending on the model. An extension can add:

| Contribution point | What it is |
| --- | --- |
| `screen-display.app` | An App in the screen's App list (this guide) |
| `screen-display.widget` | A widget users place on the home screen |
| `screen-display.home` | A complete home screen |

Apps, executable widgets and homes are [PocketJS](https://github.com/onekvm/onekvm-screen-display)
bundles written in TSX with Vue Vapor. They run in a sandboxed JavaScript
runtime inside the screen service, never in the browser, and reach the device
only through the extension's own methods. Widgets and homes use the
[screen SDK](https://github.com/onekvm/onekvm-screen-display/blob/main/packages/screen-sdk/README.md);
the full contract is in the
[screen extension points](https://github.com/onekvm/onekvm-screen-display/blob/main/docs/extension-points.md).

Start from `onekvm-ext new <directory> --screen-app`, or look at
[`examples/hello/screen-app`](../../examples/hello/screen-app).

## Files

```text
screen-app/
├── Makefile          sets SCREEN_UI and includes $(SCREEN_UI)/screen-app.mk
└── src/
    ├── main.tsx      mounts App
    ├── App.tsx       the screen
    ├── messages.ts   English, Simplified and Traditional Chinese text
    ├── glyphs.txt    extra characters for text that is only known at run time
    └── logo.png      64×64 RGBA icon
```

The build writes `main.vue-vapor.js`, `main.vue-vapor.pak` (resources and
fonts) and `icon.bin` (the icon in the screen's ICO1 format). Do not commit
them: the recipe builds them. The extension's `install` target copies them
from `$(SCREEN_APP_DIR)` into `<prefix>/screen-app/`.

## Manifest

```json
"contributions": [{
  "point": "screen-display.app",
  "id": "main",
  "version": 1,
  "data": {
    "title": "Weather",
    "i18n": { "zh": "天气", "zh-TW": "天氣" },
    "icon": "icon.bin",
    "bundle": "screen-app",
    "controls": ["touch", "rotary"],
    "runtime": "pocketjs-vue-vapor",
    "bridge_version": 2,
    "required_features": ["rpc", "state-events"],
    "permissions": { "rpc": [{ "methods": ["status", "increment", "reset"] }] },
    "order": 60
  }
}]
```

| Field | Meaning |
| --- | --- |
| `id` | Local ID; the launcher uses `<extension id>/<id>` |
| `title`, `i18n` | Name in the App list. Every character must also appear in the App's source text (see below) |
| `icon` | `icon.bin` inside the bundle (generated from `src/logo.png`) |
| `bundle` | Directory below the extension root that holds the built files |
| `controls` | Input the App handles: `touch`, `rotary` |
| `bridge_version` | `2` for current Apps (request IDs on every call) |
| `required_features` | Host features the App needs: `rpc`, `configure`, `icons`, `launcher-fonts`, `state-events`, `qr-code`. A device without one does not register the App |
| `permissions.rpc` | Methods the App may call, and `"configure": true` if it may save settings |
| `order` | Position in the App list |

The App can only call methods listed in `permissions.rpc`, and only on its own
extension.

## Writing the App

`@onekvm/screen-ui` provides the shared look and the input handling. The
template uses its parts directly:

| Export | Use |
| --- | --- |
| `AppHeader` | Header with the Back button, icon and title |
| `StatusCard` | Main status, summary line, busy state and errors |
| `ActionBar` + `useActions` | Buttons that work by touch and by turning and pressing the knob |
| `useExtension(config)` | Calls the status method on entry and after each action, runs actions, exposes `state`, `busy` and `message` |
| `ExtensionApp` | The whole common service layout from a config object, when you do not need your own layout |
| `useRotary` | Raw knob events for other interactions |
| `screenSize()` | Logical screen size |
| `readLang()`, `useI18n()` | Current language and the shared messages |
| `COLOR`, `FONT`, `sizedFont` | Palette and fonts |

See the [screen-ui README](https://github.com/onekvm/onekvm-screen-display/blob/main/packages/screen-ui/README.md)
for the full list.

Rules that keep Apps consistent:

- Lay out for every screen: 320×172 (NanoKVM Pro Desk), 284×240 (NanoKVM Go)
  and 240×240 (PicoKVM); a rotated panel swaps width and height. Read
  `screenSize()` instead of using fixed numbers.
- Keep Back available at all times, also while an action runs. A right swipe
  returns to the App list and a long knob press returns to the home screen.
- Make every action reachable with the knob alone.
- Show text in English, Simplified Chinese and Traditional Chinese, and
  follow language changes while the App runs (`messages.ts` does this).

## Calling the backend

Call methods through `useExtension`: it sends bridge v2 requests with a
request ID, matches each reply to its request and runs one call at a time,
which the bridge requires. Each call has a 20 s limit on the screen side and
the method's own `timeout_seconds` on the host side. To save settings from the
App, add `"configure": true` to the `permissions.rpc` entry and `configure` to
`required_features`.

The screen does not poll. After the backend changes state that the App shows,
it tells the screen to read again:

```sh
busctl --system call org.onekvm.ScreenDisplay /org/onekvm/ScreenDisplay \
  org.onekvm.ScreenDisplay Refresh
```

Call it after the new state is saved, and ignore failures (a device without a
screen has no such service). Declare `state-events` in `required_features`
when the App depends on these updates. Settings changes, enabling, disabling
and service restarts refresh the App automatically.

## Text and fonts

The bundle contains only the glyphs the build can see:

- Characters in string literals of the App source are included. Keep the App
  title in all three languages in the source (the template's `messages.ts`)
  exactly as in the manifest's `title` and `i18n`; the App list draws the
  title with these glyphs.
- Text that only arrives at run time (numbers from the backend, names, error
  text) needs its characters in `src/glyphs.txt`. The template lists
  `0123456789-`.
- Missing characters appear as `?` or empty boxes.

## Limits

| Resource | Limit |
| --- | --- |
| JavaScript heap | 32 MiB |
| Stack | 1 MiB |
| Start-up | 3 s boot budget |
| Frame | 250 ms frame budget |
| Failures | 3 failures in 30 s block that App version for 30 s |

A failing App returns to the App list; the screen service keeps running.

## Building

The recipe inherits `onekvm-screen-app`. It compiles `screen-app/` before
`do_compile` and passes the output directory to your Makefile as
`SCREEN_APP_DIR`. The App does not depend on the CPU architecture, so it is
built the same way for every machine. When the App is not in
`${S}/screen-app`, set `ONEKVM_EXTENSION_SOURCE` or
`ONEKVM_SCREEN_APP_SOURCE` in the recipe.

Build the App through the recipe. `screen-app.mk` in
[`onekvm-screen-display`](https://github.com/onekvm/onekvm-screen-display/blob/main/packages/screen-ui/screen-app.mk)
lists the variables (`SCREEN_UI`, `POCKETJS`, `BUN`, `FONT_REG`, `FONT_BOLD`,
`OUT_DIR`) if you want to run the compiler yourself.

## Debugging

| Tool | Use |
| --- | --- |
| `tools/onekvm-ext screen <dest>` | Registration errors (`app_registration_errors`), App faults (`app_errors`) and discovery errors (`catalog_errors`) |
| Web UI **Screen display → Remote display** | The real screen in the browser, with touch and knob input |
| Web UI **Screen display → Developer** | Component tree, element highlight, console and errors, JavaScript evaluation, pause and single-frame step for a running App, widget or home |
| `tools/onekvm-ext logs <dest> <id>` | Backend output, including the methods the App called |

After installing a new build, go back to the App list and open the App again
to start the new version. Developer mode turns itself off when you leave the
page. Values inside modules are only visible to evaluation if you assign them
to `globalThis`.

Common registration errors:

| Error mentions | Fix |
| --- | --- |
| icon | `icon.bin` is missing from the bundle or `src/logo.png` is not 64×64 |
| bundle | `main.vue-vapor.js` or `.pak` is not installed in the `bundle` directory |
| required feature / bridge version | The device's screen service is older than the App needs; remove the feature or update the device |
