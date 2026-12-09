SUMMARY = "OneKVM private runtime image example"
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://LICENSE;md5=8a5a0a588995e3e2c2bfa68f5413df57"
ONEKVM_COMPONENT_GIT_URI ??= "git://github.com/onekvm/onekvm-extension-devkit.git;protocol=https;branch=main"
ONEKVM_COMPONENT_SRCREV ??= ""
SRC_URI = "${ONEKVM_COMPONENT_GIT_URI}"
SRCREV = "${ONEKVM_COMPONENT_SRCREV}"

inherit onekvm-extension onekvm-extension-runtime-image

ONEKVM_EXTENSION_ID = "example-runtime-image"
ONEKVM_EXTENSION_API_VERSION = "2"

do_configure[noexec] = "1"
do_compile[noexec] = "1"

do_install() {
    oe_runmake -C ${S}/examples/runtime-image install \
        VERSION="${ONEKVM_EXTENSION_VERSION}" ARCH="${TARGET_ARCH}" \
        EXTENSION_DIR="${D}${ONEKVM_EXTENSION_ROOT}" \
        RUNTIME_DIR="${ONEKVM_EXTENSION_RUNTIME_IMAGE_ROOT}${ONEKVM_EXTENSION_RUNTIME_PREFIX}"
}
