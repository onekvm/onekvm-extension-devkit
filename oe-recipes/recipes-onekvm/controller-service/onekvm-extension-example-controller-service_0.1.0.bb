SUMMARY = "OneKVM controller example: a C++ controller that manages a worker service"
HOMEPAGE = "https://github.com/onekvm/onekvm-extension-devkit"
LICENSE = "MIT"
LIC_FILES_CHKSUM = "file://LICENSE;md5=8a5a0a588995e3e2c2bfa68f5413df57"

ONEKVM_COMPONENT_GIT_URI ??= "git://github.com/onekvm/onekvm-extension-devkit.git;protocol=https;branch=main"
ONEKVM_COMPONENT_SRCREV ??= ""
SRC_URI = "${ONEKVM_COMPONENT_GIT_URI}"
SRCREV = "${ONEKVM_COMPONENT_SRCREV}"

DEPENDS += "json-c"

inherit cmake pkgconfig onekvm-extension

ONEKVM_EXTENSION_ID = "example-controller-service"
ONEKVM_EXTENSION_API_VERSION = "2"

# The CMake project lives in a subdirectory of the devkit repository and owns
# the install layout below the extension root.
OECMAKE_SOURCEPATH = "${S}/examples/controller-service"
EXTRA_OECMAKE += " \
    -DCMAKE_INSTALL_PREFIX=${ONEKVM_EXTENSION_ROOT} \
    -DONEKVM_EXTENSION_VERSION=${PV} \
    -DONEKVM_EXTENSION_ARCH=${TARGET_ARCH} \
    -DBUILD_TESTING=OFF \
"
