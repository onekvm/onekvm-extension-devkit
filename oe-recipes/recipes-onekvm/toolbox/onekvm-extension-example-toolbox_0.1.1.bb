SUMMARY = "OneKVM drawer and window toolbox example"
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://LICENSE;md5=8a5a0a588995e3e2c2bfa68f5413df57"
PR = "r0"
ONEKVM_COMPONENT_GIT_URI ??= "git://github.com/onekvm/onekvm-extension-devkit.git;protocol=https;branch=main"
ONEKVM_COMPONENT_SRCREV ??= ""
SRC_URI = "${ONEKVM_COMPONENT_GIT_URI}"
SRCREV = "${ONEKVM_COMPONENT_SRCREV}"
inherit onekvm-extension
ONEKVM_EXTENSION_ID = "example-toolbox"
ONEKVM_EXTENSION_API_VERSION = "2"
RDEPENDS:${PN} += "onekvm-extension-host (>= 0.1.0-r35) onekvm-ui (>= 0.1.0-r67)"
OPKGBUILDCMD = "opkg-build -Z gzip"
do_configure[noexec] = "1"
do_compile[noexec] = "1"
do_install() {
    oe_runmake -C ${S}/examples/toolbox install \
        DESTDIR=${D} PREFIX=${ONEKVM_EXTENSION_ROOT} \
        VERSION=${PV} ARCH=${TARGET_ARCH}
}
