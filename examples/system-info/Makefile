# Builds and installs the System Info example. onekvm-ext pack calls install
# with VERSION, ARCH, DESTDIR and PREFIX.
VERSION ?= 0.1.0
ARCH ?= unknown
PREFIX ?= /data/onekvm/apps/example-system-info/$(VERSION)
DESTDIR ?=
PYTHON ?= python3
VALIDATOR ?= ../../skills/onekvm-extension-create/scripts/validate_manifest.py
WEB_DIST ?= web/dist

.PHONY: all test install clean

all:

test:
	$(PYTHON) $(VALIDATOR) manifest.json.in --version $(VERSION)
	printf '{}' | ./bin/onekvm-example-system-info overview | $(PYTHON) -m json.tool >/dev/null

install: all $(WEB_DIST)/page.js
	install -Dm0755 bin/onekvm-example-system-info $(DESTDIR)$(PREFIX)/bin/onekvm-example-system-info
	install -Dm0644 $(WEB_DIST)/page.js $(DESTDIR)$(PREFIX)/web/page.js
	sed -e 's/@VERSION@/$(VERSION)/g' -e 's/@ARCH@/$(ARCH)/g' \
		manifest.json.in >$(DESTDIR)$(PREFIX)/manifest.json
	chmod 0644 $(DESTDIR)$(PREFIX)/manifest.json

# Reinstall only when the dependency inputs change.
node_modules/.pnpm-installed: package.json pnpm-lock.yaml
	pnpm install --frozen-lockfile
	touch $@

web/dist/page.js: node_modules/.pnpm-installed vite.config.js $(shell find web/src -type f)
	pnpm run build:web

clean:
	$(RM) -r web/dist
