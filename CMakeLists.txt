# AC Matter IR controller for ESP32-S3
#
# Locked SDK versions (see README.md, section "Phiên bản SDK"):
#   ESP-IDF                v6.0.2   (commit 7101770dc6db2667b3c477cc31365dd1acd6db4e)
#   espressif/esp_matter   1.6.1    (component registry, esp-matter commit 067ccbd1a4)
#   connectedhomeip        b1902b39ac6734913ce5f4d2abf153693a50264b (bundled in esp_matter 1.6.1)
cmake_minimum_required(VERSION 3.19)  # string(JSON) for version.json

# Model and firmware version come from version.json only (Haxeko convention). tools/build.py adds 1
# to "build" for every successful build, so the version follows the build order:
#   PROJECT_VER        = MAJOR.MINOR.BUILD  -> ESP-IDF app version, Matter SoftwareVersionString,
#                                              "vX.Y.Z" suffix of the names the device publishes
#                                              (NodeLabel, commissionable name, BLE name, SSID)
#   PROJECT_VER_NUMBER = BUILD              -> Matter SoftwareVersion (only grows, also across
#                                              MAJOR/MINOR changes)
# A plain `idf.py build` uses the numbers as they are (no new build number).
set(HX_VER_FILE "${CMAKE_CURRENT_LIST_DIR}/version.json")
set_property(DIRECTORY APPEND PROPERTY CMAKE_CONFIGURE_DEPENDS "${HX_VER_FILE}")
file(READ "${HX_VER_FILE}" HX_JSON)
string(JSON HX_MAJOR GET "${HX_JSON}" major)
string(JSON HX_MINOR GET "${HX_JSON}" minor)
string(JSON HX_BUILD GET "${HX_JSON}" build)
string(JSON HX_PRODUCT GET "${HX_JSON}" product_name)
string(JSON HX_HWVER GET "${HX_JSON}" hw_version)
string(JSON HX_HWVER_STR GET "${HX_JSON}" hw_version_string)
set(PROJECT_VER "${HX_MAJOR}.${HX_MINOR}.${HX_BUILD}")
set(PROJECT_VER_NUMBER ${HX_BUILD})
string(LENGTH "${HX_PRODUCT}" HX_PRODUCT_LEN)
if(HX_PRODUCT_LEN GREATER 32 OR HX_PRODUCT_LEN EQUAL 0)
    message(FATAL_ERROR "version.json product_name must be 1..32 bytes (Matter ProductName)")
endif()

include($ENV{IDF_PATH}/tools/cmake/project.cmake)

if(NOT "${IDF_VERSION_MAJOR}.${IDF_VERSION_MINOR}.${IDF_VERSION_PATCH}" VERSION_EQUAL "6.0.2")
    message(WARNING "This project is validated with ESP-IDF v6.0.2, current IDF is "
                    "v${IDF_VERSION_MAJOR}.${IDF_VERSION_MINOR}.${IDF_VERSION_PATCH}")
endif()

project(ac_matter_ir)

# Same global options as the official esp-matter managed-component example.
idf_build_set_property(CXX_COMPILE_OPTIONS "-std=gnu++17;-Os;-DCHIP_HAVE_CONFIG_H" APPEND)
idf_build_set_property(C_COMPILE_OPTIONS "-Os" APPEND)
idf_build_set_property(COMPILE_OPTIONS "-Wno-format-nonliteral;-Wno-format-security" APPEND)
# Version as a C string literal for names that CHIP needs at compile time (main/matter_project_config.h).
# Same mechanism ESP-IDF uses for IDF_VER; PROJECT_VER is read back after a possible
# CONFIG_APP_PROJECT_VER_FROM_CONFIG override so it always equals esp_app_get_description()->version.
idf_build_get_property(app_fw_version PROJECT_VER)
idf_build_set_property(COMPILE_DEFINITIONS "APP_FW_VERSION=\"${app_fw_version}\"" APPEND)
# Model (Matter ProductName) and PCB revision, from version.json.
idf_build_set_property(COMPILE_DEFINITIONS "HX_PRODUCT_NAME=\"${HX_PRODUCT}\"" APPEND)
idf_build_set_property(COMPILE_DEFINITIONS "HX_HW_VERSION=${HX_HWVER}" APPEND)
idf_build_set_property(COMPILE_DEFINITIONS "HX_HW_VERSION_STRING=\"${HX_HWVER_STR}\"" APPEND)

# IPv4 strong host model (configuration portal only reachable from the SoftAP side), injected into
# lwIP with the documented ESP-IDF mechanism for custom hooks (api-guides/lwip.rst "Customized lwIP Hooks").
idf_component_get_property(lwip lwip COMPONENT_LIB)
target_compile_options(${lwip} PRIVATE "-I${CMAKE_CURRENT_LIST_DIR}/components/wifi_config/lwip_hooks")
target_compile_definitions(${lwip} PRIVATE "ESP_IDF_LWIP_HOOK_FILENAME=\"app_lwip_hooks.h\"")

# The commissioner validates sensor attestation without a trusted real-time clock (no Internet/SNTP
# by design; mbedTLS is built without MBEDTLS_HAVE_TIME_DATE). Like the connectedhomeip ESP32 GN build
# (src/credentials/BUILD.gn) and esp_matter's own controller builds, skip the DAC "valid at current
# time" check; chain signatures, revocation-independent checks and the CD are still verified.
idf_component_get_property(esp_matter_lib espressif__esp_matter COMPONENT_LIB)
target_compile_definitions(${esp_matter_lib} PRIVATE CURRENT_TIME_NOT_IMPLEMENTED=1)
