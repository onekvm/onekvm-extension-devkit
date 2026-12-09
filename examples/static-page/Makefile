PREFIX ?= /usr/local
DESTDIR ?=
VERSION ?= 0.0.0-dev
ARCH ?= unknown
PYTHON ?= python3
VALIDATOR ?= ../../skills/onekvm-extension-create/scripts/validate_manifest.py

.PHONY: all test install clean

all:

test:
	$(PYTHON) $(VALIDATOR) manifest.json.in --version $(VERSION) --arch $(ARCH)
	./bin/onekvm-example-static-page --health

install:
	install -Dm0755 bin/onekvm-example-static-page $(DESTDIR)$(PREFIX)/bin/onekvm-example-static-page
	install -Dm0644 web/index.html $(DESTDIR)$(PREFIX)/web/index.html
	install -Dm0644 web/app.js $(DESTDIR)$(PREFIX)/web/app.js
	install -d $(DESTDIR)$(PREFIX)
	sed -e 's/@VERSION@/$(VERSION)/g' -e 's/@ARCH@/$(ARCH)/g' \
		manifest.json.in >$(DESTDIR)$(PREFIX)/manifest.json
	chmod 0644 $(DESTDIR)$(PREFIX)/manifest.json

clean:
	$(RM) manifest.json
