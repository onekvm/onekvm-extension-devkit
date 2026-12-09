#include <json-c/json.h>

#include <csignal>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <sstream>
#include <string>
#include <string_view>
#include <utility>

#include <unistd.h>

namespace {

volatile std::sig_atomic_t running = 1;

void Stop(int) { running = 0; }

std::string ReadStream(std::istream &input) {
  std::ostringstream buffer;
  buffer << input.rdbuf();
  return buffer.str();
}

json_object *Parse(const std::string &text, std::string &error) {
  json_tokener *tokener = json_tokener_new();
  if (tokener == nullptr) {
    error = "allocate JSON parser";
    return nullptr;
  }
  json_object *value = json_tokener_parse_ex(tokener, text.data(), text.size());
  const json_tokener_error status = json_tokener_get_error(tokener);
  if (status != json_tokener_success || value == nullptr) {
    error = json_tokener_error_desc(status);
    if (value != nullptr)
      json_object_put(value);
    value = nullptr;
  }
  json_tokener_free(tokener);
  return value;
}

json_object *Field(json_object *object, const char *name) {
  json_object *value = nullptr;
  return object != nullptr && json_object_object_get_ex(object, name, &value)
             ? value
             : nullptr;
}

std::string StringField(json_object *object, const char *name,
                        std::string fallback = {}) {
  json_object *value = Field(object, name);
  return value != nullptr && json_object_is_type(value, json_type_string)
             ? json_object_get_string(value)
             : std::move(fallback);
}

bool BoolField(json_object *object, const char *name, bool fallback) {
  json_object *value = Field(object, name);
  return value != nullptr && json_object_is_type(value, json_type_boolean)
             ? json_object_get_boolean(value)
             : fallback;
}

int IntField(json_object *object, const char *name, int fallback) {
  json_object *value = Field(object, name);
  return value != nullptr && json_object_is_type(value, json_type_int)
             ? json_object_get_int(value)
             : fallback;
}

json_object *RemoveAction() {
  json_object *action = json_object_new_object();
  json_object_object_add(action, "type", json_object_new_string("remove"));
  json_object_object_add(action, "name", json_object_new_string("worker"));
  return action;
}

json_object *RemoveAllAction() {
  json_object *action = json_object_new_object();
  json_object_object_add(action, "type", json_object_new_string("remove_all"));
  return action;
}

json_object *EnsureAction() {
  json_object *action = json_object_new_object();
  json_object_object_add(action, "type", json_object_new_string("ensure"));
  json_object_object_add(action, "name", json_object_new_string("worker"));
  json_object *command = json_object_new_array();
  json_object_array_add(command,
                        json_object_new_string("bin/onekvm-example-controller-service"));
  json_object_array_add(command, json_object_new_string("--run"));
  json_object_object_add(action, "command", command);
  json_object_object_add(action, "restart",
                         json_object_new_string("on-failure"));
  return action;
}

void PrintPlan(json_object *actions, json_object *response = nullptr) {
  json_object *plan = json_object_new_object();
  json_object_object_add(plan, "actions", actions);
  if (response != nullptr)
    json_object_object_add(plan, "response", response);
  std::cout << json_object_to_json_string_ext(plan, JSON_C_TO_STRING_PLAIN)
            << '\n';
  json_object_put(plan);
}

int Controller() {
  std::string error;
  const std::string input = ReadStream(std::cin);
  if (input.size() > (1U << 20)) {
    std::cerr << "controller event exceeds 1 MiB\n";
    return 1;
  }
  json_object *event = Parse(input, error);
  if (event == nullptr || !json_object_is_type(event, json_type_object)) {
    std::cerr << "invalid controller event: " << error << '\n';
    if (event != nullptr)
      json_object_put(event);
    return 1;
  }

  const std::string event_name = StringField(event, "event");
  const bool enabled = BoolField(event, "enabled", false);
  json_object *settings = Field(event, "settings");
  const bool service_enabled = BoolField(settings, "service_enabled", true);
  const std::string message = StringField(settings, "message", "Hello from OneKVM");
  json_object *actions = json_object_new_array();

  if (event_name == "invoke") {
    const std::string method = StringField(event, "method");
    if (method != "ping") {
      std::cerr << "unsupported method " << method << '\n';
      json_object_put(actions);
      json_object_put(event);
      return 1;
    }
    json_object *response = json_object_new_object();
    json_object_object_add(response, "ok", json_object_new_boolean(true));
    json_object_object_add(response, "message",
                           json_object_new_string(message.c_str()));
    json_object_object_add(response, "extension_id",
                           json_object_new_string(
                               StringField(event, "extension_id").c_str()));
    PrintPlan(actions, response);
    json_object_put(event);
    return 0;
  }

  if (event_name != "enable" && event_name != "disable" &&
      event_name != "config_changed" && event_name != "reconcile") {
    std::cerr << "unsupported controller event " << event_name << '\n';
    json_object_put(actions);
    json_object_put(event);
    return 1;
  }

  if (!enabled || !service_enabled || event_name == "disable") {
    json_object_array_add(actions, RemoveAllAction());
  } else {
    if (event_name == "config_changed")
      json_object_array_add(actions, RemoveAction());
    json_object_array_add(actions, EnsureAction());
  }
  PrintPlan(actions);
  json_object_put(event);
  return 0;
}

int Worker() {
  const char *directory = std::getenv("ONEKVM_EXTENSION_CONFIG");
  if (directory == nullptr || *directory == '\0') {
    std::cerr << "ONEKVM_EXTENSION_CONFIG is not set\n";
    return 1;
  }
  std::ifstream input(std::string(directory) + "/config.json");
  if (!input) {
    std::cerr << "cannot read runtime settings\n";
    return 1;
  }
  std::string error;
  json_object *settings = Parse(ReadStream(input), error);
  if (settings == nullptr || !json_object_is_type(settings, json_type_object)) {
    std::cerr << "invalid runtime settings: " << error << '\n';
    if (settings != nullptr)
      json_object_put(settings);
    return 1;
  }
  const std::string message = StringField(settings, "message", "Hello from OneKVM");
  const int interval = IntField(settings, "interval_seconds", 60);
  json_object_put(settings);
  if (interval < 5 || interval > 3600 || message.size() > 120) {
    std::cerr << "runtime settings are out of range\n";
    return 1;
  }

  std::signal(SIGINT, Stop);
  std::signal(SIGTERM, Stop);
  while (running != 0) {
    std::cout << message << std::endl;
    for (int second = 0; second < interval && running != 0; ++second)
      sleep(1);
  }
  return 0;
}

} // namespace

int main(int argc, char **argv) {
  if (argc == 2 && std::string_view(argv[1]) == "--health")
    return 0;
  if (argc == 2 && std::string_view(argv[1]) == "--controller")
    return Controller();
  if (argc == 2 && std::string_view(argv[1]) == "--run")
    return Worker();
  std::cerr << "usage: onekvm-example-controller-service "
               "[--health|--controller|--run]\n";
  return 2;
}
