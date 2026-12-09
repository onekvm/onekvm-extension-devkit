import { shallowRef } from "vue";
import { onFrame } from "@pocketjs/framework/vue-vapor/lifecycle";
import { readLang, type Lang } from "@onekvm/screen-ui";

// The bundle only contains glyphs for text it can see at build time. Keep
// `title` identical to the screen-display.app title and i18n in manifest.json.in:
// the launcher draws that title with the glyphs packed into this bundle.
const MESSAGES = {
  en: { title: "__NAME__", summary: "Count", increment: "Add", reset: "Reset" },
  zh: { title: "__NAME_ZH__", summary: "计数", increment: "增加", reset: "清零" },
  zh_tw: { title: "__NAME_ZH_TW__", summary: "計數", increment: "增加", reset: "歸零" },
} satisfies Record<Lang, Record<string, string>>;

export type MessageKey = keyof typeof MESSAGES.en;

/** Translate with the host language and follow changes while the App runs. */
export function useMessages(): (key: MessageKey) => string {
  const lang = shallowRef<Lang>(readLang());
  onFrame(() => {
    const next = readLang();
    if (next !== lang.value) lang.value = next;
  });
  return key => MESSAGES[lang.value][key];
}
