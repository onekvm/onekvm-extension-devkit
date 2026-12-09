SUMMARY = "Hello OneKVM extension"
HOMEPAGE = "https://github.com/onekvm/onekvm-extension-devkit"
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://LICENSE;md5=8a5a0a588995e3e2c2bfa68f5413df57"

# The distro component lock sets the source URL and the pinned commit. Debug
# builds (ONEKVM_DEBUG_WORKTREES) use the working tree instead.
ONEKVM_COMPONENT_GIT_URI ??= "git://github.com/onekvm/onekvm-extension-devkit.git;protocol=https;branch=main"
ONEKVM_COMPONENT_SRCREV ??= ""
SRC_URI = "${ONEKVM_COMPONENT_GIT_URI}"
SRCREV = "${ONEKVM_COMPONENT_SRCREV}"

inherit onekvm-extension onekvm-screen-app

ONEKVM_EXTENSION_ID = "example-hello"
ONEKVM_EXTENSION_API_VERSION = "2"

do_configure[noexec] = "1"

# The extension Makefile owns the build and the install layout.
do_compile() {
    oe_runmake -C ${S} BUILD_DIR=${B}/build
}

do_install() {
    oe_runmake -C ${S} install BUILD_DIR=${B}/build \
        DESTDIR=${D} PREFIX=${ONEKVM_EXTENSION_ROOT} \
        VERSION=${PV} ARCH=${TARGET_ARCH}
}
