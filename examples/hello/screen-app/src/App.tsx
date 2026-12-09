import { computed } from "vue";
import { View } from "@pocketjs/framework/vue-vapor/components";
import {
  ActionBar, AppHeader, COLOR, StatusCard, device, screenSize, useActions, useExtension, useI18n,
  type AppConfig,
} from "@onekvm/screen-ui";
import { useMessages } from "./messages";

// Methods must also be listed in the contribution's permissions.rpc.
const CONFIG: AppConfig = {
  extension: "example-hello",
  title: "Hello",
  icon: "src/logo.png",
  statusMethod: "status",
  kind: "network", // Only the shared ExtensionApp layout reads this.
  actions: [
    { method: "increment", title: "Add" },
    { method: "reset", title: "Reset" },
  ],
};

export default function App() {
  const text = useMessages();
  const common = useI18n(); // Shared messages such as "Failed. Try again."
  const screen = screenSize(); // For example 320×172 (Pro Desk), 284×240 (Go), 240×240 (PicoKVM)
  const counter = useExtension(CONFIG); // Reads "status" on entry and after each change
  const backIndex = CONFIG.actions.length;
  const back = () => device()?.set?.("launch", "launcher");
  const home = () => device()?.set?.("launch", "shell");
  // One selection for touch and the rotary knob; the header Back is the last item.
  const actions = useActions({
    count: () => CONFIG.actions.length + 1,
    initialSelection: 0,
    enabled: index => index === backIndex || !counter.busy.value,
    onAction: index => (index === backIndex ? back() : counter.action(index)),
    onBack: back,
    onHome: home,
  });
  const count = computed(() => {
    const value = counter.state.value.count;
    return typeof value === "number" ? String(value) : "-";
  });
  const items = () => [
    { id: "increment", label: text("increment"), disabled: counter.busy.value },
    { id: "reset", label: text("reset"), disabled: counter.busy.value },
  ];

  return (
    <View class="relative w-full h-full flex flex-col items-center" style={{ width: screen.w, height: screen.h, bgColor: COLOR.black }}>
      <AppHeader width={screen.w} title={text("title")} icon={CONFIG.icon}
        selected={actions.selected.value === backIndex} onBack={() => actions.press(backIndex)} />
      <StatusCard width={screen.w} height={Math.min(92, screen.h - 94)} busy={counter.busy.value} offline={false}
        status={count.value} summary={text("summary")}
        message={counter.message.value ? common(counter.message.value) : ""} />
      <View style={{ width: screen.w, height: 54 }}>
        <ActionBar width={screen.w} actions={items()} selected={actions.selected.value} onAction={actions.press} />
      </View>
    </View>
  );
}
