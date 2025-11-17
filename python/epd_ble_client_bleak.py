#!/usr/bin/env python3
"""
EPD BLE Client for nRF52 devices using bleak
Supports both 2.13" (black-white) and 4.2" (black-white-red) displays
"""

import asyncio
import logging
import struct
import time
import argparse
import os
import re
from typing import Optional, Tuple, List
from PIL import Image, ImageDraw, ImageFont

try:
    from bleak import BleakClient, BleakScanner
except ImportError as e:
    print(f"Error: Required module not found: {e}")
    print("Install with: pip install bleak pillow")
    sys.exit(1)

# BLE service and characteristic UUIDs
EPD_SERVICE_UUID = "62750001-d828-918d-fb46-b6c11c675aec"  # From scan result
EPD_CHAR_UUID = "62750002-d828-918d-fb46-b6c11c675aec"

# EPD Commands (from firmware)
EPD_CMD_SET_PINS = 0x00
EPD_CMD_INIT = 0x01
EPD_CMD_CLEAR = 0x02
EPD_CMD_SEND_COMMAND = 0x03
EPD_CMD_SEND_DATA = 0x04
EPD_CMD_DISPLAY = 0x05
EPD_CMD_SLEEP = 0x06
EPD_CMD_GET_CONFIG = 0x07

# New high-level commands
EPD_CMD_DRAW = 0x10
EPD_CMD_PARTIAL = 0x11

# EPD Color Mode Commands (from firmware EPD_ble.h) - Legacy
EPD_COLOR_MODE_CMD_BW = 16   # For black/white data (register 0x24)
EPD_COLOR_MODE_CMD_RED = 19  # For red data (register 0x26)

# EPD Draw command parameters
EPD_DRAW_BW = 0      # Black/White channel
EPD_DRAW_RED = 1     # Red channel
EPD_DRAW_FULL = 0    # Full screen update
EPD_DRAW_PARTIAL = 1 # Partial screen update
EPD_DRAW_NO_LUT = 0  # Don't use LUT
EPD_DRAW_USE_LUT = 1 # Use LUT

# Display configurations
DISPLAY_2IN13 = {
    'width': 128,
    'height': 250,
    'colors': 2,  # black, white
    'name': '2.13" SSD1680'
}

DISPLAY_4IN2 = {
    'width': 400,
    'height': 300,
    'colors': 3,  # black, white, red (SORAFREE supports BWR)
    'name': '4.2" SSD1619 BWR'
}

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EPDClient:
    def __init__(self):
        self.client: Optional[BleakClient] = None
        self.device_address: Optional[str] = None
        self.display_config = None
        self.response_data = bytearray()
        self.max_chunk_size = 16  # Will be updated based on MTU
        
    async def scan_and_connect(self, timeout: int = 10) -> bool:
        """Scan for EPD devices and connect to the first one found"""
        logger.info("Scanning for EPD devices...")
        
        devices = await BleakScanner.discover(timeout=timeout, return_adv=True)
        
        for device, adv_data in devices.values():
            if EPD_SERVICE_UUID in [str(uuid) for uuid in adv_data.service_uuids]:
                logger.info(f"Found EPD device: {device.name} ({device.address})")
                return await self.connect(device.address)
        
        logger.error("No EPD devices found")
        return False
    
    async def connect(self, address: str) -> bool:
        """Connect to EPD device by address"""
        try:
            self.client = BleakClient(address)
            await self.client.connect()
            self.device_address = address

            # Request MTU negotiation for Phase 1&2 optimization
            # Firmware now supports MTU=247, DLE=251
            logger.info("Attempting MTU negotiation...")

            # CRITICAL: Must call _acquire_mtu() BEFORE reading mtu_size in BlueZ backend
            try:
                if hasattr(self.client, '_backend') and hasattr(self.client._backend, '_acquire_mtu'):
                    logger.info("Calling _acquire_mtu() to trigger MTU exchange...")
                    await self.client._backend._acquire_mtu()
                    await asyncio.sleep(0.5)  # Wait for negotiation
                    logger.info("✓ MTU exchange completed")
            except Exception as e:
                logger.warning(f"_acquire_mtu() failed: {e}")

            # Now read the negotiated MTU
            try:
                mtu = self.client.mtu_size
                logger.info(f"Negotiated MTU: {mtu} bytes")

                # Debug: Check characteristic properties
                try:
                    for service in self.client.services:
                        for char in service.characteristics:
                            if char.uuid.lower() == EPD_CHAR_UUID.lower():
                                logger.info(f"EPD Characteristic properties: {char.properties}")
                                if "write-without-response" in char.properties:
                                    logger.info("✓ Write-without-response is supported")
                                else:
                                    logger.warning("⚠ Write-without-response NOT supported - falling back to 20-byte chunks!")
                                    mtu = 23  # Force small MTU if write-without-response not available
                except Exception as e:
                    logger.debug(f"Could not check char properties: {e}")

                if mtu > 23:
                    # Successfully negotiated larger MTU
                    # ATT header is 3 bytes, so effective payload is MTU - 3
                    # Use 240-byte chunks with write-with-response for flow control
                    # Write-with-response prevents queue overflow via Long Write protocol
                    self.max_chunk_size = min(240, mtu - 3)
                    logger.info(f"✓ Using {self.max_chunk_size}-byte chunks with write-with-response flow control")
                    logger.info(f"  (MTU={mtu}, using {self.max_chunk_size}-byte chunks for {self.max_chunk_size/20:.1f}x speedup)")
                else:
                    # Still at default MTU
                    self.max_chunk_size = 20  # MTU 23 - 3 byte header
                    logger.warning(f"⚠ MTU negotiation failed - still at {mtu} bytes")
                    logger.warning(f"  Expected: 247 bytes (firmware supports it)")
                    logger.warning(f"  This will be SLOW. Try: sudo systemctl restart bluetooth")
            except Exception as e:
                logger.error(f"Failed to read MTU: {e}")
                self.max_chunk_size = 16  # Safe fallback
            
            # Set up notification handler
            await self.client.start_notify(EPD_CHAR_UUID, self._notification_handler)
            
            logger.info(f"Connected to EPD device at {address}")
            
            # Auto-detect display configuration
            if await self.auto_detect_display():
                logger.info(f"Detected display: {self.display_config['name']}")
                logger.info(f"Resolution: {self.display_config['width']}x{self.display_config['height']}")
                logger.info(f"Colors: {self.display_config['colors']}")
                logger.info(f"Buffer size: {self.display_config['width'] * self.display_config['height'] // 8} bytes")
                # Print full configuration for debugging
                print(f"\n=== Device Configuration ===")
                print(f"Display: {self.display_config['name']}")
                print(f"Width: {self.display_config['width']} px")
                print(f"Height: {self.display_config['height']} px")
                print(f"Colors: {self.display_config['colors']} (1=BW, 2=BW, 3=BWR)")
                print(f"Buffer size: {self.display_config['width'] * self.display_config['height'] // 8} bytes")
                print(f"===========================\n")
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to connect: {e}")
            return False
    
    async def disconnect(self):
        """Disconnect from EPD device"""
        if self.client and self.client.is_connected:
            await self.client.disconnect()
            logger.info("Disconnected from EPD device")
    
    def _notification_handler(self, sender, data: bytearray):
        """Handle notifications from EPD device"""
        self.response_data.extend(data)
        logger.debug(f"Received {len(data)} bytes from device")
    
    async def send_command(self, cmd: int, data: bytes = b'', wait_response: bool = False, use_response: bool = False) -> bool:
        """Send command to EPD device with improved error handling

        Args:
            cmd: Command byte
            data: Optional data payload
            wait_response: Wait for notification response from device
            use_response: Use write-with-response for flow control (slower but reliable)
        """
        if not self.client or not self.client.is_connected:
            logger.error("Not connected to device")
            return False

        try:
            # Clear previous response data
            if wait_response:
                self.response_data.clear()

            # Check packet size - ensure it fits in our MTU
            packet = struct.pack('B', cmd) + data
            if len(packet) > self.max_chunk_size + 1:  # +1 for command byte
                logger.error(f"Packet too large: {len(packet)} bytes > {self.max_chunk_size + 1}")
                return False

            # Send command with retry logic for critical commands
            max_retries = 3 if wait_response else 1
            for attempt in range(max_retries):
                try:
                    # Always use write-with-response for flow control
                    # This prevents BLE queue overflow that causes disconnection
                    # Slightly slower but much more reliable
                    await self.client.write_gatt_char(EPD_CHAR_UUID, packet, response=True)
                    break
                except Exception as e:
                    if attempt == max_retries - 1:
                        raise e
                    logger.warning(f"Send attempt {attempt + 1} failed: {e}")
                    await asyncio.sleep(0.05 * (attempt + 1))

            # Wait for response if requested
            if wait_response:
                for _ in range(50):  # Wait up to 5 seconds
                    if self.response_data:
                        return True
                    await asyncio.sleep(0.1)
                logger.warning("No response received")
                return False

            return True

        except Exception as e:
            logger.error(f"Failed to send command {cmd}: {e}")
            return False
    
    async def auto_detect_display(self, timeout: float = 5.0) -> bool:
        """Auto-detect display type using GET_CONFIG command"""
        if not await self.send_command(EPD_CMD_GET_CONFIG, wait_response=True):
            logger.warning("Failed to get device config")
            # Try to detect from device name
            if self.device_address:
                # Scan for device name
                try:
                    from bleak import BleakScanner
                    devices = await BleakScanner.discover(timeout=2, return_adv=True)
                    for device, adv_data in devices.values():
                        if device.address == self.device_address:
                            device_name = device.name or ""
                            logger.info(f"Device name: {device_name}")
                            # Check if name contains hints about display type
                            if "2IN13" in device_name.upper() or "213" in device_name:
                                logger.info("Detected 2.13\" display from device name")
                                self.display_config = DISPLAY_2IN13
                                return True
                            elif "4IN2" in device_name.upper() or "42" in device_name or "SORAFREE" in device_name.upper():
                                logger.info("Detected 4.2\" display from device name")
                                self.display_config = DISPLAY_4IN2
                                return True
                            break
                except Exception as e:
                    logger.debug(f"Could not rescan for device name: {e}")

            # Default to 2.13" if detection fails (more common default)
            logger.warning("Could not auto-detect display type, defaulting to 2.13\" display")
            logger.warning("Use --display-type argument to override if this is incorrect")
            self.display_config = DISPLAY_2IN13
            return True

        logger.debug(f"Config response data: {len(self.response_data)} bytes: {self.response_data.hex()}")

        if len(self.response_data) >= 18:
            # Parse new config structure (18 bytes):
            # mosi_pin, sclk_pin, cs_pin, dc_pin, rst_pin, busy_pin, bs_pin, driver_id, wakeup_pin, led_pin,
            # width (uint16), height (uint16), colors, support_lut, support_partial, reserved
            config = struct.unpack('<BBBBBBBBBBHHBBBB', self.response_data[:18])
            driver_id = config[7]
            width = config[10]
            height = config[11]
            colors = config[12]
            support_lut = config[13]
            support_partial = config[14]

            logger.info(f"Device config - Driver ID: {driver_id}, Width: {width}, Height: {height}, Colors: {colors}")
            logger.info(f"  Capabilities - LUT: {support_lut}, Partial: {support_partial}")

            # For 2.13" display, treat as landscape on client side (swap width/height)
            # Client uses 250x128, then rotates 90° before sending to firmware as 128x250
            if driver_id == 2:  # EPD_DRIVER_2IN13
                display_width = height  # 250
                display_height = width  # 128
                logger.info(f"2.13\" display: Using landscape orientation (client: {display_width}x{display_height})")
            else:
                display_width = width
                display_height = height

            # Use config data from firmware
            self.display_config = {
                'width': display_width,
                'height': display_height,
                'colors': colors,
                'support_lut': support_lut,
                'support_partial': support_partial,
                'driver_id': driver_id,
                'hw_width': width,    # Actual hardware width (for rotation)
                'hw_height': height,  # Actual hardware height (for rotation)
                'name': f'{display_width}x{display_height} EPD ({"BWR" if colors >= 3 else "BW"})'
            }

            logger.info(f"Detected display from config: {self.display_config['name']}")
            return True
        elif len(self.response_data) >= 10:
            # Fallback: Parse old config structure (10 bytes) for backward compatibility
            config = struct.unpack('<BBBBBBBBBB', self.response_data[:10])
            driver_id = config[7]

            logger.warning("Received old config format (10 bytes), using defaults")
            logger.info(f"Device config - Driver ID: {driver_id}, CS:{config[2]}, DC:{config[3]}, RST:{config[4]}, BUSY:{config[5]}")

            # EPD_DRIVER_4IN2B_V2 = 1, EPD_DRIVER_2IN13 = 2
            if driver_id == 2:  # EPD_DRIVER_2IN13
                self.display_config = DISPLAY_2IN13
                logger.info("Detected 2.13\" SSD1680 display")
            elif driver_id == 1:  # EPD_DRIVER_4IN2B_V2
                self.display_config = DISPLAY_4IN2
                logger.info("Detected 4.2\" SSD1619 display")
            else:
                logger.warning(f"Unknown driver ID {driver_id}, defaulting to 2.13\"")
                self.display_config = DISPLAY_2IN13

            return True

        logger.warning("Invalid config response, defaulting to 2.13\" display")
        self.display_config = DISPLAY_2IN13
        return True
    
    async def initialize_display(self) -> bool:
        """Initialize the EPD display"""
        logger.info("Initializing display...")
        
        if not await self.send_command(EPD_CMD_INIT):
            return False
        
        # Wait for initialization
        await asyncio.sleep(2)
        return True
    
    async def clear_display(self) -> bool:
        """Clear the display"""
        logger.info("Clearing display...")
        return await self.send_command(EPD_CMD_CLEAR)
    
    async def update_display(self) -> bool:
        """Update/refresh the display"""
        logger.info("Updating display...")
        return await self.send_command(EPD_CMD_DISPLAY)
    
    async def sleep_display(self) -> bool:
        """Put display to sleep"""
        logger.info("Putting display to sleep...")
        return await self.send_command(EPD_CMD_SLEEP)

    async def draw(self, color: int = EPD_DRAW_BW, mode: int = EPD_DRAW_FULL, use_lut: int = EPD_DRAW_NO_LUT) -> bool:
        """Send EPD_CMD_DRAW command (new high-level protocol)"""
        logger.info(f"Draw command: color={'BW' if color == EPD_DRAW_BW else 'RED'}, mode={'FULL' if mode == EPD_DRAW_FULL else 'PARTIAL'}, lut={'LUT' if use_lut else 'NO_LUT'}")
        return await self.send_command(EPD_CMD_DRAW, bytes([color, mode, use_lut]))
    
    def create_text_image(self, text: str, font_size: int = 24) -> Image.Image:
        """Create an image with text for the current display (supports multiline text)"""
        if not self.display_config:
            raise ValueError("Display not configured")
        
        width = self.display_config['width']
        height = self.display_config['height']
        
        # Create image (1-bit for now)
        image = Image.new('1', (width, height), 1)  # White background
        draw = ImageDraw.Draw(image)
        
        # Try to load YuWei font for Chinese support
        font = self.get_yuwei_font(font_size)
        
        # Split text into lines
        lines = text.split('\n')
        
        # Calculate line dimensions and spacing
        line_heights = []
        line_widths = []
        
        for line in lines:
            try:
                bbox = draw.textbbox((0, 0), line, font=font)
                line_width = bbox[2] - bbox[0]
                line_height = bbox[3] - bbox[1]
            except AttributeError:
                # Fallback for older Pillow versions
                line_width, line_height = draw.textsize(line, font=font)
            
            line_widths.append(line_width)
            line_heights.append(line_height)
        
        # Calculate total text dimensions
        max_line_width = max(line_widths) if line_widths else 0
        total_height = sum(line_heights) + (len(lines) - 1) * (font_size // 4)  # Add line spacing
        
        # Calculate starting position (center the text block)
        start_x = (width - max_line_width) // 2
        start_y = (height - total_height) // 2
        
        # Draw each line
        current_y = start_y
        for i, line in enumerate(lines):
            if line.strip():  # Only draw non-empty lines
                # Center each line horizontally
                line_x = (width - line_widths[i]) // 2
                draw.text((line_x, current_y), line, font=font, fill=0)
            
            # Move to next line position
            current_y += line_heights[i] + (font_size // 4)  # Add line spacing
        
        return image
    
    def get_system_font(self, size: int = 24, bold: bool = True) -> ImageFont.FreeTypeFont:
        """Get system default font for markdown rendering (English/Chinese) - defaults to bold"""
        # System font search paths in order of preference (prioritize BOLD CJK fonts)
        if bold:
            font_paths = [
                # Noto CJK Bold fonts (best for markdown headers and emphasis)
                "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
                "/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", 
                "/usr/share/fonts/truetype/noto-cjk/NotoSansCJK-Bold.ttc",
                "/usr/share/fonts/truetype/noto-cjk/NotoSerifCJK-Bold.ttc",
                
                # Bold system fonts
                "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
                "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
                
                # Windows bold fonts
                "/Windows/Fonts/arialbd.ttf",
                "/Windows/Fonts/simsunb.ttf",
                
                # Fallback to regular if bold not available
                "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
                "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc", 
                "/usr/share/fonts/truetype/noto-cjk/NotoSansCJK-Regular.ttc",
                "/usr/share/fonts/truetype/noto-cjk/NotoSerifCJK-Regular.ttc",
                
                # System-wide Chinese fonts
                "/usr/share/fonts/truetype/tw-kai/TW-Kai.ttf",
                "/usr/share/fonts/TTF/TW-Kai.ttf", 
                "/System/Library/Fonts/STKaiti.ttc",  # macOS
                
                # Alternative Chinese fonts
                "/usr/share/fonts/truetype/arphic/ukai.ttc",
                "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
                "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
                
                # Regular fallbacks
                "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/TTF/DejaVuSans.ttf",
                "/Windows/Fonts/simsun.ttc",
                "/Windows/Fonts/arial.ttf",
            ]
        else:
            # Regular font paths (for when bold=False is explicitly requested)
            font_paths = [
                "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
                "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc", 
                "/usr/share/fonts/truetype/noto-cjk/NotoSansCJK-Regular.ttc",
                "/usr/share/fonts/truetype/noto-cjk/NotoSerifCJK-Regular.ttc",
                "/usr/share/fonts/truetype/tw-kai/TW-Kai.ttf",
                "/usr/share/fonts/TTF/TW-Kai.ttf", 
                "/System/Library/Fonts/STKaiti.ttc",
                "/usr/share/fonts/truetype/arphic/ukai.ttc",
                "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
                "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
                "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
                "/usr/share/fonts/TTF/DejaVuSans.ttf",
                "/Windows/Fonts/simsun.ttc",
                "/Windows/Fonts/arial.ttf",
            ]
        
        for font_path in font_paths:
            try:
                if os.path.exists(font_path):
                    font = ImageFont.truetype(font_path, size)
                    logger.debug(f"Using system font: {os.path.basename(font_path)} (size: {size}px)")
                    return font
            except Exception as e:
                continue
        
        # Final fallback to default font
        logger.warning(f"Using default font (size: {size}px) for markdown rendering")
        return ImageFont.load_default()
    
    def get_yuwei_font(self, size: int = 24) -> ImageFont.FreeTypeFont:
        """Get YuWeiShuFaXingShuFanTi font with fallback options"""
        # Font search paths in order of preference
        font_paths = [
            # Primary font - YuWeiShuFaXingShuFanTi
            os.path.join(os.path.dirname(__file__), "fonts", "YuWeiShuFaXingShuFanTi", "YuWeiShuFaXingShuFanTi-1.ttf"),
            
            # Alternative YuWei font variants
            os.path.join(os.path.dirname(__file__), "fonts", "YuWeiShuFaXingShuFanTi-1.ttf"),
            os.path.join(os.path.dirname(__file__), "fonts", "YuWeiShuFaXingShuFanTi.ttf"),
            
            # TW-Kai fonts (fallback)
            os.path.join(os.path.dirname(__file__), "fonts", "TW-Kai.ttf"),
            os.path.join(os.path.dirname(__file__), "fonts", "TW-Kai-Ext-B.ttf"),
            
            # System-wide Chinese fonts
            "/usr/share/fonts/truetype/tw-kai/TW-Kai.ttf",
            "/usr/share/fonts/TTF/TW-Kai.ttf",
            "/System/Library/Fonts/STKaiti.ttc",  # macOS
            
            # Alternative Chinese fonts
            "/usr/share/fonts/truetype/arphic/ukai.ttc",
            "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
            "/usr/share/fonts/truetype/noto-cjk/NotoSerifCJK-Regular.ttc",
            "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.otf",
            
            # Fallback to common fonts
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
        
        for font_path in font_paths:
            try:
                if os.path.exists(font_path):
                    font = ImageFont.truetype(font_path, size)
                    logger.debug(f"Using font: {os.path.basename(font_path)} (size: {size}px)")
                    return font
            except Exception as e:
                continue
        
        # Final fallback to default font
        logger.warning(f"Using default font (size: {size}px) - Chinese characters may not display correctly")
        return ImageFont.load_default()
    
    def image_to_bytes(self, image: Image.Image) -> bytes:
        """Convert PIL image to bytes for EPD (black/white only)"""
        if not self.display_config:
            raise ValueError("Display not configured")

        width = self.display_config['width']
        height = self.display_config['height']

        # Resize image if needed
        if image.size != (width, height):
            image = image.resize((width, height), Image.Resampling.LANCZOS)

        # For 2.13" display: rotate 90° clockwise (landscape to portrait)
        # Client creates 250x128 image, rotate to 128x250 for firmware
        if self.display_config.get('driver_id') == 2:  # EPD_DRIVER_2IN13
            image = image.rotate(-90, expand=True)  # -90 = clockwise
            logger.debug(f"Rotated image 90° clockwise for 2.13\" display: {image.size}")
            # Update dimensions after rotation
            width = self.display_config['hw_width']   # 128
            height = self.display_config['hw_height']  # 250

        # Convert to 1-bit if needed
        if image.mode != '1':
            image = image.convert('1')

        # Convert to bytes (EPD format) with SORAFREE inversion
        data = []
        for y in range(height):
            for x in range(0, width, 8):
                byte = 0
                for bit in range(8):
                    if x + bit < width:
                        pixel = image.getpixel((x + bit, y))
                        if pixel == 0:  # Black pixel
                            byte |= (1 << (7 - bit))
                # Invert byte for SORAFREE (inverted color logic)
                data.append(~byte & 0xFF)

        return bytes(data)
    
    def image_to_bwr_bytes(self, image: Image.Image):
        """Convert color PIL image to separate B/W and Red bytes for EPD"""
        if not self.display_config:
            raise ValueError("Display not configured")

        width = self.display_config['width']
        height = self.display_config['height']

        # Resize image if needed
        if image.size != (width, height):
            image = image.resize((width, height), Image.Resampling.LANCZOS)

        # For 2.13" display: rotate 90° clockwise (landscape to portrait)
        # Client creates 250x128 image, rotate to 128x250 for firmware
        if self.display_config.get('driver_id') == 2:  # EPD_DRIVER_2IN13
            image = image.rotate(-90, expand=True)  # -90 = clockwise
            logger.debug(f"Rotated image 90° clockwise for 2.13\" display: {image.size}")
            # Update dimensions after rotation
            width = self.display_config['hw_width']   # 128
            height = self.display_config['hw_height']  # 250

        # Convert to RGB for color analysis
        if image.mode != 'RGB':
            image = image.convert('RGB')
        
        bw_data = []
        red_data = []
        
        for y in range(height):
            for x in range(0, width, 8):
                bw_byte = 0
                red_byte = 0
                
                for bit in range(8):
                    if x + bit < width:
                        r, g, b = image.getpixel((x + bit, y))
                        
                        # Detect red pixels (high red, low green/blue)
                        is_red = (r > 128 and g < 64 and b < 64)
                        
                        # Detect black pixels (all components low)
                        is_black = (r < 64 and g < 64 and b < 64)
                        
                        # Set bits for B/W channel (black pixels)
                        if is_black and not is_red:
                            bw_byte |= (1 << (7 - bit))
                        
                        # Set bits for red channel (red pixels)
                        if is_red:
                            red_byte |= (1 << (7 - bit))
                
                # Invert bytes for SORAFREE (inverted color logic)
                bw_data.append(~bw_byte & 0xFF)
                red_data.append(~red_byte & 0xFF)
        
        return bytes(bw_data), bytes(red_data)
    
    def parse_markdown_text(self, markdown_text: str) -> List[dict]:
        """Parse markdown text into styled text elements"""
        elements = []
        lines = markdown_text.split('\n')
        
        for line in lines:
            line = line.strip()
            if not line:
                elements.append({'text': '', 'type': 'empty', 'size': 12})
                continue
            
            # Headers
            if line.startswith('# '):
                elements.append({'text': line[2:], 'type': 'h1', 'size': 32, 'bold': True})
            elif line.startswith('## '):
                elements.append({'text': line[3:], 'type': 'h2', 'size': 28, 'bold': True})
            elif line.startswith('### '):
                elements.append({'text': line[4:], 'type': 'h3', 'size': 24, 'bold': True})
            elif line.startswith('#### '):
                elements.append({'text': line[5:], 'type': 'h4', 'size': 20, 'bold': True})
            
            # Bold text **text**
            elif '**' in line:
                # Simple bold parsing (can be enhanced)
                text = re.sub(r'\*\*(.*?)\*\*', r'\1', line)
                elements.append({'text': text, 'type': 'bold', 'size': 18, 'bold': True})
            
            # Italic text *text* 
            elif '*' in line and not line.startswith('*'):
                text = re.sub(r'\*(.*?)\*', r'\1', line)
                elements.append({'text': text, 'type': 'italic', 'size': 18, 'italic': True})
            
            # Lists
            elif line.startswith('- ') or line.startswith('* '):
                elements.append({'text': '• ' + line[2:], 'type': 'list', 'size': 18})
            elif re.match(r'^\d+\. ', line):
                elements.append({'text': line, 'type': 'list', 'size': 18})
            
            # Code blocks ```
            elif line.startswith('```'):
                elements.append({'text': line[3:], 'type': 'code', 'size': 16, 'mono': True})
            
            # Inline code `text`
            elif '`' in line:
                text = re.sub(r'`(.*?)`', r'\1', line)
                elements.append({'text': text, 'type': 'code', 'size': 16, 'mono': True})
            
            # Regular paragraph
            else:
                elements.append({'text': line, 'type': 'paragraph', 'size': 18})
        
        return elements
    
    def create_markdown_image(self, markdown_file: str) -> Image.Image:
        """Create an image from markdown file content for the current display"""
        if not self.display_config:
            raise ValueError("Display not configured")
        
        # Read markdown file
        try:
            with open(markdown_file, 'r', encoding='utf-8') as f:
                markdown_text = f.read()
        except Exception as e:
            raise ValueError(f"Failed to read markdown file: {e}")
        
        width = self.display_config['width']
        height = self.display_config['height']
        
        # Create image with white background
        image = Image.new('RGB', (width, height), 'white')
        draw = ImageDraw.Draw(image)
        
        # Parse markdown into elements
        elements = self.parse_markdown_text(markdown_text)
        
        # Render elements
        current_y = 20  # Start with top margin
        line_spacing = 5
        
        for element in elements:
            if element['type'] == 'empty':
                current_y += element['size']
                continue
            
            text = element['text']
            font_size = element['size']
            
            # Get system font for this element (bold by default for markdown)
            # Use regular font only for code elements
            use_bold = element['type'] != 'code'
            font = self.get_system_font(font_size, bold=use_bold)
            
            # Handle text that might be too wide
            max_width = width - 40  # Leave margins
            words = text.split()
            lines = []
            current_line = ""
            
            for word in words:
                test_line = current_line + (" " if current_line else "") + word
                try:
                    bbox = draw.textbbox((0, 0), test_line, font=font)
                    test_width = bbox[2] - bbox[0]
                except AttributeError:
                    test_width, _ = draw.textsize(test_line, font=font)
                
                if test_width <= max_width:
                    current_line = test_line
                else:
                    if current_line:
                        lines.append(current_line)
                        current_line = word
                    else:
                        lines.append(word)  # Single word too long
            
            if current_line:
                lines.append(current_line)
            
            # Draw each line
            for line in lines:
                if current_y + font_size > height - 20:  # Check if we exceed page
                    break
                
                # Center headers, left-align others
                if element['type'].startswith('h'):
                    try:
                        bbox = draw.textbbox((0, 0), line, font=font)
                        text_width = bbox[2] - bbox[0]
                    except AttributeError:
                        text_width, _ = draw.textsize(line, font=font)
                    x = (width - text_width) // 2
                else:
                    x = 20  # Left margin
                
                # Determine color (black for most, could add red for emphasis)
                color = 'black'
                if element['type'] in ['h1', 'h2']:
                    color = 'red'  # Make main headers red for EPD
                
                draw.text((x, current_y), line, font=font, fill=color)
                current_y += font_size + line_spacing
            
            # Add extra spacing after headers
            if element['type'].startswith('h'):
                current_y += 10
            elif element['type'] == 'paragraph':
                current_y += 5
        
        return image
    
    async def send_bw_register_command(self) -> bool:
        """Send EPD_COLOR_MODE_CMD for black/white data before register selection"""
        return await self.send_command(EPD_CMD_SEND_COMMAND, bytes([EPD_COLOR_MODE_CMD_BW]))
    
    async def send_red_register_command(self) -> bool:
        """Send EPD_COLOR_MODE_CMD for red data before register selection"""
        return await self.send_command(EPD_CMD_SEND_COMMAND, bytes([EPD_COLOR_MODE_CMD_RED]))
    
    async def send_image_data_direct(self, image_data: bytes, chunk_size: int = 16, conservative_timing: bool = True, is_red_data: bool = False) -> bool:
        """Send image data directly without color mode commands (use after send_bw_register_command or send_red_register_command)"""
        logger.info(f"Sending {len(image_data)} bytes of image data directly...")
        
        # Start with smaller chunks to avoid ATT errors
        # nRF52 with S112 SoftDevice has limited ATT MTU
        actual_chunk_size = min(chunk_size, self.max_chunk_size)  # Use negotiated MTU
        total_chunks = (len(image_data) + actual_chunk_size - 1) // actual_chunk_size
        
        timing_mode = "conservative" if conservative_timing else "fast"
        data_type = "RED" if is_red_data else "B/W"
        logger.info(f"Using chunk size: {actual_chunk_size} bytes, total chunks: {total_chunks}, timing: {timing_mode}, data: {data_type}")
        
        failed_attempts = 0
        max_failures = 3
        
        for i in range(0, len(image_data), actual_chunk_size):
            chunk = image_data[i:i+actual_chunk_size]
            chunk_num = i // actual_chunk_size + 1
            
            # Retry mechanism for failed chunks
            # Use write-with-response for automatic BLE flow control
            success = False
            for attempt in range(max_failures):
                try:
                    if await self.send_command(EPD_CMD_SEND_DATA, chunk, use_response=True):
                        success = True
                        break
                    else:
                        logger.warning(f"Chunk {chunk_num} attempt {attempt + 1} failed")
                        await asyncio.sleep(0.2 * (attempt + 1))  # Longer progressive delay
                except Exception as e:
                    logger.warning(f"Chunk {chunk_num} attempt {attempt + 1} error: {e}")
                    await asyncio.sleep(0.2 * (attempt + 1))
            
            if not success:
                logger.error(f"Failed to send chunk {chunk_num}/{total_chunks} after {max_failures} attempts")
                failed_attempts += 1
                if failed_attempts > 5:  # Allow some failures but not too many
                    logger.error("Too many failed chunks, aborting transmission")
                    return False
            
            if chunk_num % 50 == 0:
                logger.info(f"Sent chunk {chunk_num}/{total_chunks} (failed: {failed_attempts}) [{data_type}]")
            
            # Extra verification for RED data
            if is_red_data and chunk_num % 100 == 0:
                logger.info(f"RED data progress: {chunk_num}/{total_chunks} chunks sent")
            
            # Small delay between chunks for firmware processing
            # Write-with-response provides automatic flow control, but we still need
            # delays for firmware to write data to SPI display
            # Larger chunks need proportionally longer delays
            if actual_chunk_size > 100:
                # Very large chunks (200+ bytes) - need substantial processing time
                if is_red_data:
                    base_delay = 0.10  # 100ms for large RED chunks
                    failure_penalty = 0.05 * failed_attempts
                else:
                    base_delay = 0.08  # 80ms for large B/W chunks
                    failure_penalty = 0.03 * failed_attempts
            elif actual_chunk_size > 50:
                # Medium chunks (50-100 bytes)
                if is_red_data:
                    base_delay = 0.05  # 50ms for medium RED chunks
                    failure_penalty = 0.03 * failed_attempts
                else:
                    base_delay = 0.04  # 40ms for medium B/W chunks
                    failure_penalty = 0.02 * failed_attempts
            else:
                # Small chunks (<50 bytes)
                if is_red_data:
                    base_delay = 0.01 if conservative_timing else 0.005
                    failure_penalty = 0.02 * failed_attempts if conservative_timing else 0.01 * failed_attempts
                else:
                    base_delay = 0.005 if conservative_timing else 0.002
                    failure_penalty = 0.01 * failed_attempts if conservative_timing else 0.005 * failed_attempts

            total_delay = base_delay + failure_penalty
            await asyncio.sleep(total_delay)
        
        if failed_attempts > 0:
            logger.warning(f"Image data sent with {failed_attempts} failed chunks")
        else:
            logger.info("Image data sent successfully")
        
        return True
    
    async def send_image_data(self, image_data: bytes, chunk_size: int = 16) -> bool:
        """Send image data to EPD in chunks with flow control"""
        # This method is kept for backward compatibility but should not be used
        # with the new EPD_COLOR_MODE_CMD approach
        return await self.send_image_data_direct(image_data, chunk_size)
    
    async def display_text(self, text: str, font_size: int = 24) -> bool:
        """Display text on EPD"""
        try:
            # Create image with text
            image = self.create_text_image(text, font_size)

            # Convert to bytes
            image_data = self.image_to_bytes(image)

            # Initialize display
            if not await self.initialize_display():
                return False

            # Clear display
            if not await self.clear_display():
                return False

            # Wait 15 seconds after clear for display to fully refresh
            logger.info("Waiting 15 seconds for clear operation to complete...")
            await asyncio.sleep(15)

            # Use new EPD_CMD_DRAW protocol
            logger.info("Using EPD_CMD_DRAW for B/W data...")
            if not await self.draw(color=EPD_DRAW_BW, mode=EPD_DRAW_FULL, use_lut=EPD_DRAW_NO_LUT):
                return False

            # Send B/W data
            if not await self.send_image_data_direct(image_data, chunk_size=self.max_chunk_size, conservative_timing=True):
                return False

            # Only send RED channel for 3-color displays
            if self.display_config['colors'] >= 3:
                logger.info("Using EPD_CMD_DRAW for RED data...")
                if not await self.draw(color=EPD_DRAW_RED, mode=EPD_DRAW_FULL, use_lut=EPD_DRAW_NO_LUT):
                    return False

                # Send clear red data (0xFF = no red pixels)
                red_data = bytes([0xFF] * len(image_data))
                if not await self.send_image_data_direct(red_data, chunk_size=self.max_chunk_size, conservative_timing=True, is_red_data=True):
                    return False
            else:
                logger.info("Skipping RED channel (2-color display)")

            # Update display
            if not await self.update_display():
                return False

            logger.info("Text displayed successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to display text: {e}")
            return False
    
    async def display_image(self, image_path: str) -> bool:
        """Display image from file on EPD with proper color separation"""
        try:
            # Load image
            image = Image.open(image_path)
            logger.info(f"Loaded image: {image.size}, mode: {image.mode}")

            # Initialize display
            if not await self.initialize_display():
                return False

            # Clear display
            if not await self.clear_display():
                return False

            # Wait 15 seconds after clear for display to fully refresh
            logger.info("Waiting 15 seconds for clear operation to complete...")
            await asyncio.sleep(15)

            # Check if display supports color
            if self.display_config['colors'] >= 3:
                # Convert to B/W and Red bytes for 3-color displays
                bw_data, red_data = self.image_to_bwr_bytes(image)
                logger.info(f"Processed image: B/W={len(bw_data)} bytes, Red={len(red_data)} bytes")

                # Count red pixels for debugging
                red_pixel_count = sum(1 for b in red_data if b != 0xFF)
                logger.info(f"Red channel has {red_pixel_count} non-white bytes (red pixels detected)")

                # Use new EPD_CMD_DRAW protocol for B/W
                logger.info("Using EPD_CMD_DRAW for B/W data...")
                if not await self.draw(color=EPD_DRAW_BW, mode=EPD_DRAW_FULL, use_lut=EPD_DRAW_NO_LUT):
                    return False

                # Send B/W data
                if not await self.send_image_data_direct(bw_data, chunk_size=self.max_chunk_size, conservative_timing=True):
                    return False

                # Use new EPD_CMD_DRAW protocol for RED
                logger.info("Using EPD_CMD_DRAW for RED data...")
                if not await self.draw(color=EPD_DRAW_RED, mode=EPD_DRAW_FULL, use_lut=EPD_DRAW_NO_LUT):
                    return False

                # Send RED data
                if not await self.send_image_data_direct(red_data, chunk_size=self.max_chunk_size, conservative_timing=True, is_red_data=True):
                    return False
            else:
                # 2-color display - B/W only
                bw_data = self.image_to_bytes(image)
                logger.info(f"Processed image: B/W={len(bw_data)} bytes (2-color display)")

                # Use new EPD_CMD_DRAW protocol
                logger.info("Using EPD_CMD_DRAW for B/W data...")
                if not await self.draw(color=EPD_DRAW_BW, mode=EPD_DRAW_FULL, use_lut=EPD_DRAW_NO_LUT):
                    return False

                # Send B/W data
                if not await self.send_image_data_direct(bw_data, chunk_size=self.max_chunk_size, conservative_timing=True):
                    return False

                logger.info("Skipping RED channel (2-color display)")

            # Update display
            if not await self.update_display():
                return False

            logger.info(f"Image {image_path} displayed successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to display image: {e}")
            return False
    
    async def display_markdown(self, markdown_file: str) -> bool:
        """Display markdown file content on EPD with proper color separation"""
        try:
            # Create image from markdown
            image = self.create_markdown_image(markdown_file)
            logger.info(f"Created markdown image: {image.size}, mode: {image.mode}")

            # Initialize display
            if not await self.initialize_display():
                return False

            # Clear display
            if not await self.clear_display():
                return False

            # Wait 15 seconds after clear for display to fully refresh
            logger.info("Waiting 15 seconds for clear operation to complete...")
            await asyncio.sleep(15)

            # Check if display supports color
            if self.display_config['colors'] >= 3:
                # Convert to B/W and Red bytes for 3-color displays
                bw_data, red_data = self.image_to_bwr_bytes(image)
                logger.info(f"Processed markdown: B/W={len(bw_data)} bytes, Red={len(red_data)} bytes")

                # Count red pixels for debugging
                red_pixel_count = sum(1 for b in red_data if b != 0xFF)
                logger.info(f"Red channel has {red_pixel_count} non-white bytes (red pixels detected)")

                # Send B/W channel using new draw command
                logger.info("Sending B/W channel...")
                if not await self.draw(color=EPD_DRAW_BW, mode=EPD_DRAW_FULL, use_lut=EPD_DRAW_NO_LUT):
                    return False

                # Send B/W data directly with optimized timing
                if not await self.send_image_data_direct(bw_data, chunk_size=self.max_chunk_size, conservative_timing=True):
                    return False

                # Send RED channel using new draw command
                logger.info("Sending RED channel...")
                if not await self.draw(color=EPD_DRAW_RED, mode=EPD_DRAW_FULL, use_lut=EPD_DRAW_NO_LUT):
                    return False

                # Send red data with RED-specific timing
                if not await self.send_image_data_direct(red_data, chunk_size=self.max_chunk_size, conservative_timing=True, is_red_data=True):
                    return False
            else:
                # 2-color display - B/W only
                bw_data = self.image_to_bytes(image)
                logger.info(f"Processed markdown: B/W={len(bw_data)} bytes (2-color display)")

                # Send B/W channel using new draw command
                logger.info("Sending B/W channel...")
                if not await self.draw(color=EPD_DRAW_BW, mode=EPD_DRAW_FULL, use_lut=EPD_DRAW_NO_LUT):
                    return False

                # Send B/W data directly
                if not await self.send_image_data_direct(bw_data, chunk_size=self.max_chunk_size, conservative_timing=True):
                    return False

                logger.info("Skipping RED channel (2-color display)")

            # Update display
            if not await self.update_display():
                return False

            logger.info(f"Markdown file {markdown_file} displayed successfully")
            return True

        except Exception as e:
            logger.error(f"Failed to display markdown: {e}")
            return False

async def test_sorafree_4in2():
    """Test function for SORAFREE 4.2\" device"""
    client = EPDClient()
    
    try:
        # Connect to device
        if not await client.scan_and_connect():
            print("Failed to connect to EPD device")
            return
        
        # Test text display
        print("Displaying test text...")
        await client.display_text("Hello SORAFREE 4.2\"!", font_size=32)
        
        # Wait a bit
        await asyncio.sleep(3)
        
        # Test another text
        print("Displaying another text...")
        await client.display_text("BLE Connection\\nWorking!", font_size=24)
        
    except KeyboardInterrupt:
        print("Interrupted by user")
    
    finally:
        await client.disconnect()

async def main():
    parser = argparse.ArgumentParser(description="EPD BLE Client")
    parser.add_argument("--text", help="Text to display")
    parser.add_argument("--image", help="Image file to display")
    parser.add_argument("--markdown", help="Markdown file to render and display")
    parser.add_argument("--clear", action="store_true", help="Clear display")
    parser.add_argument("--test", action="store_true", help="Run test for SORAFREE 4.2\"")
    parser.add_argument("--font-size", type=int, default=24, help="Font size")
    
    args = parser.parse_args()
    
    if args.test:
        await test_sorafree_4in2()
        return
    
    if not args.text and not args.image and not args.markdown and not args.clear:
        parser.print_help()
        return
    
    client = EPDClient()
    
    try:
        # Connect to device
        if not await client.scan_and_connect():
            print("Failed to connect to EPD device")
            return
        
        if args.clear:
            await client.initialize_display()
            await client.clear_display()
            # No update_display() needed - clear command includes display update
        elif args.text:
            await client.display_text(args.text, args.font_size)
        elif args.image:
            await client.display_image(args.image)
        elif args.markdown:
            await client.display_markdown(args.markdown)
        
        print("Operation completed successfully!")
        
    except KeyboardInterrupt:
        print("Interrupted by user")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        await client.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
