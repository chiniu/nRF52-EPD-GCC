#!/usr/bin/env python3
"""
BLE Scanner for nRF52 EPD devices
Scans for Nordic nRF52 devices advertising the EPD service
"""

import asyncio
import logging
from bleak import BleakScanner
from typing import List, Dict, Any

# EPD service UUID from firmware
EPD_SERVICE_UUID = "62750001-d828-918d-fb46-b6c11c675aec"

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EPDScanner:
    def __init__(self):
        self.found_devices = []
    
    async def scan_for_epd_devices(self, timeout: int = 10) -> List[Dict[str, Any]]:
        """Scan for EPD devices with the specific service UUID"""
        logger.info(f"Scanning for EPD devices for {timeout} seconds...")
        
        devices = await BleakScanner.discover(timeout=timeout, return_adv=True)
        epd_devices = []
        
        for device, adv_data in devices.values():
            # Check if device advertises our EPD service
            if EPD_SERVICE_UUID in [str(uuid) for uuid in adv_data.service_uuids]:
                device_info = {
                    'address': device.address,
                    'name': device.name or 'Unknown',
                    'rssi': adv_data.rssi,
                    'services': [str(uuid) for uuid in adv_data.service_uuids],
                    'manufacturer_data': adv_data.manufacturer_data
                }
                epd_devices.append(device_info)
                logger.info(f"Found EPD device: {device.name} ({device.address}) RSSI: {adv_data.rssi}")
        
        if not epd_devices:
            logger.info("No EPD devices found. Showing all Nordic devices...")
            # Look for Nordic devices by manufacturer data or name
            for device, adv_data in devices.values():
                if (device.name and any(keyword in device.name.lower() for keyword in ['nordic', 'nrf', 'epd', 'blinky']) or
                    any(0x0059 in adv_data.manufacturer_data for _ in [1])):  # Nordic Semiconductor company ID
                    device_info = {
                        'address': device.address,
                        'name': device.name or 'Unknown',
                        'rssi': adv_data.rssi,
                        'services': [str(uuid) for uuid in adv_data.service_uuids],
                        'manufacturer_data': adv_data.manufacturer_data
                    }
                    epd_devices.append(device_info)
                    logger.info(f"Found Nordic device: {device.name} ({device.address}) RSSI: {adv_data.rssi}")
        
        return epd_devices
    
    async def scan_all_devices(self, timeout: int = 10) -> List[Dict[str, Any]]:
        """Scan for all BLE devices (fallback when no EPD devices found)"""
        logger.info(f"Scanning for all BLE devices for {timeout} seconds...")
        
        devices = await BleakScanner.discover(timeout=timeout, return_adv=True)
        all_devices = []
        
        for device, adv_data in devices.values():
            device_info = {
                'address': device.address,
                'name': device.name or 'Unknown',
                'rssi': adv_data.rssi,
                'services': [str(uuid) for uuid in adv_data.service_uuids],
                'manufacturer_data': adv_data.manufacturer_data
            }
            all_devices.append(device_info)
        
        return all_devices

async def main():
    scanner = EPDScanner()
    
    # First try to find EPD devices
    epd_devices = await scanner.scan_for_epd_devices(timeout=10)
    
    if epd_devices:
        print(f"\nFound {len(epd_devices)} EPD device(s):")
        for device in epd_devices:
            print(f"  Name: {device['name']}")
            print(f"  Address: {device['address']}")
            print(f"  RSSI: {device['rssi']} dBm")
            print(f"  Services: {device['services']}")
            print("  ---")
    else:
        print("\nNo EPD devices found. Scanning all devices...")
        all_devices = await scanner.scan_all_devices(timeout=5)
        print(f"Found {len(all_devices)} total BLE device(s):")
        for device in all_devices[:10]:  # Show first 10
            print(f"  Name: {device['name']}")
            print(f"  Address: {device['address']}")
            print(f"  RSSI: {device['rssi']} dBm")
            print("  ---")
        if len(all_devices) > 10:
            print(f"  ... and {len(all_devices) - 10} more devices")

if __name__ == "__main__":
    asyncio.run(main())