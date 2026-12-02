#include "device_info.h"

#include <stdio.h>
#include <string.h>

#include <platform/ConfigurationManager.h>

#include "esp_mac.h"
#include "sdkconfig.h"

#ifndef HX_PRODUCT_NAME
#error "HX_PRODUCT_NAME must be defined by the top-level CMakeLists.txt (version.json)"
#endif

namespace app_identity {
namespace {

DeviceInfo gInfo;

CHIP_ERROR CopyStr(char * buf, size_t bufSize, const char * s)
{
    if (buf == nullptr || strlen(s) >= bufSize) {
        return CHIP_ERROR_BUFFER_TOO_SMALL;
    }
    strcpy(buf, s);
    return CHIP_NO_ERROR;
}

} // namespace

DeviceInfo::DeviceInfo() :
    GenericDeviceInstanceInfoProvider(chip::DeviceLayer::ConfigurationManagerImpl::GetDefaultInstance())
{}

DeviceInfo & GetDeviceInfo()
{
    return gInfo;
}

bool SerialFromMac(char * buf, size_t bufSize)
{
    uint8_t m[6];
    if (bufSize < 13 || esp_efuse_mac_get_default(m) != ESP_OK) {
        return false;
    }
    snprintf(buf, bufSize, "%02X%02X%02X%02X%02X%02X", m[0], m[1], m[2], m[3], m[4], m[5]);
    return true;
}

CHIP_ERROR DeviceInfo::GetVendorName(char * buf, size_t bufSize)
{
    return CopyStr(buf, bufSize, CONFIG_APP_VENDOR_NAME);
}

CHIP_ERROR DeviceInfo::GetProductName(char * buf, size_t bufSize)
{
    return CopyStr(buf, bufSize, HX_PRODUCT_NAME);
}

CHIP_ERROR DeviceInfo::GetSerialNumber(char * buf, size_t bufSize)
{
    return SerialFromMac(buf, bufSize) ? CHIP_NO_ERROR : CHIP_ERROR_BUFFER_TOO_SMALL;
}

CHIP_ERROR DeviceInfo::GetHardwareVersion(uint16_t & hardwareVersion)
{
    hardwareVersion = HX_HW_VERSION;
    return CHIP_NO_ERROR;
}

CHIP_ERROR DeviceInfo::GetHardwareVersionString(char * buf, size_t bufSize)
{
    return CopyStr(buf, bufSize, HX_HW_VERSION_STRING);
}

} // namespace app_identity
