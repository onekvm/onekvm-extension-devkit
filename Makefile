# Checks for the devkit itself. Extensions are built with onekvm-distro.
PYTHON ?= python3

.PHONY: test

test:
	cd skills/onekvm-extension-create/scripts && $(PYTHON) -B -m unittest discover -s . -p 'test_*.py'
	$(PYTHON) -B -m unittest discover -s tests -p 'test_*.py'
	for example in examples/*/manifest.json.in; do \
		$(PYTHON) -B skills/onekvm-extension-create/scripts/validate_manifest.py "$$example" \
			--version 0.1.0 --arch aarch64 || exit 1; \
	done
