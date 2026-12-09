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
    install -Dm0755 ${S}/examples/toolbox/bin/onekvm-example-toolbox ${D}${ONEKVM_EXTENSION_ROOT}/bin/onekvm-example-toolbox
    install -Dm0644 ${S}/examples/toolbox/web/settings.js ${D}${ONEKVM_EXTENSION_ROOT}/web/settings.js
    install -Dm0644 ${S}/examples/toolbox/web/counter.js ${D}${ONEKVM_EXTENSION_ROOT}/web/counter.js
    sed -e 's/@VERSION@/${PV}/g' -e 's/@ARCH@/${TARGET_ARCH}/g' ${S}/examples/toolbox/manifest.json.in > ${D}${ONEKVM_EXTENSION_ROOT}/manifest.json
}
