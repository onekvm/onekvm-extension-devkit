#!/usr/bin/env python3
"""Validate a OneKVM extension manifest or manifest.json.in template."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
import sys
from pathlib import Path, PurePosixPath
from typing import Any
from urllib.parse import urlparse


ID = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}$")
VERSION = re.compile(r"^[0-9A-Za-z][0-9A-Za-z._+-]{0,63}$")
LOCALE = re.compile(r"^[a-z]{2,3}(?:[-_][A-Za-z0-9]{2,8})*$")
VARIANT = re.compile(r"^[a-z0-9][a-z0-9._-]{0,62}$")
METHOD = re.compile(r"^[a-z][a-z0-9_]{0,62}$")
ROUTE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,62}(?:/[a-z0-9][a-z0-9._-]{0,62})*$")
LUCIDE = re.compile(r"^[a-z][a-z0-9-]{0,62}$")
MODULE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,62}$")
LOCAL_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,62}")
POINT_ID = re.compile(rf"{LOCAL_ID.pattern}\.{LOCAL_ID.pattern}")
DIRECTORY_KIND = re.compile(r"[a-z][a-z0-9-]{0,31}")
SIZE = re.compile(r"^[1-9][0-9]*[KMG]$")
CPU = re.compile(r"^[1-9][0-9]{0,2}%$")
ARCHITECTURES = {"aarch64", "arm", "riscv64", "x86_64"}
SCREEN_POINTS = {"screen-display.app", "screen-display.home", "screen-display.widget"}
SCREEN_ICONS = {"settings.png", "stream.png", "stick.png", "power.png", "hdmi.png"}
SCREEN_FEATURES = {"rpc", "configure", "icons", "launcher-fonts", "state-events", "qr-code", "screen-surfaces-v1"}
# Package icons show at most about 28 px wide.
ICON_MAX_BYTES = 16 * 1024
ICON_MAX_PIXELS = 128

TOP_FIELDS = {
    "manifest_version", "id", "name", "version", "api_version",
    "architecture", "kind", "author", "homepage", "entrypoint",
    "kernel_modules", "permissions", "capabilities", "settings_schema",
    "secret_fields", "memory_budget", "resource_limits", "healthcheck",
    "page", "toolbar", "console", "toolbox", "lifecycle", "settings_reload", "settings_output", "i18n", "icon",
    "device_variants", "device_compatibility", "default_enabled", "stop_timeout_seconds", "shell", "socket_activation",
    "activation_conflicts", "services", "controller", "methods", "routes",
    "video", "auth_provider", "directories", "extension_points", "contributions", "runtime_image",
    "runtime_identity", "privileged_runtime",
}
REQUIRED_FIELDS = {
    "id", "version", "api_version", "architecture", "kind",
    "permissions", "capabilities", "settings_schema", "secret_fields",
    "i18n",
}
PERMISSIONS = {
    "storage-continuous-write",
    "storage-transaction-write",
    "network", "network-info", "network-admin", "opkg-admin", "container-admin", "host-root",
    "host-unrestricted", "device-crypto", "device-video", "npu", "npu-models", "device-kvm", "device-hid", "device-i2c",
    "device-fb", "gpio",
}
CAPABILITIES = {
    "crypto", "extensions.contributions", "system.status", "video.encoded", "video.mjpeg",
    "video.encode", "video.configure", "video.ocr", "video.webrtc", "video.edid.read",
    "video.edid.write", "audio.encoded", "camera.h264", "hid", "power", "auth",
}
SETTING_TYPES = ("string", "integer", "number", "boolean")
SETTING_FORMATS = ("", "password", "address", "network-address", "path")
SETTING_FIELDS = {
    "type", "title", "format", "default", "enum", "minimum", "maximum",
    "maxLength", "readOnly", "i18n", "enabled_when", "required_when",
}


def onekvm_extension_data_only(manifest):
    """A static contribution package has no device process to validate."""
    contributions = manifest.get("contributions")
    return (
        manifest.get("kind") == "service"
        and isinstance(contributions, list)
        and bool(contributions)
        and all(isinstance(item, dict) and not item.get("method") for item in contributions)
        and not any(manifest.get(field) for field in (
            "entrypoint", "permissions", "capabilities", "kernel_modules", "controller",
            "methods", "services", "lifecycle", "routes", "socket_activation", "settings_reload",
            "settings_output", "auth_provider", "video", "directories", "runtime_identity",
            "runtime_image", "healthcheck", "page", "toolbar", "shell", "console", "toolbox",
        ))
    )


def onekvm_extension_browser_only(manifest):
    """Only static UI contributions may omit device process limits and checks."""
    schema = manifest.get("settings_schema")
    properties = schema.get("properties") if isinstance(schema, dict) else None
    service = properties.get("service_enabled") if isinstance(properties, dict) else None
    return (
        manifest.get("kind") == "service"
        and isinstance(service, dict)
        and service.get("type") == "boolean"
        and service.get("default") is False
        and service.get("readOnly") is True
        and any(manifest.get(field) for field in ("page", "toolbar", "toolbox", "shell", "console"))
        and not any(manifest.get(field) for field in (
            "permissions", "capabilities", "kernel_modules", "controller", "methods",
            "services", "lifecycle", "routes", "socket_activation", "settings_reload", "settings_output",
            "auth_provider", "video", "directories",
        ))
    )


def icon_pixel_size(content: bytes) -> tuple[int, int] | None:
    """Pixel size from a PNG or WebP header."""
    if content[:8] == b"\x89PNG\r\n\x1a\n" and content[12:16] == b"IHDR" and len(content) >= 24:
        return int.from_bytes(content[16:20], "big"), int.from_bytes(content[20:24], "big")
    if content[:4] != b"RIFF" or content[8:12] != b"WEBP":
        return None
    chunk = content[12:16]
    if chunk == b"VP8 " and len(content) >= 30:
        return int.from_bytes(content[26:28], "little") & 0x3FFF, int.from_bytes(content[28:30], "little") & 0x3FFF
    if chunk == b"VP8L" and len(content) >= 25:
        bits = int.from_bytes(content[21:25], "little")
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if chunk == b"VP8X" and len(content) >= 30:
        return int.from_bytes(content[24:27], "little") + 1, int.from_bytes(content[27:30], "little") + 1
    return None


def icon_problem(path: Path) -> str:
    """Why a custom package icon breaks the size limits, or an empty string."""
    content = path.read_bytes()[: ICON_MAX_BYTES + 1]
    if not content:
        return "is empty"
    if len(content) > ICON_MAX_BYTES:
        return f"is larger than {ICON_MAX_BYTES // 1024} KiB"
    if path.suffix.lower() in {".png", ".webp"}:
        size = icon_pixel_size(content)
        if size is None:
            return "is not a readable PNG or WebP image"
        if not all(1 <= side <= ICON_MAX_PIXELS for side in size):
            return f"is {size[0]}x{size[1]} px; use at most {ICON_MAX_PIXELS}x{ICON_MAX_PIXELS} px"
    return ""


def toolbox_errors(value, payload_root=None):
    import re
    from pathlib import Path, PurePosixPath
    errors = []
    def error(message):
        errors.append("toolbox: " + message)
    def title(text):
        return isinstance(text, str) and bool(text.strip()) and len(text) <= 120 and not any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in text)
    def subtitle(text):
        return isinstance(text, str) and bool(text.strip()) and len(text) <= 160 and not any(ord(c) < 32 or 127 <= ord(c) <= 159 for c in text)
    def resource(path, suffixes):
        safe = (isinstance(path, str) and path.startswith("web/") and "\\" not in path
                and "\0" not in path and ".." not in PurePosixPath(path).parts
                and str(PurePosixPath(path)) == path and Path(path).suffix.lower() in suffixes and (suffixes != {".js"} or path.endswith(".js")))
        if not safe:
            error("invalid resource path")
        elif payload_root is not None:
            file = Path(payload_root) / path
            # Every path component must resolve without symlinks.
            if not file.is_file() or any((Path(payload_root) / Path(*PurePosixPath(path).parts[:n])).is_symlink() for n in range(1, len(PurePosixPath(path).parts) + 1)):
                error("resource must be a packaged regular file: " + path)
    if value is None:
        return errors
    if not isinstance(value, dict) or set(value) != {"items"} or not isinstance(value.get("items"), list) or len(value["items"]) > 16:
        error("expected items array with at most 16 entries")
        return errors
    seen = set()
    for item in value["items"]:
        required = {"id", "title", "presentation", "view"}
        if not isinstance(item, dict) or not required.issubset(item) or set(item) - (required | {"subtitle", "i18n", "icon", "order", "layout", "size"}):
            error("invalid item fields")
            continue
        id = item["id"]
        if not isinstance(id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,62}", id) or id in seen:
            error("invalid or duplicate item id")
        else:
            seen.add(id)
        if not title(item["title"]):
            error("title must contain 1 to 120 characters without controls")
        has_subtitle = "subtitle" in item
        if has_subtitle and not subtitle(item["subtitle"]):
            error("subtitle must contain 1 to 160 characters without controls")
        translations = item.get("i18n", {})
        if not isinstance(translations, dict) or len(translations) > 32:
            error("invalid translations")
        else:
            for locale, translation in translations.items():
                expected = {"title", "subtitle"} if has_subtitle else {"title"}
                if not isinstance(locale, str) or not re.fullmatch(r"[A-Za-z0-9_-]{1,35}", locale) or not isinstance(translation, dict) or set(translation) != expected or not title(translation["title"]) or (has_subtitle and not subtitle(translation["subtitle"])):
                    error("invalid translated title or subtitle")
        order = item.get("order", 0)
        if type(order) is not int or not -2147483648 <= order <= 2147483647:
            error("order must be a signed 32 bit integer")
        if item["presentation"] not in ("drawer", "window"):
            error("presentation must be drawer or window")
        if item.get("layout", "padded") not in ("padded", "edge-to-edge"):
            error("layout must be padded or edge-to-edge")
        if item.get("size") is not None:
            size = item["size"]
            if not isinstance(size, dict) or set(size) - {"width", "height"} or any(n is not None and (type(n) is not int or not 1 <= n <= 4096) for n in size.values()):
                error("size dimensions must be integers from 1 to 4096")
        view = item["view"]
        if not isinstance(view, dict) or set(view) != {"renderer", "entrypoint"} or view["renderer"] not in ("vue", "web-component"):
            error("view must contain renderer vue or web-component and entrypoint")
        else:
            resource(view["entrypoint"], {".js"})
        if item.get("icon") is not None:
            icon = item["icon"]
            if not isinstance(icon, dict):
                error("invalid icon")
            elif icon.get("source") == "lucide":
                if set(icon) != {"source", "name"} or not isinstance(icon.get("name"), str) or not re.fullmatch(r"[a-z][a-z0-9-]{0,62}", icon["name"]):
                    error("invalid Lucide icon")
            elif icon.get("source") == "custom" and set(icon) == {"source", "path"}:
                resource(icon["path"], {".svg", ".png", ".webp"})
            else:
                error("invalid icon fields")
    return errors


def console_errors(value, payload_root=None):
    from pathlib import Path, PurePosixPath
    if not isinstance(value, dict) or set(value) != {"entrypoint"}:
        return ["console must contain only entrypoint"]
    path = value["entrypoint"]
    if (not isinstance(path, str) or not path.startswith("web/") or not path.endswith(".js")
            or "\\" in path or "\0" in path or ".." in PurePosixPath(path).parts
            or str(PurePosixPath(path)) != path):
        return ["console.entrypoint must be safe JavaScript under web/"]
    if payload_root is not None:
        root = Path(payload_root)
        if not (root / path).is_file() or any(
                (root / Path(*PurePosixPath(path).parts[:n])).is_symlink()
                for n in range(1, len(PurePosixPath(path).parts) + 1)):
            return ["console.entrypoint must be a packaged regular file without symlinks"]
    return []


class Validator:
    def __init__(self, document: Any, payload_root: Path | None = None, arch_independent: bool = False):
        self.document = document
        self.payload_root = payload_root
        # Packages built for "all" machines: the host accepts a manifest without an architecture.
        self.arch_independent = arch_independent
        self.errors: list[str] = []
        self.layout_settings: set[str] | None = None

    def error(self, message: str) -> None:
        self.errors.append(message)

    def require_object(self, value: Any, label: str) -> dict[str, Any] | None:
        if not isinstance(value, dict):
            self.error(f"{label} must be an object")
            return None
        return value

    def unique_strings(self, value: Any, label: str, allowed: set[str] | None = None) -> list[str]:
        if not isinstance(value, list) or any(not isinstance(item, str) for item in value):
            self.error(f"{label} must be a string array")
            return []
        if len(value) != len(set(value)):
            self.error(f"{label} must not contain duplicates")
        if allowed is not None:
            for item in value:
                if item not in allowed:
                    self.error(f"{label} contains unsupported value {item!r}")
        return value

    def safe_path(self, value: Any, label: str) -> bool:
        if not isinstance(value, str) or not value or "\\" in value or "\0" in value:
            self.error(f"{label} must be a non-empty POSIX relative path")
            return False
        path = PurePosixPath(value)
        if path.is_absolute() or value in {".", ".."} or ".." in path.parts or str(path) != value:
            self.error(f"{label} must stay inside the extension root")
            return False
        return True

    def packaged_file(self, relative: Any, label: str, executable: bool = False) -> Path | None:
        if not self.safe_path(relative, label) or self.payload_root is None:
            return None
        path = self.payload_root / relative
        try:
            mode = path.stat().st_mode
            if (stat.S_ISREG(mode) and path.resolve().is_relative_to(self.payload_root.resolve())
                    and (not executable or mode & stat.S_IXUSR)):
                return path
        except (OSError, RuntimeError):
            pass
        if executable:
            self.error(f"{label}: payload executable {relative!r} is missing or not executable")
        else:
            self.error(f"{label}: payload file {relative!r} is missing or escapes the payload")
        return None

    def web_entrypoint(self, value: Any, label: str) -> None:
        if not isinstance(value, str) or not value.startswith("web/") or not value.endswith(".js"):
            self.error(f"{label} must be JavaScript under web/")
            return
        self.packaged_file(value, label)

    def translations(self, value: Any, label: str, text_only: bool = False, fallback: str = "") -> None:
        if not isinstance(value, dict) or not value or "default" not in value:
            self.error(f"{label} must contain default")
            return
        for locale, translation in value.items():
            if locale != "default" and not LOCALE.fullmatch(locale):
                self.error(f"{label} has invalid locale {locale!r}")
            if text_only:
                if not isinstance(translation, str) or not translation.strip() or len(translation) > 80:
                    self.error(f"{label}.{locale} must contain 1 to 80 characters")
                continue
            if not isinstance(translation, dict) or set(translation) != {"name", "description"}:
                self.error(f"{label}.{locale} must contain exactly name and description")
                continue
            name, description = translation["name"], translation["description"]
            if not isinstance(name, str) or not name.strip() or len(name) > 80:
                self.error(f"{label}.{locale}.name must contain 1 to 80 characters")
            if not isinstance(description, str) or not description.strip() or len(description) > 280:
                self.error(f"{label}.{locale}.description must contain 1 to 280 characters")
        if text_only and value.get("default") != fallback:
            self.error(f"{label}.default must exactly match title")

    def icon(self, value: Any, label: str) -> None:
        if value is None:
            return
        icon = self.require_object(value, label)
        if icon is None:
            return
        if icon.get("source") == "lucide":
            if set(icon) != {"source", "name"} or not isinstance(icon.get("name"), str) or not LUCIDE.fullmatch(icon["name"]):
                self.error(f"{label} Lucide icon requires only a kebab-case name")
        elif icon.get("source") == "custom":
            path = icon.get("path")
            if set(icon) != {"source", "path"} or not self.safe_path(path, f"{label}.path") or not str(path).startswith("web/") or Path(str(path)).suffix.lower() not in {".svg", ".png", ".webp"}:
                self.error(f"{label} custom icon must be an SVG, PNG, or WebP below web/")
            elif self.payload_root is not None and not (self.payload_root / str(path)).is_file():
                self.error(f"{label} file {path!r} is not present in the payload")
            elif self.payload_root is not None:
                problem = icon_problem(self.payload_root / str(path))
                if problem:
                    self.error(f"{label} file {path!r} {problem}")
        else:
            self.error(f"{label}.source must be lucide or custom")

    def value_matches(self, value: Any, prop: dict[str, Any]) -> bool:
        kind = prop.get("type")
        if kind == "string":
            valid = isinstance(value, str)
            if valid and type(prop.get("maxLength")) is int:
                valid = len(value.encode("utf-8")) <= prop["maxLength"]
        elif kind == "boolean":
            valid = isinstance(value, bool)
        elif kind == "integer":
            valid = isinstance(value, int) and not isinstance(value, bool)
        elif kind == "number":
            valid = isinstance(value, (int, float)) and not isinstance(value, bool)
        else:
            return False
        if valid and isinstance(value, (int, float)) and not isinstance(value, bool):
            minimum, maximum = prop.get("minimum"), prop.get("maximum")
            valid = ((type(minimum) not in (int, float) or minimum <= value)
                     and (type(maximum) not in (int, float) or value <= maximum))
        return valid

    def settings(self, value: Any, secrets: Any) -> None:
        schema = self.require_object(value, "settings_schema")
        if schema is None:
            return
        if set(schema) - {"type", "additionalProperties", "required", "properties"}:
            self.error("settings_schema contains unsupported fields")
        if schema.get("type") != "object" or schema.get("additionalProperties") is not False:
            self.error("settings_schema must use type=object and additionalProperties=false")
        properties = schema.get("properties")
        if not isinstance(properties, dict):
            self.error("settings_schema.properties must be an object")
            properties = {}
        for name, raw_prop in properties.items():
            if not isinstance(name, str) or not METHOD.fullmatch(name):
                self.error(f"invalid setting name {name!r}")
                continue
            prop = self.require_object(raw_prop, f"setting {name}")
            if prop is None:
                continue
            unknown = set(prop) - SETTING_FIELDS
            if unknown:
                self.error(f"setting {name} contains unsupported fields: {', '.join(sorted(unknown))}")
            if prop.get("type") not in SETTING_TYPES:
                self.error(f"setting {name} has unsupported type")
            title = prop.get("title")
            if not isinstance(title, str) or not title.strip() or len(title) > 80:
                self.error(f"setting {name}.title must contain 1 to 80 characters")
            if "i18n" in prop and isinstance(title, str):
                self.translations(prop["i18n"], f"setting {name}.i18n", True, title)
            if prop.get("format", "") not in SETTING_FORMATS:
                self.error(f"setting {name} has unsupported format")
            if "readOnly" in prop and not isinstance(prop["readOnly"], bool):
                self.error(f"setting {name}.readOnly must be boolean")
            for bound in ("minimum", "maximum"):
                if bound in prop and (not isinstance(prop[bound], (int, float)) or isinstance(prop[bound], bool)):
                    self.error(f"setting {name}.{bound} must be numeric")
            if isinstance(prop.get("minimum"), (int, float)) and isinstance(prop.get("maximum"), (int, float)) and prop["minimum"] > prop["maximum"]:
                self.error(f"setting {name} minimum exceeds maximum")
            if "maxLength" in prop and (not isinstance(prop["maxLength"], int) or isinstance(prop["maxLength"], bool) or not 1 <= prop["maxLength"] <= 4096):
                self.error(f"setting {name}.maxLength must be from 1 to 4096")
            if "default" in prop and not self.value_matches(prop["default"], prop):
                self.error(f"setting {name} default has the wrong type or range")
            if "enum" in prop:
                choices = prop["enum"]
                if not isinstance(choices, list) or not choices:
                    self.error(f"setting {name}.enum must be a non-empty array")
                else:
                    if any(not self.value_matches(choice, prop) for choice in choices):
                        self.error(f"setting {name}.enum contains an invalid value")
                    keys = [json.dumps(choice, sort_keys=True) for choice in choices]
                    if len(keys) != len(set(keys)):
                        self.error(f"setting {name}.enum contains duplicates")
                    if "default" in prop and prop["default"] not in choices:
                        self.error(f"setting {name} default is not in enum")
        for name, raw_prop in properties.items():
            if not isinstance(raw_prop, dict):
                continue
            for condition_name in ("enabled_when", "required_when"):
                condition = raw_prop.get(condition_name)
                if condition is None:
                    continue
                if not isinstance(condition, dict) or set(condition) != {"field", "equals"}:
                    self.error(f"setting {name}.{condition_name} must contain field and equals")
                    continue
                source = condition.get("field")
                if not isinstance(source, str) or source == name or source not in properties:
                    self.error(f"setting {name}.{condition_name} references an invalid field")
                elif isinstance(properties[source], dict) and not self.value_matches(condition.get("equals"), properties[source]):
                    self.error(f"setting {name}.{condition_name}.equals is invalid for {source}")
        required = self.unique_strings(schema.get("required", []), "settings_schema.required")
        for name in required:
            if name not in properties:
                self.error(f"required setting {name!r} is not declared")
            elif not isinstance(properties[name], dict) or "default" not in properties[name]:
                self.error(f"required setting {name!r} must define a default")
        secret_fields = self.unique_strings(secrets, "secret_fields")
        for pointer in secret_fields:
            name = pointer[1:] if pointer.startswith("/") else ""
            prop = properties.get(name)
            if pointer != f"/{name}" or not isinstance(prop, dict) or prop.get("type") != "string" or prop.get("format") != "password":
                self.error(f"invalid secret field {pointer!r}")

    def validate(self) -> list[str]:
        doc = self.require_object(self.document, "manifest")
        if doc is None:
            return self.errors
        try:
            json.dumps(doc, ensure_ascii=False, allow_nan=False).encode("utf-8")
        except (TypeError, ValueError) as error:
            self.error(f"manifest is not valid UTF-8 JSON: {error}")
            return self.errors
        api = doc.get("api_version")
        if type(api) is not int or api not in (1, 2):
            self.error("api_version must be 1 or 2")
        legacy = type(api) is int and api == 1
        unknown = set() if legacy else set(doc) - TOP_FIELDS
        if unknown:
            self.error(f"unknown top-level fields: {', '.join(sorted(unknown))}")
        required = {"id", "version", "api_version", "architecture", "permissions"} if legacy else REQUIRED_FIELDS
        if self.arch_independent:
            required = required - {"architecture"}
        missing = required - set(doc)
        if missing:
            self.error(f"missing required fields: {', '.join(sorted(missing))}")
        version = doc.get("manifest_version", 0)
        if type(version) is not int or version not in (0, 1, 2):
            self.error("manifest_version must be 0, 1, or 2")
        if not isinstance(doc.get("id"), str) or not ID.fullmatch(doc["id"]):
            self.error("id has an invalid format")
        for field in ("name", "description"):
            if field in doc and not isinstance(doc[field], str):
                self.error(f"{field} must be a string")
        services = doc.get("services")
        methods = doc.get("methods", [])
        command_methods = methods.values() if isinstance(methods, dict) else (
            methods if isinstance(methods, list) else [])
        has_commands = any(isinstance(method, dict) and method.get("command") for method in command_methods)
        if doc.get("privileged_runtime") is not None and (
                doc.get("id") != "samba" or doc["privileged_runtime"] != "onekvm-samba-runtime"
                or doc.get("runtime_identity") != "dedicated" or not has_commands
                or not isinstance(services, list)
                or not any(isinstance(service, dict) and service.get("unit") == "onekvm-samba-manager.service"
                           for service in services)):
            self.error("unsupported privileged runtime declaration")
        if "runtime_identity" in doc:
            permissions = doc.get("permissions")
            external_units = isinstance(services, list) and any(
                isinstance(service, dict) and service.get("unit") for service in services)
            command_frontend = not doc.get("entrypoint") and not doc.get("controller") and has_commands
            if (doc["runtime_identity"] != "dedicated" or doc.get("api_version") != 2
                    or doc.get("kind") == "environment"
                    or isinstance(permissions, list) and any(
                        permission in ("host-root", "host-unrestricted", "container-admin")
                        for permission in permissions)
                    or (external_units and not command_frontend)):
                self.error("runtime_identity requires an unprivileged API v2 entrypoint, controller or command helper")
        if "runtime_image" in doc:
            image = doc["runtime_image"]
            path = f"runtime/{doc.get('id')}.raw"
            if (api != 2 or not isinstance(image, dict) or set(image) != {"path", "sha256"}
                    or image["path"] != path or not isinstance(image["sha256"], str)
                    or not re.fullmatch(r"[0-9a-f]{64}", image["sha256"])):
                self.error("runtime_image must declare runtime/<id>.raw and its lowercase SHA-256")
            elif raw := self.packaged_file(path, "runtime_image.path"):
                try:
                    sha256 = hashlib.sha256()
                    with raw.open("rb") as stream:
                        for block in iter(lambda: stream.read(1 << 20), b""):
                            sha256.update(block)
                    digest = sha256.hexdigest()
                    if digest != image["sha256"]:
                        self.error("runtime_image SHA-256 does not match the packaged file")
                except OSError as error:
                    self.error(f"cannot verify runtime_image: {error}")
        if not isinstance(doc.get("version"), str) or not VERSION.fullmatch(doc["version"]):
            self.error("version has an invalid format")
        if self.arch_independent:
            if doc.get("architecture", "") != "":
                self.error("an architecture-independent package must not set architecture")
            if "runtime_image" in doc:
                self.error("runtime_image requires an architecture")
        elif doc.get("architecture") not in tuple(ARCHITECTURES):
            self.error("architecture must identify a OneKVM target (aarch64, arm, riscv64, or x86_64)")
        if legacy and not isinstance(doc.get("kind", ""), str):
            self.error("kind must be a string")
        elif not legacy and doc.get("kind") not in ("service", "protocol", "network", "cloud-provider", "environment"):
            self.error("kind must be service, protocol, network, cloud-provider, or environment")
        if "author" in doc:
            author = doc["author"]
            if not isinstance(author, str) or not author or author.strip() != author or len(author.encode("utf-8")) > 120:
                self.error("author must contain 1 to 120 trimmed UTF-8 bytes")
        if "homepage" in doc:
            homepage = doc["homepage"]
            try:
                valid_homepage = isinstance(homepage, str) and bool(
                    re.match(r"https?://[^/@?#]+(?:[/#?]|$)", homepage)
                    and urlparse(homepage).netloc and urlparse(homepage).username is None)
            except ValueError:
                valid_homepage = False
            if not valid_homepage:
                self.error("homepage must be an HTTP(S) URL without credentials")
        if not legacy or "i18n" in doc:
            self.translations(doc.get("i18n"), "i18n")
        data_only = onekvm_extension_data_only(doc)
        if not isinstance(doc.get("entrypoint", ""), str):
            self.error("entrypoint must be a relative path string")
        elif doc.get("entrypoint"):
            self.packaged_file(doc["entrypoint"], "entrypoint", executable=True)
        if doc.get("kind") == "environment" and any(doc.get(field) for field in (
                "entrypoint", "controller", "socket_activation", "services", "default_enabled")):
            self.error("environment packages cannot declare a resident service or default_enabled")

        modules = self.unique_strings(doc.get("kernel_modules", []), "kernel_modules")
        if len(modules) > 16 or any(not MODULE.fullmatch(item) for item in modules):
            self.error("kernel_modules must contain at most 16 valid module names")
        permissions = self.unique_strings(doc.get("permissions"), "permissions", PERMISSIONS)
        storage_permissions = {"storage-continuous-write", "storage-transaction-write"}.intersection(permissions)
        if len(storage_permissions) != int(version == 2) or (storage_permissions and doc.get("api_version") != 2):
            self.error("manifest_version 2 and api_version 2 require exactly one storage write permission")
        if "settings_output" in doc and (
                doc["settings_output"] != "runtime" or "storage-transaction-write" not in permissions):
            self.error("settings_output must be runtime and requires storage-transaction-write")
        capabilities = self.unique_strings(doc.get("capabilities", [] if legacy else None), "capabilities", None if legacy else CAPABILITIES)
        if not legacy and doc.get("kind") == "protocol":
            if modules:
                self.error("protocol extensions cannot require kernel modules")
            if "network" not in permissions:
                self.error("protocol extensions require network permission")
            if any((item.startswith("device-") and item != "device-crypto") or item in {"gpio", "network-admin", "opkg-admin", "container-admin", "host-root", "host-unrestricted"} for item in permissions):
                self.error("protocol extensions may only use the native crypto backend device permission and cannot administer the host")
            if not any(item.startswith("video.") or item.startswith("audio.") for item in capabilities):
                self.error("protocol extensions require a media capability")

        variants = self.unique_strings(doc.get("device_variants", []), "device_variants")
        if any(not VARIANT.fullmatch(item) for item in variants):
            self.error("device_variants contains an invalid value")
        compatibility = doc.get("device_compatibility", [])
        if variants and compatibility:
            self.error("device_variants and device_compatibility are mutually exclusive")
        if not isinstance(compatibility, list):
            self.error("device_compatibility must be an array")
        else:
            machines: set[str] = set()
            for index, item in enumerate(compatibility):
                if not isinstance(item, dict) or set(item) - {"machine", "variants"} or "machine" not in item:
                    self.error(f"device_compatibility[{index}] has invalid fields")
                    continue
                machine = item["machine"]
                if not isinstance(machine, str) or not ID.fullmatch(machine) or machine in machines:
                    self.error(f"device_compatibility[{index}].machine is invalid or duplicate")
                machines.add(machine) if isinstance(machine, str) else None
                item_variants = self.unique_strings(item.get("variants", []), f"device_compatibility[{index}].variants")
                if any(not VARIANT.fullmatch(value) for value in item_variants):
                    self.error(f"device_compatibility[{index}].variants contains an invalid value")
        if "default_enabled" in doc and not isinstance(doc["default_enabled"], bool):
            self.error("default_enabled must be boolean")
        if "memory_budget" in doc:
            budget = doc["memory_budget"]
            if (not isinstance(budget, str) or not SIZE.fullmatch(budget) or len(budget) > 21
                    or int(budget[:-1]) >= 2 ** (64 - 10 * ("KMG".index(budget[-1]) + 1))):
                self.error("memory_budget must be a positive K, M, or G size that fits in 64 bits")

        conflicts = doc.get("activation_conflicts", [])
        if not isinstance(conflicts, list):
            self.error("activation_conflicts must be an array")
        else:
            seen_conflicts: set[str] = set()
            for index, item in enumerate(conflicts):
                if not isinstance(item, dict) or set(item) - {"extension", "machines"} or "extension" not in item:
                    self.error(f"activation_conflicts[{index}] has invalid fields")
                    continue
                extension = item["extension"]
                if not isinstance(extension, str) or not ID.fullmatch(extension) or extension == doc.get("id") or extension in seen_conflicts:
                    self.error(f"activation_conflicts[{index}].extension is invalid or duplicate")
                if isinstance(extension, str):
                    seen_conflicts.add(extension)
                machines = self.unique_strings(item.get("machines", []), f"activation_conflicts[{index}].machines")
                if any(not ID.fullmatch(machine) for machine in machines):
                    self.error(f"activation_conflicts[{index}].machines contains an invalid value")

        services = doc.get("services", [])
        if not isinstance(services, list) or len(services) > 16:
            self.error("services must be an array with at most 16 entries")
        else:
            seen_services: set[str] = set()
            for index, service in enumerate(services):
                if not isinstance(service, dict) or not {"id", "i18n"} <= set(service) <= {"id", "i18n", "unit"}:
                    self.error(f"services[{index}] must contain id, i18n, and optional unit")
                    continue
                service_id = service["id"]
                if not isinstance(service_id, str) or not METHOD.fullmatch(service_id) or service_id in seen_services:
                    self.error(f"services[{index}].id is invalid or duplicate")
                if isinstance(service_id, str):
                    seen_services.add(service_id)
                self.translations(service["i18n"], f"services[{index}].i18n")
                if "unit" in service:
                    unit = service["unit"]
                    prefixes = (f"onekvm-{doc.get('id')}", f"onekvm-extension-{doc.get('id')}")
                    if (not isinstance(unit, str) or not unit.endswith(".service")
                            or not any(unit[:-8] == prefix or unit.startswith(prefix + "-") for prefix in prefixes)):
                        self.error(f"services[{index}].unit must be a .service in the extension namespace")

        self.icon(doc.get("icon"), "icon")
        page = doc.get("page")
        if page is not None:
            page = self.require_object(page, "page")
            if page is not None:
                if set(page) - {"title", "renderer", "entrypoint", "icon"} or not {"title", "entrypoint"}.issubset(page):
                    self.error("page contains invalid fields")
                title = page.get("title")
                if not isinstance(title, str) or not title.strip() or len(title) > 80:
                    self.error("page.title must contain 1 to 80 characters")
                renderer = page.get("renderer", "html")
                suffix = {"html": ".html", "layout": ".json", "vue": ".js", "web-component": ".js"}.get(renderer) if isinstance(renderer, str) else None
                if suffix is None:
                    self.error("page.renderer must be html, layout, vue, or web-component")
                entrypoint = page.get("entrypoint")
                if not isinstance(entrypoint, str) or not entrypoint.startswith("web/") or suffix is None or not entrypoint.endswith(suffix):
                    self.error("page.entrypoint has the wrong path or extension for its renderer")
                elif page_file := self.packaged_file(entrypoint, "page.entrypoint"):
                    self.page_payload(page_file, renderer, doc)
                self.icon(page.get("icon"), "page.icon")

        for field in ("toolbar", "shell"):
            hook = doc.get(field)
            if hook is not None:
                if not isinstance(hook, dict) or set(hook) != {"entrypoint"}:
                    self.error(f"{field} must contain only entrypoint")
                else:
                    self.web_entrypoint(hook["entrypoint"], f"{field}.entrypoint")

        if "console" in doc:
            self.errors.extend(console_errors(doc["console"], self.payload_root))

        if "toolbox" in doc:
            self.errors.extend(toolbox_errors(doc["toolbox"], self.payload_root))

        routes = doc.get("routes", [])
        if not isinstance(routes, list) or len(routes) > 16:
            self.error("routes must be an array with at most 16 entries")
        else:
            route_paths: list[str] = []
            for index, route in enumerate(routes):
                if not isinstance(route, dict) or set(route) - {"path", "backend", "socket", "port", "auth"} or not {"path", "backend", "auth"}.issubset(route):
                    self.error(f"routes[{index}] has invalid fields")
                    continue
                route_path = route["path"]
                if not isinstance(route_path, str) or len(route_path) > 128 or ".." in route_path or (route_path and not ROUTE.fullmatch(route_path)):
                    self.error(f"routes[{index}].path is invalid")
                    continue
                if any(not route_path or not existing or route_path == existing or route_path.startswith(existing + "/") or existing.startswith(route_path + "/") for existing in route_paths):
                    self.error(f"routes[{index}].path duplicates or overlaps another route")
                route_paths.append(route_path)
                if route.get("auth") not in ("session", "passthrough", "public"):
                    self.error(f"routes[{index}].auth is unsupported")
                backend = route.get("backend")
                if backend == "file":
                    if "socket" in route or "port" in route:
                        self.error(f"routes[{index}] file backend cannot define socket or port")
                elif backend == "unix":
                    socket = route.get("socket")
                    if not isinstance(socket, str) or socket in ("", ".", "..") or any(c in socket for c in ("/", "\0")) or "port" in route:
                        self.error(f"routes[{index}] Unix backend requires only a socket filename")
                elif backend == "http":
                    port = route.get("port")
                    if not isinstance(port, int) or isinstance(port, bool) or not 1024 <= port <= 65535 or "socket" in route:
                        self.error(f"routes[{index}] HTTP backend requires a loopback port from 1024 to 65535")
                    if "network" not in permissions:
                        self.error(f"routes[{index}] HTTP backend requires network permission")
                else:
                    self.error(f"routes[{index}].backend is unsupported")

        lifecycle = doc.get("lifecycle", {})
        if not isinstance(lifecycle, dict) or set(lifecycle) - {"enable", "disable"}:
            self.error("lifecycle may contain only enable and disable")
            lifecycle = {}
        for name, command in lifecycle.items():
            if not isinstance(command, list) or not command or any(not isinstance(arg, str) or not arg or "\0" in arg for arg in command):
                self.error(f"lifecycle.{name} must be a non-empty string command array")
            else:
                self.packaged_file(command[0], f"lifecycle.{name}[0]", executable=True)

        controller = doc.get("controller")
        if controller is not None:
            controller = self.require_object(controller, "controller")
            if controller is not None:
                if set(controller) - {"runtime", "entrypoint", "arguments", "timeout_seconds"} or not {"runtime", "entrypoint", "timeout_seconds"}.issubset(controller):
                    self.error("controller contains invalid fields")
                if controller.get("runtime") != "executable":
                    self.error("controller.runtime must be executable")
                self.packaged_file(controller.get("entrypoint"), "controller.entrypoint", executable=True)
                arguments = controller.get("arguments", [])
                if not isinstance(arguments, list) or any(not isinstance(arg, str) or not arg or "\0" in arg for arg in arguments):
                    self.error("controller.arguments must be non-empty strings")
                timeout = controller.get("timeout_seconds")
                if not isinstance(timeout, int) or isinstance(timeout, bool) or not 1 <= timeout <= 30:
                    self.error("controller.timeout_seconds must be from 1 to 30")
                if lifecycle:
                    self.error("controller and legacy lifecycle hooks are mutually exclusive")
        if "stop_timeout_seconds" in doc:
            timeout = doc["stop_timeout_seconds"]
            if api != 2 or controller is None or type(timeout) is not int or not 1 <= timeout <= 25:
                self.error("stop_timeout_seconds requires an API v2 controller and a timeout from 1 to 25")

        auth_provider = doc.get("auth_provider")
        methods = doc.get("methods", {})
        if isinstance(methods, dict):
            normalized_methods = [dict(spec, name=name) if isinstance(spec, dict) else spec for name, spec in methods.items()]
        elif isinstance(methods, list):
            normalized_methods = methods
        else:
            self.error("methods must be an object or array")
            normalized_methods = []
        method_names = set()
        has_command_methods = False
        for spec in normalized_methods:
            if not isinstance(spec, dict) or set(spec) - {"name", "available_when_disabled", "command", "args", "timeout_seconds", "writes_userdata"}:
                self.error("method contains invalid fields")
                continue
            name = spec.get("name")
            if not isinstance(name, str) or not METHOD.fullmatch(name) or name in method_names:
                self.error(f"invalid or duplicate method {name!r}")
            else:
                method_names.add(name)
            if "available_when_disabled" in spec and not isinstance(spec["available_when_disabled"], bool):
                self.error(f"method {name!r} available_when_disabled must be boolean")
            command = spec.get("command", [])
            if not isinstance(spec.get("writes_userdata", False), bool):
                self.error(f"method {name!r} writes_userdata must be boolean")
            elif spec.get("writes_userdata") and "opkg-admin" in permissions:
                self.error(f"method {name!r} cannot write userdata with opkg-admin")
            if not isinstance(command, list) or any(not isinstance(arg, str) or not arg or "\0" in arg for arg in command):
                self.error(f"method {name!r} command must be a string array with non-empty arguments")
            elif command:
                has_command_methods = True
                if controller is not None:
                    self.error(f"method {name!r} cannot declare command with controller")
                self.packaged_file(command[0], f"method {name!r} command[0]", executable=True)
            elif controller is None:
                self.error(f"method {name!r} requires a command or controller")
            if "timeout_seconds" in spec:
                timeout = spec["timeout_seconds"]
                if command:
                    auth_method = isinstance(auth_provider, dict) and name == auth_provider.get("method")
                    # The host grants extra time only to the primary auth method. OE caps it at 120 seconds.
                    maximum = 120 if auth_method else 30
                    if type(timeout) is not int or not 1 <= timeout <= maximum:
                        self.error(f"method {name!r} timeout_seconds must be from 1 to {maximum}")
                elif type(timeout) is not int or not 0 <= timeout <= 2**64 - 1:
                    self.error(f"method {name!r} timeout_seconds must be an unsigned integer")
            self.method_arguments(name, spec.get("args", []))

        if not doc.get("entrypoint") and doc.get("kind") != "environment" and not data_only and not has_command_methods:
            self.error("entrypoint is required unless the extension is data-only or declares commands")
        if "runtime_image" in doc and (
                any(permission in permissions for permission in ("host-root", "host-unrestricted", "container-admin"))
                or isinstance(services, list) and any(isinstance(service, dict) and service.get("unit") for service in services)
                or not (doc.get("entrypoint") or controller is not None or has_command_methods)):
            self.error("runtime_image requires a host-managed sandboxed entrypoint, controller or command method")
        if doc.get("settings_reload", "") not in ("", "watch"):
            self.error("settings_reload must be omitted or watch")

        schema = doc.get("settings_schema")
        properties = schema.get("properties") if isinstance(schema, dict) else None
        properties = properties if isinstance(properties, dict) else {}
        if not legacy or "settings_schema" in doc or "secret_fields" in doc:
            self.settings(schema, doc.get("secret_fields", [] if legacy else None))
        self.socket_activation(doc, permissions, properties)
        self.auth_provider(auth_provider, method_names)
        self.directories(doc.get("directories", []))
        self.contributions(doc)
        video = doc.get("video")
        if video is not None:
            if not isinstance(video, dict) or set(video) != {"settings", "mode_select"} or video.get("settings") != "all":
                self.error("video must contain settings=all and mode_select")
            else:
                modes = self.unique_strings(video.get("mode_select"), "video.mode_select", {"h264", "h265", "mjpeg"})
                if not modes:
                    self.error("video.mode_select must not be empty")
                if not any(item.startswith("video.") for item in capabilities):
                    self.error("video settings require a video capability")
                codec = properties.get("codec")
                if not isinstance(codec, dict) or codec.get("type") != "string" or codec.get("enum") != modes:
                    self.error("video.mode_select must exactly match the codec setting enum")

        no_device_process = data_only or onekvm_extension_browser_only(doc)
        limits = doc.get("resource_limits")
        if "resource_limits" not in doc and (legacy or no_device_process and not doc.get("healthcheck")):
            pass
        elif not isinstance(limits, dict) or set(limits) != {"memory_max", "cpu_quota", "tasks_max", "limit_nofile"}:
            self.error("resource_limits must contain all four supported fields")
        elif "host-unrestricted" in permissions:
            if (limits != {"memory_max": "", "cpu_quota": "", "tasks_max": 0, "limit_nofile": 0}
                    or any(type(limits[field]) is not int for field in ("tasks_max", "limit_nofile"))):
                self.error("host-unrestricted resource_limits must be empty or zero")
        else:
            if not isinstance(limits["memory_max"], str) or not SIZE.fullmatch(limits["memory_max"]):
                self.error("resource_limits.memory_max is invalid")
            if not isinstance(limits["cpu_quota"], str) or not CPU.fullmatch(limits["cpu_quota"]):
                self.error("resource_limits.cpu_quota is invalid")
            if not isinstance(limits["tasks_max"], int) or isinstance(limits["tasks_max"], bool) or not 1 <= limits["tasks_max"] <= 4096:
                self.error("resource_limits.tasks_max is out of range")
            if not isinstance(limits["limit_nofile"], int) or isinstance(limits["limit_nofile"], bool) or not 1 <= limits["limit_nofile"] <= 1048576:
                self.error("resource_limits.limit_nofile is out of range")

        health = doc.get("healthcheck")
        if "healthcheck" not in doc:
            pass  # Optional: the host only runs a declared check.
        elif not isinstance(health, dict) or health.get("type") != "exec":
            self.error("healthcheck must contain type=exec, command, and timeout_seconds")
        else:
            command = health.get("command")
            if not isinstance(command, list) or not command or any(not isinstance(arg, str) or not arg or "\0" in arg for arg in command):
                self.error("healthcheck.command must be a non-empty string array")
            else:
                self.packaged_file(command[0], "healthcheck.command[0]", executable=True)
            timeout = health.get("timeout_seconds")
            if not isinstance(timeout, int) or isinstance(timeout, bool) or not 1 <= timeout <= 30:
                self.error("healthcheck.timeout_seconds must be from 1 to 30")

        return self.errors

    def socket_activation(self, doc: dict[str, Any], permissions: list[str], properties: dict[str, Any]) -> None:
        socket = doc.get("socket_activation")
        if socket is None:
            return
        if not isinstance(socket, dict) or set(socket) != {"address_setting", "port_setting"}:
            self.error("socket_activation must contain address_setting and port_setting")
            return
        if not doc.get("entrypoint") or doc.get("controller") is not None or doc.get("settings_reload") == "watch" or "network" not in permissions:
            self.error("socket_activation requires a network entrypoint without a controller and restart-based settings")
        for field, kind in (("address_setting", "string"), ("port_setting", "integer")):
            name = socket[field]
            prop = properties.get(name) if isinstance(name, str) and METHOD.fullmatch(name) else None
            if not isinstance(prop, dict) or prop.get("type") != kind:
                self.error(f"socket_activation.{field} must name a declared {kind} setting")

    def auth_provider(self, provider: Any, method_names: set[str]) -> None:
        if provider is None:
            return
        if not isinstance(provider, dict):
            self.error("auth_provider must be an object")
            return
        for field in ("method", "cancel_method"):
            method = provider.get(field, "")
            if field == "cancel_method" and method == "":
                continue
            if not isinstance(method, str) or method not in method_names:
                self.error(f"auth_provider.{field} must name a declared method")
        for field in ("login", "enroll"):
            path = provider.get(field, "")
            if path != "":
                self.web_entrypoint(path, f"auth_provider.{field}")

    def directories(self, entries: Any) -> None:
        if not isinstance(entries, list) or len(entries) > 8:
            self.error("directories must be an array with at most 8 entries")
            return
        seen = set()
        for index, entry in enumerate(entries):
            label = f"directories[{index}]"
            if not isinstance(entry, dict):
                self.error(f"{label} must be an object")
                continue
            ident = entry.get("id")
            if not isinstance(ident, str) or not LOCAL_ID.fullmatch(ident) or ident in seen:
                self.error(f"{label}.id is invalid or duplicate")
            else:
                seen.add(ident)
            name = entry.get("name", "")
            if (not isinstance(name, str) or len(name.encode("utf-8")) > 255
                    or any(ord(char) < 32 or 127 <= ord(char) <= 159 for char in name)):
                self.error(f"{label}.name is invalid")
            for field, value in (("kind", entry.get("kind")), ("role", entry.get("role", ""))):
                if (field == "kind" or value != "") and (not isinstance(value, str) or not DIRECTORY_KIND.fullmatch(value)):
                    self.error(f"{label}.{field} is invalid")
            self.safe_path(entry.get("path"), f"{label}.path")
            location, writable = entry.get("location"), entry.get("writable", False)
            if location not in ("package", "data") or not isinstance(writable, bool) or writable and location != "data":
                self.error(f"{label} location must be package or data, and only data directories may be writable")

    def page_payload(self, path: Path, renderer: str, doc: dict[str, Any]) -> None:
        if renderer == "html":
            return
        try:
            if renderer == "layout" and path.stat().st_size > 64 * 1024:
                self.error("page layout exceeds 64 KiB")
                return
            source = path.read_text(encoding="utf-8")
            if renderer == "layout":
                self.layout(json.loads(source), doc.get("settings_schema"))
            else:
                for _, registered in re.findall(r"\bruntime\s*\.\s*register\s*\(\s*(['\"])([a-z0-9-]+)\1\s*,", source):
                    if registered != doc.get("id"):
                        self.error(f"page registers {registered!r} instead of the manifest id")
        except (OSError, ValueError) as error:
            self.error(f"page cannot be read: {error}")

    def layout(self, layout: Any, schema: Any) -> None:
        if (not isinstance(layout, dict) or set(layout) != {"version", "columns", "sections"}
                or layout.get("version") != 1 or layout.get("columns") not in (1, 2)
                or not isinstance(layout.get("sections"), list) or not 1 <= len(layout["sections"]) <= 32):
            self.error("page layout is invalid")
            return
        properties = schema.get("properties") if isinstance(schema, dict) else None
        properties = properties if isinstance(properties, dict) else {}
        self.layout_settings = set()
        seen = self.layout_settings
        for section in layout["sections"]:
            if (not isinstance(section, dict) or set(section) != {"title", "i18n", "columns", "settings"}
                    or not isinstance(section["title"], str) or not section["title"].strip() or len(section["title"]) > 80
                    or section["columns"] not in (1, 2) or not isinstance(section["settings"], list)
                    or not 1 <= len(section["settings"]) <= 64):
                self.error("page layout section is invalid")
                continue
            self.translations(section["i18n"], "page layout section i18n", True, section["title"])
            for name in section["settings"]:
                if not isinstance(name, str) or name in seen or name not in properties:
                    self.error(f"page layout has an unknown or duplicate setting {name!r}")
                    continue
                seen.add(name)
                if not isinstance(properties[name], dict) or "i18n" not in properties[name]:
                    self.error(f"page layout setting {name!r} requires i18n.default")

    def method_arguments(self, name: Any, arguments: Any) -> None:
        """Command arguments follow the host's command method protocol v1."""
        if not isinstance(arguments, list):
            self.error(f"method {name!r} args must be an array")
            return
        seen: set[str] = set()
        optional_seen = False
        for argument in arguments:
            if (not isinstance(argument, dict) or set(argument) - {"name", "type", "required", "secret"}
                    or not {"name", "type", "required"}.issubset(argument)):
                self.error(f"method {name!r} has an invalid argument")
                continue
            secret = argument.get("secret", False)
            if (not isinstance(argument["name"], str) or not METHOD.fullmatch(argument["name"])
                    or argument["name"] in seen
                    or argument["type"] not in SETTING_TYPES
                    or not isinstance(argument["required"], bool) or not isinstance(secret, bool)
                    or (secret and argument["type"] != "string")):
                self.error(f"method {name!r} argument {argument.get('name')!r} is invalid")
                continue
            if not secret and optional_seen and argument["required"]:
                self.error(f"method {name!r} required argument follows an optional argument")
            if not secret:
                optional_seen = optional_seen or not argument["required"]
            seen.add(argument["name"])

    def contributions(self, doc: dict[str, Any]) -> None:
        methods = doc.get("methods", {})
        declared_methods = set(methods) if isinstance(methods, dict) else {
            item.get("name") for item in methods if isinstance(item, dict) and isinstance(item.get("name"), str)
        } if isinstance(methods, list) else set()
        screen_ids = set()
        has_service_access = False
        for field, fields in (
            ("extension_points", {"id", "version", "aliases"}),
            ("contributions", {"point", "id", "version", "data", "method"}),
        ):
            entries = doc.get(field, [])
            if not isinstance(entries, list):
                self.error(f"{field} must be an array")
                continue
            seen = set()
            for entry in entries:
                if not isinstance(entry, dict) or set(entry) - fields:
                    self.error(f"{field} entry contains invalid fields")
                    continue
                version = entry.get("version")
                if type(version) is not int or not 1 <= version <= 0xffffffff:
                    self.error(f"{field} version must be a positive 32-bit unsigned integer")
                point = entry.get("id" if field == "extension_points" else "point")
                if not isinstance(point, str) or not POINT_ID.fullmatch(point):
                    self.error(f"{field} has an invalid point id")
                    continue
                if field == "extension_points":
                    key = point
                    aliases = entry.get("aliases", [])
                    if not isinstance(aliases, list):
                        self.error("extension point aliases must be an array")
                    else:
                        for alias in aliases:
                            if not isinstance(alias, str) or not POINT_ID.fullmatch(alias) or alias == point or alias in seen:
                                self.error("invalid or duplicate extension point alias")
                            else:
                                seen.add(alias)
                else:
                    item_id = entry.get("id")
                    if not isinstance(item_id, str) or not LOCAL_ID.fullmatch(item_id):
                        self.error("contribution has an invalid local id")
                        continue
                    key = (point, item_id)
                    method = entry.get("method", "")
                    if not isinstance(method, str) or method and method not in declared_methods:
                        self.error("contribution method is not declared")
                    data = entry.get("data")
                    if len(json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) > 16384:
                        self.error("contribution data exceeds 16 KiB")
                    if point == "web.service-access":
                        if has_service_access or version != 1:
                            self.error("web.service-access requires exactly one version 1 declaration")
                        else:
                            self.service_access(item_id, doc)
                        has_service_access = True
                    is_static_widget = point == "screen-display.widget" and (not isinstance(data, dict) or "bundle" not in data)
                    if version == 1 and point in SCREEN_POINTS and not is_static_widget:
                        if item_id in screen_ids:
                            self.error("executable screen contribution ids must be unique across app, home, and widget")
                        screen_ids.add(item_id)
                        self.screen_contribution(point, item_id, data, doc, declared_methods)
                if key in seen:
                    self.error(f"duplicate {field} entry")
                seen.add(key)

    def service_access(self, item_id: str, doc: dict[str, Any]) -> None:
        page = doc.get("page")
        if not isinstance(page, dict) or page.get("renderer") != "layout":
            self.error("web.service-access requires a layout page")
        schema = doc.get("settings_schema")
        fields = schema.get("properties") if isinstance(schema, dict) else None
        if not isinstance(fields, dict):
            self.error("web.service-access requires settings_schema.properties")
            return

        def field(name: Any) -> dict[str, Any]:
            prop = fields.get(name) if isinstance(name, str) else None
            if not isinstance(prop, dict):
                return {}
            if self.layout_settings is not None and name not in self.layout_settings:
                self.error(f"web.service-access setting {name!r} is missing from the layout")
            return prop

        switch = field("service_enabled")
        if switch.get("type") != "boolean" or switch.get("readOnly"):
            self.error("web.service-access requires a writable boolean service_enabled")
        path = self.packaged_file(f"web/{item_id}.json", "web.service-access")
        if path is None:
            return
        try:
            rules = self.require_object(json.loads(path.read_text(encoding="utf-8")), "web.service-access")
        except (OSError, ValueError, RecursionError) as error:
            self.error(f"web.service-access cannot be read: {error}")
            return
        if rules is None:
            return

        address = field(rules.get("address"))
        if address.get("type") != "string" or address.get("format") != "network-address":
            self.error("web.service-access.address must name a network-address string")
        auth = rules.get("authentication")
        if auth == "service_enabled" or field(auth).get("type") != "boolean":
            self.error("web.service-access.authentication must name a separate boolean")
        password = rules.get("password")
        secret = field(password)
        pointers = doc.get("secret_fields")
        if (secret.get("type") != "string" or secret.get("format") != "password"
                or not isinstance(pointers, list) or f"/{password}" not in pointers):
            self.error("web.service-access.password must name a password in secret_fields")
        minimum, maximum = rules.get("minimumBytes"), secret.get("maxLength")
        if type(minimum) is not int or type(maximum) is not int or not 1 <= minimum <= maximum:
            self.error("web.service-access.minimumBytes must be an integer from 1 to the password maxLength")
        for name in self.unique_strings(rules.get("remote", []), "web.service-access.remote"):
            prop = field(name)
            if prop.get("type") not in ("boolean", "string") or prop.get("format") == "password":
                self.error(f"web.service-access.remote requires a non-secret boolean or string, got {name!r}")

        for key in ("requireAuthentication", "requirePassword", "addressNotice"):
            if key == "addressNotice" and key not in rules:
                continue
            texts = rules.get(key)
            if not isinstance(texts, dict) or "default" not in texts:
                self.error(f"web.service-access.{key} must contain default")
                continue
            for locale, text in texts.items():
                if locale != "default" and not LOCALE.fullmatch(locale):
                    self.error(f"web.service-access.{key} has invalid locale {locale!r}")
                # Match the browser's string length in UTF-16 code units.
                if not isinstance(text, str) or not text.strip() or len(text.encode("utf-16-le", "surrogatepass")) > 1024:
                    self.error(f"web.service-access.{key}.{locale} must contain 1 to 512 UTF-16 code units")

    def screen_contribution(self, point: str, item_id: str, data: Any, doc: dict[str, Any], methods: set[str]) -> None:
        label = f"{point}/{item_id}.data"
        if not isinstance(data, dict):
            self.error(f"{label} must be an object with a bundle")
            return
        if "glyph" in data:
            self.error(f"{label}.glyph is unsupported, use an image icon")
        if "title" in data and not isinstance(data["title"], str):
            self.error(f"{label}.title must be a string")
        translations = data.get("i18n", {})
        if not isinstance(translations, dict) or any(
                not isinstance(title, str) and (not isinstance(title, dict) or not isinstance(title.get("title"), str))
                for title in translations.values()):
            self.error(f"{label}.i18n must map locales to titles or title objects")
        self.unique_strings(data.get("controls", []), f"{label}.controls", {"touch", "rotary"})
        if data.get("runtime", "pocketjs-vue-vapor") != "pocketjs-vue-vapor":
            self.error(f"{label}.runtime must be pocketjs-vue-vapor")
        bridge = data.get("bridge_version", 1)
        if type(bridge) is not int or bridge not in (1, 2):
            self.error(f"{label}.bridge_version must be 1 or 2")
        self.unique_strings(data.get("required_features", []), f"{label}.required_features", SCREEN_FEATURES)
        order = data.get("order", 50)
        if type(order) is not int or not -2**31 <= order < 2**31:
            self.error(f"{label}.order must be a signed 32-bit integer")
        self.screen_rpc(data.get("permissions", {}), label, doc, methods)

        icon = data.get("icon", "settings.png" if point != "screen-display.app" else None)
        custom_icon = isinstance(icon, str) and icon not in SCREEN_ICONS and icon.endswith(".bin")
        if custom_icon:
            self.safe_path(icon, f"{label}.icon")
        elif not isinstance(icon, str) or icon not in SCREEN_ICONS:
            self.error(f"{label}.icon must name a shared launcher image or a bundle-relative ICO1 .bin file")
        bundle = data.get("bundle")
        if not self.safe_path(bundle, f"{label}.bundle") or self.payload_root is None:
            return
        assets = ("main.vue-vapor.js", "main.vue-vapor.pak")
        bundle_root = self.payload_root / bundle
        for name in assets + ("main.vue-vapor.jsc", "main.vue-vapor.jsc.abi", "main.vue-vapor.jsc.meta"):
            asset = bundle_root / name
            if name in assets or asset.exists():
                try:
                    contained = asset.is_file() and asset.resolve().is_relative_to(bundle_root.resolve())
                except (OSError, RuntimeError):
                    contained = False
                path = self.packaged_file(f"{bundle}/{name}", f"{label}.bundle")
                if path is not None and not contained:
                    self.error(f"{label}.bundle asset {name!r} escapes the bundle")
        if custom_icon:
            path = self.packaged_file(f"{bundle}/{icon}", f"{label}.icon")
            if path is not None and not self.screen_icon(path, bundle_root):
                self.error(f"{label}.icon must be a valid ICO1 image inside the bundle")

    def screen_rpc(self, permissions: Any, label: str, doc: dict[str, Any], methods: set[str]) -> None:
        grants = permissions.get("rpc", []) if isinstance(permissions, dict) else None
        if not isinstance(grants, list):
            self.error(f"{label}.permissions.rpc must be an array of grants")
            return
        for grant in grants:
            if not isinstance(grant, dict):
                self.error(f"{label}.permissions.rpc grant must be an object")
                continue
            name = f"{label}.permissions.rpc"
            target = grant.get("extension", doc.get("id"))
            own_extension = "extension" not in grant or target == doc.get("id")
            if "extension" in grant and (not isinstance(target, str) or not LOCAL_ID.fullmatch(target)):
                self.error(f"{name}.extension must be an extension id")
            elif not own_extension:
                declared = doc.get("permissions")
                if not isinstance(declared, list) or "opkg-admin" not in declared:
                    self.error(f"{name} requires opkg-admin for another extension")
            if "configure" in grant and not isinstance(grant["configure"], bool):
                self.error(f"{name}.configure must be boolean")
            for method in self.unique_strings(grant.get("methods", []), f"{name}.methods"):
                if not METHOD.fullmatch(method) or own_extension and method not in methods:
                    self.error(f"{name}.methods contains an invalid or undeclared method {method!r}")

    @staticmethod
    def screen_icon(path: Path, bundle_root: Path) -> bool:
        try:
            if not path.resolve().is_relative_to(bundle_root.resolve()):
                return False
            size = path.stat().st_size
            with path.open("rb") as icon:
                header = icon.read(8)
        except (OSError, RuntimeError):
            return False
        width = int.from_bytes(header[4:6], "little")
        height = int.from_bytes(header[6:8], "little")
        dimensions = {1, 2, 4, 8, 16, 32, 64, 128, 256}
        return (header[:4] == b"ICO1" and width in dimensions and height in dimensions
                and 8 + width * height * 3 <= size <= 8 + 256 * 256 * 3)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="manifest.json or manifest.json.in")
    parser.add_argument("--version", default="1.0.0", help="value substituted for @VERSION@")
    parser.add_argument("--arch", default="x86_64", help="value substituted for @ARCH@")
    parser.add_argument("--payload-root", type=Path, help="also verify staged payload files and executable bits")
    parser.add_argument("--arch-independent", action="store_true",
                        help="the manifest is for a package that installs on every machine (no architecture)")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    try:
        source = args.manifest.read_text(encoding="utf-8")
    except OSError as error:
        print(f"{args.manifest}: {error}", file=sys.stderr)
        return 2
    rendered = source.replace("@VERSION@", args.version).replace("@ARCH@", args.arch)
    if re.search(r"@[A-Z][A-Z0-9_]*@", rendered):
        print(f"{args.manifest}: unresolved template token", file=sys.stderr)
        return 1
    try:
        document = json.loads(rendered)
    except json.JSONDecodeError as error:
        print(f"{args.manifest}:{error.lineno}:{error.colno}: {error.msg}", file=sys.stderr)
        return 1
    errors = Validator(document, args.payload_root, args.arch_independent).validate()
    if errors:
        for error in errors:
            print(f"{args.manifest}: {error}", file=sys.stderr)
        return 1
    print(f"{args.manifest}: valid OneKVM manifest v{document.get('manifest_version', 0)} / API v{document['api_version']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
