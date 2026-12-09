#!/usr/bin/env python3
"""Validate a OneKVM API v2 manifest or manifest.json.in template."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path, PurePosixPath
from typing import Any


ID = re.compile(r"^[a-z0-9][a-z0-9-]{1,62}$")
VERSION = re.compile(r"^[0-9A-Za-z][0-9A-Za-z._+-]{0,63}$")
LOCALE = re.compile(r"^[a-z]{2,3}(?:[-_][A-Za-z0-9]{2,8})*$")
VARIANT = re.compile(r"^[a-z0-9][a-z0-9._-]{0,62}$")
METHOD = re.compile(r"^[a-z][a-z0-9_]{0,62}$")
ROUTE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,62}(?:/[a-z0-9][a-z0-9._-]{0,62})*$")
LUCIDE = re.compile(r"^[a-z][a-z0-9-]{0,62}$")
MODULE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,62}$")
SIZE = re.compile(r"^[1-9][0-9]*[KMG]$")
CPU = re.compile(r"^[1-9][0-9]{0,2}%$")
# Package icons show at most about 28 px wide.
ICON_MAX_BYTES = 16 * 1024
ICON_MAX_PIXELS = 128

TOP_FIELDS = {
    "manifest_version", "id", "name", "version", "api_version",
    "architecture", "kind", "author", "homepage", "entrypoint",
    "kernel_modules", "permissions", "capabilities", "settings_schema",
    "secret_fields", "memory_budget", "resource_limits", "healthcheck",
    "page", "toolbar", "console", "toolbox", "lifecycle", "settings_reload", "settings_output", "i18n", "icon",
    "device_variants", "device_compatibility", "default_enabled",
    "activation_conflicts", "services", "controller", "methods", "routes",
    "video", "auth_provider", "directories", "extension_points", "contributions", "runtime_image",
    "runtime_identity",
}
REQUIRED_FIELDS = {
    "id", "version", "api_version", "architecture", "kind",
    "permissions", "capabilities", "settings_schema", "secret_fields",
    "i18n",
}
PERMISSIONS = {
    "storage-continuous-write",
    "storage-transaction-write",
    "network", "network-info", "network-admin", "opkg-admin", "host-root",
    "host-unrestricted", "device-crypto", "device-video", "npu", "npu-models", "device-kvm", "device-hid", "device-i2c",
    "device-fb", "gpio",
}
CAPABILITIES = {"crypto", "extensions.contributions", "video.encoded", "video.mjpeg", "video.encode", "video.ocr", "audio.encoded", "hid", "power", "auth"}
SETTING_TYPES = {"string", "integer", "number", "boolean"}
SETTING_FORMATS = {"", "password", "address", "network-address", "path"}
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
    def __init__(self, document: Any, payload_root: Path | None = None):
        self.document = document
        self.payload_root = payload_root
        self.errors: list[str] = []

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
            if valid and isinstance(prop.get("maxLength"), int):
                valid = len(value) <= prop["maxLength"]
        elif kind == "boolean":
            valid = isinstance(value, bool)
        elif kind == "integer":
            valid = isinstance(value, int) and not isinstance(value, bool)
        elif kind == "number":
            valid = isinstance(value, (int, float)) and not isinstance(value, bool)
        else:
            return False
        if valid and isinstance(value, (int, float)) and not isinstance(value, bool):
            valid = ("minimum" not in prop or value >= prop["minimum"]) and ("maximum" not in prop or value <= prop["maximum"])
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
                    if any(not self.value_matches(choice, {k: v for k, v in prop.items() if k != "enum"}) for choice in choices):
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
                if source == name or source not in properties:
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
        self.contributions(doc)
        unknown = set(doc) - TOP_FIELDS
        if unknown:
            self.error(f"unknown top-level fields: {', '.join(sorted(unknown))}")
        missing = REQUIRED_FIELDS - set(doc)
        if missing:
            self.error(f"missing required fields: {', '.join(sorted(missing))}")
        version = doc.get("manifest_version")
        if type(version) is not int or version not in {1, 2}:
            self.error("manifest_version must be 1 or 2 for new manifests")
        if not isinstance(doc.get("id"), str) or not ID.fullmatch(doc["id"]):
            self.error("id has an invalid format")
        if "runtime_identity" in doc:
            permissions = doc.get("permissions")
            services = doc.get("services")
            if (doc["runtime_identity"] != "dedicated" or doc.get("api_version") != 2
                    or doc.get("kind") == "environment"
                    or isinstance(permissions, list) and any(
                        permission in ("host-root", "host-unrestricted", "container-admin")
                        for permission in permissions)
                    or isinstance(services, list) and any(
                        isinstance(service, dict) and service.get("unit") for service in services)):
                self.error("runtime_identity requires a host-managed unprivileged API v2 runtime")
        if "runtime_image" in doc:
            image = doc["runtime_image"]
            path = f"runtime/{doc.get('id')}.raw"
            if (not isinstance(image, dict) or set(image) != {"path", "sha256"}
                    or image["path"] != path or not isinstance(image["sha256"], str)
                    or not re.fullmatch(r"[0-9a-f]{64}", image["sha256"])):
                self.error("runtime_image must declare runtime/<id>.raw and its lowercase SHA-256")
            elif self.payload_root is not None and self.safe_path(path, "runtime_image.path"):
                raw = self.payload_root / path
                try:
                    with raw.open("rb") as stream:
                        digest = hashlib.file_digest(stream, "sha256").hexdigest()
                    if digest != image["sha256"]:
                        self.error("runtime_image SHA-256 does not match the packaged file")
                except OSError as error:
                    self.error(f"cannot verify runtime_image: {error}")
        if not isinstance(doc.get("version"), str) or not VERSION.fullmatch(doc["version"]):
            self.error("version has an invalid format")
        if doc.get("api_version") != 2:
            self.error("api_version must be 2")
        if not isinstance(doc.get("architecture"), str) or not doc["architecture"].strip():
            self.error("architecture must be a non-empty string")
        if doc.get("kind") not in {"service", "protocol", "network", "cloud-provider", "environment"}:
            self.error("kind must be service, protocol, network, cloud-provider, or environment")
        author = doc.get("author")
        if author is not None and (not isinstance(author, str) or not author.strip() or author.strip() != author or len(author) > 120):
            self.error("author must contain 1 to 120 trimmed characters")
        homepage = doc.get("homepage")
        if homepage is not None and (not isinstance(homepage, str) or not re.fullmatch(r"https?://[^/@\s]+(?:/[^\s]*)?", homepage)):
            self.error("homepage must be an HTTP(S) URL without credentials")
        self.translations(doc.get("i18n"), "i18n")
        data_only = onekvm_extension_data_only(doc)
        if doc.get("entrypoint"):
            self.safe_path(doc["entrypoint"], "entrypoint")
        elif (doc.get("kind") != "environment" and not data_only
                and not (isinstance(doc.get("methods"), list) and any(
                    method.get("command") for method in doc["methods"] if isinstance(method, dict)))):
            self.error("entrypoint is required unless the extension is data-only or declares commands")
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
        capabilities = self.unique_strings(doc.get("capabilities"), "capabilities", CAPABILITIES)
        if doc.get("kind") == "protocol":
            if modules:
                self.error("protocol extensions cannot require kernel modules")
            if "network" not in permissions:
                self.error("protocol extensions require network permission")
            if any((item.startswith("device-") and item != "device-crypto") or item in {"gpio", "network-admin", "opkg-admin", "host-root", "host-unrestricted"} for item in permissions):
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
        if "memory_budget" in doc and (not isinstance(doc["memory_budget"], str) or not SIZE.fullmatch(doc["memory_budget"])):
            self.error("memory_budget must be a positive K, M, or G size")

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
        if not isinstance(services, list):
            self.error("services must be an array")
        else:
            seen_services: set[str] = set()
            for index, service in enumerate(services):
                if not isinstance(service, dict) or set(service) != {"id", "i18n"}:
                    self.error(f"services[{index}] must contain exactly id and i18n")
                    continue
                service_id = service["id"]
                if not isinstance(service_id, str) or not METHOD.fullmatch(service_id) or service_id in seen_services:
                    self.error(f"services[{index}].id is invalid or duplicate")
                if isinstance(service_id, str):
                    seen_services.add(service_id)
                self.translations(service["i18n"], f"services[{index}].i18n")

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
                suffix = {"html": ".html", "layout": ".json", "vue": ".js", "web-component": ".js"}.get(renderer)
                if suffix is None:
                    self.error("page.renderer must be html, layout, vue, or web-component")
                entrypoint = page.get("entrypoint")
                if self.safe_path(entrypoint, "page.entrypoint") and (not str(entrypoint).startswith("web/") or suffix is None or not str(entrypoint).endswith(suffix)):
                    self.error("page.entrypoint has the wrong path or extension for its renderer")
                self.icon(page.get("icon"), "page.icon")

        toolbar = doc.get("toolbar")
        if toolbar is not None:
            toolbar = self.require_object(toolbar, "toolbar")
            if toolbar is not None:
                if set(toolbar) - {"entrypoint"} or "entrypoint" not in toolbar:
                    self.error("toolbar contains invalid fields")
                entrypoint = toolbar.get("entrypoint")
                if self.safe_path(entrypoint, "toolbar.entrypoint") and (
                    not str(entrypoint).startswith("web/") or not str(entrypoint).endswith(".js")
                ):
                    self.error("toolbar.entrypoint must be a JavaScript file under web/")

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
                if not isinstance(route_path, str) or len(route_path) > 128 or (route_path and not ROUTE.fullmatch(route_path)):
                    self.error(f"routes[{index}].path is invalid")
                    continue
                if any(not route_path or not existing or route_path == existing or route_path.startswith(existing + "/") or existing.startswith(route_path + "/") for existing in route_paths):
                    self.error(f"routes[{index}].path duplicates or overlaps another route")
                route_paths.append(route_path)
                if route.get("auth") not in {"session", "passthrough"}:
                    self.error(f"routes[{index}].auth is unsupported")
                backend = route.get("backend")
                if backend == "file":
                    if "socket" in route or "port" in route:
                        self.error(f"routes[{index}] file backend cannot define socket or port")
                elif backend == "unix":
                    socket = route.get("socket")
                    if not isinstance(socket, str) or not socket or "/" in socket or "port" in route:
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
                self.safe_path(command[0], f"lifecycle.{name}[0]")

        controller = doc.get("controller")
        if controller is not None:
            controller = self.require_object(controller, "controller")
            if controller is not None:
                if set(controller) - {"runtime", "entrypoint", "arguments", "timeout_seconds"} or not {"runtime", "entrypoint", "timeout_seconds"}.issubset(controller):
                    self.error("controller contains invalid fields")
                if controller.get("runtime") != "executable":
                    self.error("controller.runtime must be executable")
                self.safe_path(controller.get("entrypoint"), "controller.entrypoint")
                arguments = controller.get("arguments", [])
                if not isinstance(arguments, list) or any(not isinstance(arg, str) or not arg or "\0" in arg for arg in arguments):
                    self.error("controller.arguments must be non-empty strings")
                timeout = controller.get("timeout_seconds")
                if not isinstance(timeout, int) or isinstance(timeout, bool) or not 1 <= timeout <= 30:
                    self.error("controller.timeout_seconds must be from 1 to 30")
                if lifecycle:
                    self.error("controller and legacy lifecycle hooks are mutually exclusive")
        methods = doc.get("methods", {})
        if isinstance(methods, dict):
            normalized_methods = [dict(spec, name=name) if isinstance(spec, dict) else spec for name, spec in methods.items()]
        elif isinstance(methods, list):
            normalized_methods = methods
        else:
            self.error("methods must be an object or array")
            normalized_methods = []
        method_names = set()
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
            command = spec.get("command")
            if not isinstance(spec.get("writes_userdata", False), bool):
                self.error(f"method {name!r} writes_userdata must be boolean")
            elif spec.get("writes_userdata") and (not command or "opkg-admin" in permissions):
                self.error(f"method {name!r} requires an ordinary packaged command to write userdata")
            if command is not None:
                if not isinstance(command, list) or not command or any(not isinstance(arg, str) or not arg or "\0" in arg for arg in command):
                    self.error(f"method {name!r} command must be a non-empty string array")
                else:
                    self.safe_path(command[0], f"method {name!r} command[0]")
            elif controller is None:
                self.error(f"method {name!r} requires a command or controller")
            if "timeout_seconds" in spec:
                timeout = spec["timeout_seconds"]
                if not isinstance(timeout, int) or isinstance(timeout, bool) or not 1 <= timeout <= 30:
                    self.error(f"method {name!r} timeout_seconds must be from 1 to 30")
            self.method_arguments(name, spec.get("args", []))
        if doc.get("settings_reload", "") not in {"", "watch"}:
            self.error("settings_reload must be omitted or watch")

        self.settings(doc.get("settings_schema"), doc.get("secret_fields"))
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
                schema = doc.get("settings_schema", {})
                codec = schema.get("properties", {}).get("codec", {}) if isinstance(schema, dict) else {}
                if not isinstance(codec, dict) or codec.get("type") != "string" or codec.get("enum") != modes:
                    self.error("video.mode_select must exactly match the codec setting enum")

        no_device_process = data_only or onekvm_extension_browser_only(doc)
        limits = doc.get("resource_limits")
        if no_device_process and "resource_limits" not in doc and not doc.get("healthcheck"):
            pass
        elif not isinstance(limits, dict) or set(limits) != {"memory_max", "cpu_quota", "tasks_max", "limit_nofile"}:
            self.error("resource_limits must contain all four supported fields")
        elif "host-unrestricted" in permissions:
            if limits != {"memory_max": "", "cpu_quota": "", "tasks_max": 0, "limit_nofile": 0}:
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
        elif not isinstance(health, dict) or set(health) != {"type", "command", "timeout_seconds"} or health.get("type") != "exec":
            self.error("healthcheck must contain type=exec, command, and timeout_seconds")
        else:
            command = health.get("command")
            if not isinstance(command, list) or not command or any(not isinstance(arg, str) or not arg or "\0" in arg for arg in command):
                self.error("healthcheck.command must be a non-empty string array")
            else:
                self.safe_path(command[0], "healthcheck.command[0]")
            timeout = health.get("timeout_seconds")
            if not isinstance(timeout, int) or isinstance(timeout, bool) or not 1 <= timeout <= 30:
                self.error("healthcheck.timeout_seconds must be from 1 to 30")

        if self.payload_root is not None:
            executables = [doc["entrypoint"]] if doc.get("entrypoint") else []
            if isinstance(health, dict) and isinstance(health.get("command"), list) and health["command"]:
                executables.append(health["command"][0])
            if isinstance(controller, dict):
                executables.append(controller.get("entrypoint"))
            for command in lifecycle.values():
                if isinstance(command, list) and command:
                    executables.append(command[0])
            for spec in normalized_methods:
                if isinstance(spec, dict) and isinstance(spec.get("command"), list) and spec["command"]:
                    executables.append(spec["command"][0])
            for relative in executables:
                if isinstance(relative, str):
                    file = self.payload_root / relative
                    if not file.is_file() or not os.access(file, os.X_OK):
                        self.error(f"payload executable {relative!r} is missing or not executable")
            if isinstance(page, dict) and isinstance(page.get("entrypoint"), str) and not (self.payload_root / page["entrypoint"]).is_file():
                self.error(f"payload page {page['entrypoint']!r} is missing")
            if isinstance(toolbar, dict) and isinstance(toolbar.get("entrypoint"), str) and not (self.payload_root / toolbar["entrypoint"]).is_file():
                self.error(f"payload toolbar {toolbar['entrypoint']!r} is missing")
        return self.errors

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
        point_pattern = re.compile(r"^[a-z0-9][a-z0-9-]{0,62}\.[a-z0-9][a-z0-9-]{0,62}$")
        methods = doc.get("methods", {})
        declared_methods = set(methods) if isinstance(methods, dict) else {
            item.get("name") for item in methods if isinstance(item, dict) and isinstance(item.get("name"), str)
        } if isinstance(methods, list) else set()
        for field in ("extension_points", "contributions"):
            entries = doc.get(field, [])
            if not isinstance(entries, list):
                self.error(f"{field} must be an array")
                continue
            seen = set()
            for entry in entries:
                if not isinstance(entry, dict):
                    self.error(f"{field} entries must be objects")
                    continue
                version = entry.get("version")
                if type(version) is not int or version < 1:
                    self.error(f"{field} version must be a positive integer")
                point = entry.get("id" if field == "extension_points" else "point")
                if not isinstance(point, str) or not point_pattern.fullmatch(point):
                    self.error(f"{field} has an invalid point id")
                    continue
                if field == "extension_points":
                    key = point
                    aliases = entry.get("aliases", [])
                    if not isinstance(aliases, list):
                        self.error("extension point aliases must be an array")
                    else:
                        for alias in aliases:
                            if not isinstance(alias, str) or not point_pattern.fullmatch(alias) or alias == point or alias in seen:
                                self.error("invalid or duplicate extension point alias")
                            else:
                                seen.add(alias)
                else:
                    item_id = entry.get("id")
                    if not isinstance(item_id, str) or not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,62}", item_id):
                        self.error("contribution has an invalid local id")
                        continue
                    key = (point, item_id)
                    method = entry.get("method", "")
                    if method and (not isinstance(method, str) or method not in declared_methods):
                        self.error("contribution method is not declared")
                    data = entry.get("data", {})
                    if len(json.dumps(data, ensure_ascii=False, separators=(",", ":")).encode()) > 16384:
                        self.error("contribution data exceeds 16 KiB")
                    if point in {"screen-display.home", "screen-display.widget", "screen-display.app"} and isinstance(data, dict) and "bundle" in data:
                        bundle = data["bundle"]
                        if self.safe_path(bundle, "screen bundle") and self.payload_root:
                            for name in ("main.vue-vapor.js", "main.vue-vapor.pak"):
                                file = self.payload_root / bundle / name
                                if not file.is_file() or not file.resolve().is_relative_to(self.payload_root.resolve()):
                                    self.error(f"screen bundle is missing or escapes payload: {bundle}/{name}")
                if key in seen:
                    self.error(f"duplicate {field} entry")
                seen.add(key)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path, help="manifest.json or manifest.json.in")
    parser.add_argument("--version", default="1.0.0", help="value substituted for @VERSION@")
    parser.add_argument("--arch", default="x86_64", help="value substituted for @ARCH@")
    parser.add_argument("--payload-root", type=Path, help="also verify staged payload files and executable bits")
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
    errors = Validator(document, args.payload_root).validate()
    if errors:
        for error in errors:
            print(f"{args.manifest}: {error}", file=sys.stderr)
        return 1
    print(f"{args.manifest}: valid OneKVM manifest v{document['manifest_version']} / API v2")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
