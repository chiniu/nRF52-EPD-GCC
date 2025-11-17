# EPD_COLOR_MODE_CMD Implementation Fix

## Problem Analysis

The device UART logs showed that `EPD_COLOR_MODE_CMD_RED` command was not being received properly, causing display issues.

### Root Cause

The original implementation had a **command sequencing issue**:

1. **Incorrect Python Flow**:
   ```python
   # WRONG - sends color command twice
   await client.send_bw_register_command()     # Sends EPD_COLOR_MODE_CMD_BW
   await client.send_image_data(img_data)      # Internally sends ANOTHER color command!
   ```

2. **Firmware Expectation** (from `EPD_ble.c:103-118`):
   ```c
   case EPD_CMD_SEND_COMMAND:
       if (p_data[1] == EPD_COLOR_MODE_CMD_BW) {
           p_epd->driver->send_command(0x24);  // Set to B/W register
           color = EPD_COLOR_BW;
       } else if (p_data[1] == EPD_COLOR_MODE_CMD_RED) {
           p_epd->driver->send_command(0x26);  // Set to red register
           color = EPD_COLOR_RED;
           sendcount = 0;  // Reset counter for red data
       }
   ```

## Solution

### 1. Created New Direct Data Method

Added `send_image_data_direct()` method that sends **only** `EPD_CMD_SEND_DATA` without additional color mode commands:

```python
async def send_image_data_direct(self, image_data: bytes, chunk_size: int = 16) -> bool:
    """Send image data directly without color mode commands"""
    # Sends only EPD_CMD_SEND_DATA chunks
```

### 2. Fixed Display Methods

Updated `display_text()` and `display_image()` to use correct sequence:

```python
# CORRECT sequence
await client.send_bw_register_command()      # EPD_COLOR_MODE_CMD_BW (16)
await client.send_image_data_direct(bw_data) # Only EPD_CMD_SEND_DATA

await client.send_red_register_command()     # EPD_COLOR_MODE_CMD_RED (19) 
await client.send_image_data_direct(red_data) # Only EPD_CMD_SEND_DATA

await client.update_display()                # EPD_CMD_DISPLAY
```

### 3. Updated All Test Scripts

Fixed all Python scripts to use `send_image_data_direct()` instead of `send_image_data()` when sending data after color mode commands.

## Expected UART Log Sequence

With the fix, the device should now receive:

```
[EPD]: CMD=0x02, LEN=1        # EPD_CMD_CLEAR
EPD_4IN2_V2_TurnOnDisplay     # Clear operation triggers display refresh
<15 second wait>              # CRITICAL: Wait for clear to complete
[EPD]: CMD=0x03, LEN=2        # EPD_CMD_SEND_COMMAND
EPD_CMD_SEND_COMMAND: BW      # EPD_COLOR_MODE_CMD_BW (16)
[EPD]: CMD=0x04, LEN=X        # EPD_CMD_SEND_DATA (B/W data chunks)
[EPD]: CMD=0x04, LEN=X        # More B/W data...
[EPD]: CMD=0x03, LEN=2        # EPD_CMD_SEND_COMMAND  
EPD_CMD_SEND_COMMAND: RED     # EPD_COLOR_MODE_CMD_RED (19) ← This was missing!
[EPD]: CMD=0x04, LEN=X        # EPD_CMD_SEND_DATA (red data chunks)
[EPD]: CMD=0x04, LEN=X        # More red data...
[EPD]: CMD=0x05, LEN=1        # EPD_CMD_DISPLAY
EPD_CMD_DISPLAY: 15000        # Total bytes sent
EPD_4IN2_V2_TurnOnDisplay     # Final display refresh
```

## Files Modified

1. **`epd_ble_client_bleak.py`**:
   - Added `send_image_data_direct()` method
   - Fixed `display_text()` and `display_image()` methods
   - Updated color mode command usage

2. **Test Scripts Updated**:
   - `send_custom_pattern.py`
   - `test_image_transmission.py`
   - `test_simple_image.py`
   - `quick_transmission_test.py`
   - `test_color_order.py`

3. **New Test Script**:
   - `test_epd_color_mode_cmd_fixed.py` - Comprehensive test for the fix

## Testing the Fix

Run the new test script to verify the fix:

```bash
cd /home/ben/src/nRF52/python
python test_epd_color_mode_cmd_fixed.py
```

Monitor device UART logs to confirm both `EPD_COLOR_MODE_CMD_BW` and `EPD_COLOR_MODE_CMD_RED` commands are received.

## Key Points

1. **EPD_COLOR_MODE_CMD must be sent before each data type**
2. **Use `send_image_data_direct()` after color mode commands** 
3. **CRITICAL: Wait 15 seconds after clear before sending new data**
4. **Firmware auto-clears red channel if only B/W data sent**
5. **Red data inversion (0x00 = no red) handled by firmware based on color mode**

## Timing Requirements

The clear operation (`EPD_CMD_CLEAR`) triggers `EPD_4IN2_V2_TurnOnDisplay` which takes significant time to complete. **You must wait 15 seconds** after clear before sending new image data, or the display will not show correctly.

```python
# CORRECT timing
await client.clear_display()
await client.update_display()  # Triggers EPD_4IN2_V2_TurnOnDisplay
await asyncio.sleep(15)        # CRITICAL: Wait for clear to complete
# Now safe to send new image data
```

The fix ensures proper command sequencing and timing to resolve the display issues observed in the UART logs.