#pragma once

/*
 * Basic Information identity of the device (Haxeko convention):
 *   VendorName          "Haxeko" (CONFIG_APP_VENDOR_NAME)
 *   ProductName         model, version.json product_name (HX_PRODUCT_NAME)
 *   SerialNumber        base MAC of the chip, 12 upper-case hex digits without ':' (e.g. 7CDFA1B2C3D4)
 *   HardwareVersion(+String) PCB revision, version.json hw_version / hw_version_string
 * Everything else (VendorId, ProductId, dates, ...) stays with the ESP32 default provider.
 */

#include <platform/CHIPDeviceLayer.h>
#include <platform/ESP32/ESP32Config.h>
#include <platform/internal/GenericDeviceInstanceInfoProvider.h>

namespace app_identity {

class DeviceInfo : public chip::DeviceLayer::Internal::GenericDeviceInstanceInfoProvider<chip::DeviceLayer::Internal::ESP32Config>
{
public:
    DeviceInfo();
    CHIP_ERROR GetVendorName(char * buf, size_t bufSize) override;
    CHIP_ERROR GetProductName(char * buf, size_t bufSize) override;
    CHIP_ERROR GetSerialNumber(char * buf, size_t bufSize) override;
    CHIP_ERROR GetHardwareVersion(uint16_t & hardwareVersion) override;
    CHIP_ERROR GetHardwareVersionString(char * buf, size_t bufSize) override;
};

DeviceInfo & GetDeviceInfo();

/** Serial number (base MAC, 12 hex digits) into buf (>= 13 bytes); false if the MAC cannot be read. */
bool SerialFromMac(char * buf, size_t bufSize);

} // namespace app_identity
