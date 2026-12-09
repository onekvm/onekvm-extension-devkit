# Builds and installs the example-hello OneKVM extension. The OE recipe calls
# these targets with VERSION, ARCH, DESTDIR, PREFIX and BUILD_DIR.
VERSION ?= 0.1.0
ARCH ?= unknown
PREFIX ?= /data/onekvm/apps/example-hello/$(VERSION)
DESTDIR ?=
BUILD_DIR ?= build
# Compiled screen App; the onekvm-screen-app OE class passes its own directory.
SCREEN_APP_DIR ?= screen-app/dist

.PHONY: all install clean

all:

install: all
	install -Dm0755 bin/example-hello $(DESTDIR)$(PREFIX)/bin/example-hello
	install -Dm0644 web/page.js $(DESTDIR)$(PREFIX)/web/page.js
	install -Dm0644 $(SCREEN_APP_DIR)/main.vue-vapor.js $(DESTDIR)$(PREFIX)/screen-app/main.vue-vapor.js
	install -Dm0644 $(SCREEN_APP_DIR)/main.vue-vapor.pak $(DESTDIR)$(PREFIX)/screen-app/main.vue-vapor.pak
	install -Dm0644 $(SCREEN_APP_DIR)/icon.bin $(DESTDIR)$(PREFIX)/screen-app/icon.bin
	sed -e 's/@VERSION@/$(VERSION)/g' -e 's/@ARCH@/$(ARCH)/g' \
		manifest.json.in >$(DESTDIR)$(PREFIX)/manifest.json
	chmod 0644 $(DESTDIR)$(PREFIX)/manifest.json

clean:
	$(RM) -r $(BUILD_DIR) screen-app/dist
