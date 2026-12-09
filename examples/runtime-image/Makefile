VERSION ?= 1.0.0
ARCH ?= $(shell uname -m)

.PHONY: install

install:
	test -n "$(EXTENSION_DIR)" && test -n "$(RUNTIME_DIR)"
	install -Dm0755 bin/runtime-example "$(EXTENSION_DIR)/bin/runtime-example"
	sed -e 's/@VERSION@/$(VERSION)/g' -e 's/@ARCH@/$(ARCH)/g' manifest.json.in > "$(EXTENSION_DIR)/manifest.json"
	install -Dm0755 runtime/probe "$(RUNTIME_DIR)/bin/probe"
	install -Dm0644 runtime/message "$(RUNTIME_DIR)/share/message"
