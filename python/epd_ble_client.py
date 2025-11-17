#!/usr/bin/env python3
"""
EPD BLE Client for nRF52 devices
Supports both 2.13" (red-black-white) and 4.2" (black-white) displays
"""

import asyncio
import logging
import struct
import time
import argparse
import os
from typing import Optional, Tuple, List
from PIL import Image, ImageDraw, ImageFont

try:
    from bleak import BleakClient, BleakScanner
except ImportError as e:
    print(f"Error: Required module not found: {e}")
    print("Install with: pip install bleak pillow")
    sys.exit(1)

# BLE service and characteristic UUIDs
EPD_SERVICE_UUID = "625c3622-d828-918d-fb46-b6c11c675aec"
EPD_CHAR_UUID = "625c3623-d828-918d-fb46-b6c11c675aec"

# EPD Commands (from firmware)
EPD_CMD_SET_PINS = 0x00
EPD_CMD_INIT = 0x01
EPD_CMD_CLEAR = 0x02
EPD_CMD_SEND_COMMAND = 0x03
EPD_CMD_SEND_DATA = 0x04
EPD_CMD_DISPLAY = 0x05
EPD_CMD_SLEEP = 0x06
EPD_CMD_GET_CONFIG = 0x07

# EPD Color Mode Commands (from firmware EPD_ble.h)
EPD_COLOR_MODE_CMD_BW = 16   # For black/white data (register 0x24)
EPD_COLOR_MODE_CMD_RED = 19  # For red data (register 0x26)

# Display configurations
DISPLAY_2IN13 = {
    'width': 250,
    'height': 122,
    'colors': 3,  # black, white, red
    'name': '2.13" SSD1680'
}

DISPLAY_4IN2 = {
    'width': 400,
    'height': 300,
    'colors': 2,  # black, white only
    'name': '4.2" SSD1619'
}

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class EPDClient:
    """BLE client for nRF52 EPD device"""
    
    def __init__(self, device_name: str = "NRF_EPD", display_type: Optional[str] = None):
        self.device_name = device_name
        self.display_type = display_type
        self.display_config = None
        self.auto_detected = False
        self.peripheral = None
        self.characteristic = None
        self.delegate = BLENotificationDelegate()
        self.max_chunk_size = 240  # Conservative MTU size
        
        # Set initial config if display type specified
        if display_type:
            self.display_config = DISPLAY_CONFIGS[display_type]
        
    def scan_and_connect(self, timeout: float = 10.0) -> bool:
        """Scan for and connect to EPD device"""
        print(f"Scanning for {self.device_name} device...")
        
        scanner = Scanner()
        devices = scanner.scan(timeout)
        
        target_device = None
        for dev in devices:
            print(f"Found device: {dev.addr} ({dev.addrType}), RSSI={dev.rssi} dB")
            for (adtype, desc, value) in dev.getScanData():
                if desc == "Complete Local Name" and value == self.device_name:
                    target_device = dev
                    break
        
        if not target_device:
            print(f"Device {self.device_name} not found")
            return False
        
        print(f"Connecting to {target_device.addr}...")
        try:
            self.peripheral = Peripheral(target_device.addr)
            self.peripheral.setDelegate(self.delegate)
            
            # Get service and characteristic
            service = self.peripheral.getServiceByUUID(SERVICE_UUID)
            
            # Create characteristic UUID with 0x0002
            char_uuid_bytes = list(SERVICE_UUID.binVal)
            char_uuid_bytes[2] = 0x02  # Set to 0x0002
            char_uuid_bytes[3] = 0x00
            char_uuid = UUID(bytes(char_uuid_bytes))
            
            self.characteristic = service.getCharacteristics(char_uuid)[0]
            
            # Enable notifications
            self._enable_notifications()
            
            print("Connected successfully!")
            
            # Auto-detect display configuration if not specified
            if not self.display_config:
                if self.auto_detect_display():
                    print(f"Auto-detected: {self.display_config['name']}")
                else:
                    print("Warning: Could not auto-detect display, using default 2.13\"")
                    self.display_config = DISPLAY_CONFIGS["2.13"]
            
            return True
            
        except Exception as e:
            print(f"Connection failed: {e}")
            return False
    
    def _enable_notifications(self):
        """Enable notifications for the characteristic"""
        try:
            # Find CCCD handle (usually handle + 1)
            cccd_handle = self.characteristic.getHandle() + 1
            # Enable notifications
            self.peripheral.writeCharacteristic(cccd_handle, b'\x01\x00')
            print("Notifications enabled")
        except Exception as e:
            print(f"Warning: Could not enable notifications: {e}")
    
    def disconnect(self):
        """Disconnect from device"""
        if self.peripheral:
            self.peripheral.disconnect()
            print("Disconnected")
    
    def send_command(self, command: int, data: bytes = b'') -> bool:
        """Send command to EPD device"""
        try:
            packet = struct.pack('B', command) + data
            self.characteristic.write(packet)
            time.sleep(0.1)  # Small delay between commands
            return True
        except Exception as e:
            print(f"Error sending command {command:02x}: {e}")
            return False
    
    def send_data_chunked(self, data: bytes, command: int = EPD_CMD_SEND_DATA) -> bool:
        """Send large data in chunks"""
        total_chunks = (len(data) + self.max_chunk_size - 1) // self.max_chunk_size
        
        for i in range(total_chunks):
            start_idx = i * self.max_chunk_size
            end_idx = min(start_idx + self.max_chunk_size, len(data))
            chunk = data[start_idx:end_idx]
            
            if not self.send_command(command, chunk):
                return False
            
            # Progress indicator
            progress = (i + 1) / total_chunks * 100
            print(f"\rSending data: {progress:.1f}% ({i+1}/{total_chunks})", end='')
        
        print()  # New line after progress
        return True
    
    def init_display(self) -> bool:
        """Initialize the EPD display"""
        print("Initializing display...")
        return self.send_command(EPD_CMD_INIT)
    
    def clear_display(self) -> bool:
        """Clear the EPD display"""
        print("Clearing display...")
        return self.send_command(EPD_CMD_CLEAR)
    
    def sleep_display(self) -> bool:
        """Put EPD display to sleep"""
        print("Putting display to sleep...")
        return self.send_command(EPD_CMD_SLEEP)
    
    def refresh_display(self) -> bool:
        """Refresh the EPD display"""
        print("Refreshing display...")
        return self.send_command(EPD_CMD_DISPLAY)
    
    def send_image_data(self, image_data: bytes, red_data: Optional[bytes] = None) -> bool:
        """Send image data to EPD"""
        # Send EPD_COLOR_MODE_CMD for black/white data before sending command
        if not self.send_command(EPD_CMD_SEND_COMMAND, bytes([EPD_COLOR_MODE_CMD_BW])):
            return False
        
        # Send black/white image data
        if not self.send_data_chunked(image_data):
            return False
        
        # Send red data if provided and display supports it
        if red_data and self.display_config["supports_red"]:
            # Send EPD_COLOR_MODE_CMD for red data before sending command
            if not self.send_command(EPD_CMD_SEND_COMMAND, bytes([EPD_COLOR_MODE_CMD_RED])):
                return False
            
            if not self.send_data_chunked(red_data):
                return False
        elif red_data and not self.display_config["supports_red"]:
            print("Warning: Red data provided but display doesn't support red color")
        
        return True
    
    def wait_for_completion(self, timeout: float = 10.0) -> bool:
        """Wait for command completion"""
        start_time = time.time()
        while time.time() - start_time < timeout:
            if self.peripheral.waitForNotifications(0.1):
                # Check if we got a completion notification
                pass
            time.sleep(0.1)
        return True
    
    def auto_detect_display(self, timeout: float = 5.0) -> bool:
        """Auto-detect display configuration from device"""
        try:
            print("Requesting device configuration...")
            
            # Clear any previous config data
            self.delegate.config_data = None
            
            # Send get config command
            if not self.send_command(EPD_CMD_GET_CONFIG):
                print("Failed to send config request")
                return False
            
            # Wait for config response
            start_time = time.time()
            while time.time() - start_time < timeout:
                if self.peripheral.waitForNotifications(0.1):
                    if self.delegate.config_data:
                        return self._parse_config_data(self.delegate.config_data)
                time.sleep(0.1)
            
            print("Timeout waiting for device configuration")
            return False
            
        except Exception as e:
            print(f"Error during auto-detection: {e}")
            return False
    
    def _parse_config_data(self, config_data: bytes) -> bool:
        """Parse configuration data from device"""
        try:
            if len(config_data) < 16:
                print(f"Invalid config data length: {len(config_data)}")
                return False
            
            # Parse config structure (matches epd_config_t in firmware)
            mosi_pin = config_data[0]
            sclk_pin = config_data[1]
            cs_pin = config_data[2]
            dc_pin = config_data[3]
            rst_pin = config_data[4]
            busy_pin = config_data[5]
            bs_pin = config_data[6]
            driver_id = config_data[7]
            wakeup_pin = config_data[8]
            led_pin = config_data[9]
            
            print(f"Device configuration:")
            print(f"  Driver ID: {driver_id}")
            print(f"  Pins - CS:{cs_pin}, DC:{dc_pin}, RST:{rst_pin}, BUSY:{busy_pin}")
            
            # Detect display type based on driver ID
            for display_type, config in DISPLAY_CONFIGS.items():
                if config["driver_id"] == driver_id:
                    self.display_config = config
                    self.display_type = display_type
                    self.auto_detected = True
                    return True
            
            print(f"Unknown driver ID: {driver_id}")
            return False
            
        except Exception as e:
            print(f"Error parsing config data: {e}")
            return False

def image_to_epd_data(image_path: str, display_config: dict) -> Tuple[bytes, Optional[bytes]]:
    """Convert image to EPD data format"""
    print(f"Processing image: {image_path}")
    
    try:
        # Open and process image
        img = Image.open(image_path)
        
        # Resize to display dimensions
        img = img.resize((display_config["width"], display_config["height"]), Image.LANCZOS)
        
        # Convert to RGB
        img = img.convert('RGB')
        
        # Convert to numpy array
        img_array = np.array(img)
        
        # Create black/white data
        # Convert to grayscale and threshold
        gray = np.dot(img_array, [0.299, 0.587, 0.114])
        bw_bits = (gray > 128).astype(np.uint8)
        
        # Create red data (detect red pixels) - only if display supports red
        red_bits = None
        if display_config["supports_red"]:
            red_threshold = 100
            red_mask = (img_array[:, :, 0] > red_threshold) & \
                       (img_array[:, :, 1] < red_threshold) & \
                       (img_array[:, :, 2] < red_threshold)
            red_bits = red_mask.astype(np.uint8)
        
        # Convert to EPD format (1 bit per pixel, 8 pixels per byte)
        def bits_to_bytes(bits):
            height, width = bits.shape
            bytes_per_row = (width + 7) // 8
            data = np.zeros((height, bytes_per_row), dtype=np.uint8)
            
            for y in range(height):
                for x in range(width):
                    byte_idx = x // 8
                    bit_idx = 7 - (x % 8)  # MSB first
                    if bits[y, x]:
                        data[y, byte_idx] |= (1 << bit_idx)
            
            return data.flatten().tobytes()
        
        bw_data = bits_to_bytes(bw_bits)
        red_data = None
        if red_bits is not None and np.any(red_bits):
            red_data = bits_to_bytes(red_bits)
            # Invert red data as per EPD requirements
            red_data = bytes(~b & 0xFF for b in red_data)
        
        print(f"Image processed: {len(bw_data)} bytes B/W data" + 
              (f", {len(red_data)} bytes red data" if red_data else "") +
              (f" (red not supported on {display_config['name']})" if not display_config["supports_red"] else ""))
        
        return bw_data, red_data
        
    except Exception as e:
        print(f"Error processing image: {e}")
        return b'', None

def get_yuwei_font(size: int = 24) -> ImageFont.FreeTypeFont:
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
                print(f"Using font: {os.path.basename(font_path)} (size: {size}px)")
                return font
        except Exception as e:
            continue
    
    # Final fallback to default font
    print(f"Using default font (size: {size}px)")
    return ImageFont.load_default()

def create_text_image(text: str, display_config: dict, font_size: int = 24) -> Tuple[bytes, Optional[bytes]]:
    """Create text image for EPD"""
    print(f"Creating text image: '{text}'")
    
    # Create image
    img = Image.new('RGB', (display_config["width"], display_config["height"]), 'white')
    draw = ImageDraw.Draw(img)
    
    # Get YuWei font
    font = get_yuwei_font(font_size)
    
    # Calculate text position for center alignment
    try:
        # Try newer Pillow method
        bbox = draw.textbbox((0, 0), text, font=font)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]
    except AttributeError:
        # Fallback for older Pillow versions
        text_width, text_height = draw.textsize(text, font=font)
    
    x = (display_config["width"] - text_width) // 2
    y = (display_config["height"] - text_height) // 2
    
    # Draw text
    draw.text((x, y), text, fill='black', font=font)
    
    # Save temporary image and process it
    temp_path = "/tmp/epd_text.png"
    img.save(temp_path)
    
    return image_to_epd_data(temp_path, display_config)

def main():
    parser = argparse.ArgumentParser(description="BLE EPD Client")
    parser.add_argument("image", nargs='?', help="Image file to display")
    parser.add_argument("--text", help="Text to display")
    parser.add_argument("--clear", action="store_true", help="Clear display")
    parser.add_argument("--display", choices=["2.13", "4.2"], help="Display type (auto-detected if not specified)")
    parser.add_argument("--device", default="NRF_EPD", help="Device name")
    parser.add_argument("--scan-timeout", type=float, default=10.0, help="Scan timeout")
    parser.add_argument("--font-size", type=int, default=24, help="Font size for text display (default: 24px)")
    
    args = parser.parse_args()
    
    if not args.image and not args.text and not args.clear:
        parser.print_help()
        return
    
    # Create client with auto-detection if display type not specified
    client = EPDBLEClient(args.device, args.display)
    
    try:
        # Connect to device
        if not client.scan_and_connect(args.scan_timeout):
            return
        
        # Initialize display
        if not client.init_display():
            print("Failed to initialize display")
            return
        
        time.sleep(1)  # Wait for initialization
        
        if args.clear:
            # Clear display
            if not client.clear_display():
                print("Failed to clear display")
                return
        else:
            # Process image or text
            if args.text:
                bw_data, red_data = create_text_image(args.text, client.display_config, args.font_size)
            else:
                bw_data, red_data = image_to_epd_data(args.image, client.display_config)
            
            if not bw_data:
                print("Failed to process image data")
                return
            
            # Send image data
            if not client.send_image_data(bw_data, red_data):
                print("Failed to send image data")
                return
        
        # Refresh display
        if not client.refresh_display():
            print("Failed to refresh display")
            return
        
        # Wait for completion
        client.wait_for_completion()
        
        print("Display updated successfully!")
        
    except KeyboardInterrupt:
        print("\nOperation cancelled by user")
    except Exception as e:
        print(f"Error: {e}")
    finally:
        client.disconnect()

if __name__ == "__main__":
    main()