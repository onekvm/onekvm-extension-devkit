# Builds the screen App into dist/ (or OUT_DIR). The OE class onekvm-screen-app
# passes BUN, POCKETJS, SCREEN_UI, FONT_REG, FONT_BOLD and OUT_DIR. For a local
# build, point them at your own checkouts (see the devkit screen guide).
SCREEN_UI ?= $(abspath ../../onekvm-screen-display/packages/screen-ui)
include $(SCREEN_UI)/screen-app.mk
