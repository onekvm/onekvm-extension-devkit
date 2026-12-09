SUMMARY = "OneKVM hello example: command methods, a Web page and a screen App"
HOMEPAGE = "https://github.com/onekvm/onekvm-extension-devkit"
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://examples/hello/LICENSE;md5=8a5a0a588995e3e2c2bfa68f5413df57"

ONEKVM_COMPONENT_GIT_URI ??= "git://github.com/onekvm/onekvm-extension-devkit.git;protocol=https;branch=main"
ONEKVM_COMPONENT_SRCREV ??= ""
SRC_URI = "${ONEKVM_COMPONENT_GIT_URI}"
SRCREV = "${ONEKVM_COMPONENT_SRCREV}"

inherit onekvm-extension onekvm-screen-app

ONEKVM_EXTENSION_ID = "example-hello"
ONEKVM_EXTENSION_API_VERSION = "2"
# The example lives in a subdirectory of the devkit repository. A repository
# created by "onekvm-ext new" uses its own recipe in oe-recipes/ instead.
ONEKVM_EXTENSION_SOURCE = "${S}/examples/hello"

do_configure[noexec] = "1"

do_compile() {
    oe_runmake -C ${ONEKVM_EXTENSION_SOURCE} BUILD_DIR=${B}/build
}

do_install() {
    oe_runmake -C ${ONEKVM_EXTENSION_SOURCE} install BUILD_DIR=${B}/build \
        DESTDIR=${D} PREFIX=${ONEKVM_EXTENSION_ROOT} \
        VERSION=${PV} ARCH=${TARGET_ARCH}
}
