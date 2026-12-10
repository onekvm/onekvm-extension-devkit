# Installs the toolbox example. onekvm-ext pack and the OE recipe call it with
# VERSION, ARCH, DESTDIR and PREFIX.
VERSION ?= 0.1.1
ARCH ?= unknown
PREFIX ?= /data/onekvm/apps/example-toolbox/$(VERSION)
DESTDIR ?=

.PHONY: all install

all:

install:
	install -Dm0755 bin/onekvm-example-toolbox $(DESTDIR)$(PREFIX)/bin/onekvm-example-toolbox
	install -Dm0644 web/settings.js $(DESTDIR)$(PREFIX)/web/settings.js
	install -Dm0644 web/counter.js $(DESTDIR)$(PREFIX)/web/counter.js
	sed -e 's/@VERSION@/$(VERSION)/g' -e 's/@ARCH@/$(ARCH)/g' \
		manifest.json.in >$(DESTDIR)$(PREFIX)/manifest.json
	chmod 0644 $(DESTDIR)$(PREFIX)/manifest.json
