/*****************************************************************************
* | File      	:   EPD_4in2_V2.h
* | Author      :   Waveshare team
* | Function    :   4.2inch e-paper V2
* | Info        :
*----------------
* |	This version:   V1.0
* | Date        :   2023-09-12
* | Info        :
* -----------------------------------------------------------------------------
#
# Permission is hereby granted, free of charge, to any person obtaining a copy
# of this software and associated documnetation files (the "Software"), to deal
# in the Software without restriction, including without limitation the rights
# to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
# copies of the Software, and to permit persons to  whom the Software is
# furished to do so, subject to the following conditions:
#
# The above copyright notice and this permission notice shall be included in
# all copies or substantial portions of the Software.
#
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
# IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
# FITNESS OR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
# AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
# LIABILITY WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
# OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN
# THE SOFTWARE.
#
******************************************************************************/

#include "EPD_2in13_SSD1680.h"
#include "Ap_29demo.h"
#include "Color_test_250x122.h"
#include "nrf_log.h"
#define ALLSCREEN_GRAGHBYTES 4000
#define ArduinoDriver 1

/******************************************************************************
function :	Software reset
parameter:
******************************************************************************/
static void EPD_2IN13_Reset(void) {
  NRF_LOG_INFO("EPD_2IN13_Reset");
  DEV_Digital_Write(EPD_RST_PIN, 0);
  DEV_Delay_ms(200);
  DEV_Digital_Write(EPD_RST_PIN, 1);
  DEV_Delay_ms(200);
}

/******************************************************************************
function :	send command
parameter:
     Reg : Command register
******************************************************************************/
void EPD_2IN13_SendCommand(UBYTE Reg) {
  NRF_LOG_INFO("EPD_2IN13_SendCommand: 0x%02X", Reg);
  DEV_Digital_Write(EPD_DC_PIN, 0);
  DEV_Digital_Write(EPD_CS_PIN, 0);
  DEV_SPI_WriteByte(Reg);
  DEV_Digital_Write(EPD_CS_PIN, 1);
}

/******************************************************************************
function :	send data
parameter:
    Data : Write data
******************************************************************************/
void EPD_2IN13_SendData(UBYTE Data) {
  DEV_Digital_Write(EPD_DC_PIN, 1);
  DEV_Digital_Write(EPD_CS_PIN, 0);
  DEV_SPI_WriteByte(Data);
  DEV_Digital_Write(EPD_CS_PIN, 1);
}

/******************************************************************************
function :	Wait until the busy_pin goes LOW
parameter:
******************************************************************************/
void EPD_2IN13_ReadBusy(void) {
  NRF_LOG_INFO("EPD_2IN13_ReadBusy: Starting busy wait");
  uint32_t wait_count = 0;
  while (DEV_Digital_Read(EPD_BUSY_PIN) == 1) { // LOW: idle, HIGH: busy
    DEV_Delay_ms(10);
    wait_count++;
    if (wait_count % 100 == 0) {
      NRF_LOG_INFO("EPD_2IN13_ReadBusy: Still busy after %d ms", wait_count * 10);
    }
  }
  NRF_LOG_INFO("EPD_2IN13_ReadBusy: Busy cleared after %d ms", wait_count * 10);
}

/******************************************************************************
function :	Turn On Display
parameter:
******************************************************************************/
void EPD_2IN13_TurnOnDisplay(void) {
  NRF_LOG_INFO("EPD_2IN13_TurnOnDisplay: Starting display update");

  NRF_LOG_INFO("EPD_2IN13_TurnOnDisplay: Sending display update control (0x22)");
  EPD_2IN13_SendCommand(0x22);
  EPD_2IN13_SendData(0xF7); // Full refresh (GxEPD2 _Update_Full)
  NRF_LOG_INFO("EPD_2IN13_TurnOnDisplay: Display update control data=0xF7");

  NRF_LOG_INFO("EPD_2IN13_TurnOnDisplay: Sending master activation (0x20)");
  EPD_2IN13_SendCommand(0x20);

  NRF_LOG_INFO("EPD_2IN13_TurnOnDisplay: Waiting for busy signal");
  EPD_2IN13_ReadBusy();
  NRF_LOG_INFO("EPD_2IN13_TurnOnDisplay: Display update completed");
}

/******************************************************************************
function :	Setting the display window
parameter:
******************************************************************************/
/*
static void EPD_2IN13_SetWindows(UWORD Xstart, UWORD Ystart, UWORD Xend, UWORD
Yend)
{
    EPD_2IN13_SendCommand(0x44); // SET_RAM_X_ADDRESS_START_END_POSITION
    EPD_2IN13_SendData((Xstart>>3) & 0xFF);
    EPD_2IN13_SendData((Xend>>3) & 0xFF);

    EPD_2IN13_SendCommand(0x45); // SET_RAM_Y_ADDRESS_START_END_POSITION
    EPD_2IN13_SendData(Ystart & 0xFF);
    EPD_2IN13_SendData((Ystart >> 8) & 0xFF);
    EPD_2IN13_SendData(Yend & 0xFF);
    EPD_2IN13_SendData((Yend >> 8) & 0xFF);
}
*/
/******************************************************************************
function :	Set Cursor
parameter:
******************************************************************************/
/*
static void EPD_2IN13_SetCursor(UWORD Xstart, UWORD Ystart)
{
    EPD_2IN13_SendCommand(0x4E); // SET_RAM_X_ADDRESS_COUNTER
    EPD_2IN13_SendData(Xstart & 0xFF);

    EPD_2IN13_SendCommand(0x4F); // SET_RAM_Y_ADDRESS_COUNTER
    EPD_2IN13_SendData(Ystart & 0xFF);
    EPD_2IN13_SendData((Ystart >> 8) & 0xFF);
}
*/
/******************************************************************************
function :	Initialize the e-Paper register
parameter:
******************************************************************************/
void EPD_2IN13_Init(void) {
  NRF_LOG_INFO("EPD_2IN13_Init - GxEPD2_213_B74 sequence");
  EPD_2IN13_Reset();


  EPD_2IN13_ReadBusy();
  EPD_2IN13_SendCommand(0x12); // SWRESET
  EPD_2IN13_ReadBusy();

  EPD_2IN13_SendCommand(0x01); // Driver output control
  EPD_2IN13_SendData((EPD_2IN13_HEIGHT - 1) & 0xFF); // HEIGHT-1 = 249 = 0xF9
  EPD_2IN13_SendData(((EPD_2IN13_HEIGHT - 1) >> 8) & 0xFF);
  EPD_2IN13_SendData(0x00); // TB=0, GD=0, SM=0

  EPD_2IN13_SendCommand(0x11); // Data entry mode
  EPD_2IN13_SendData(0x00); // X,- Y-

  // Set partial RAM area (full screen) - matching GxEPD2_213_B74
  EPD_2IN13_SendCommand(0x44); // set Ram-X address start/end position
  EPD_2IN13_SendData(EPD_2IN13_WIDTH / 8 - 1); // (x + w - 1) / 8 = (0 + 122 - 1) / 8 = 121/8 = 15 = 0x0F
  EPD_2IN13_SendData(0x00); // x_start / 8 = 0

  EPD_2IN13_SendCommand(0x45); // set Ram-Y address start/end position
  EPD_2IN13_SendData((EPD_2IN13_HEIGHT - 1) & 0xFF); // (y + h - 1) LSB = 249 = 0xF9
  EPD_2IN13_SendData(((EPD_2IN13_HEIGHT - 1) >> 8) & 0xFF); // MSB = 0
  EPD_2IN13_SendData(0x00); // y_start LSB = 0
  EPD_2IN13_SendData(0x00); // y_start MSB = 0

  EPD_2IN13_SendCommand(0x3C); // BorderWaveform
  EPD_2IN13_SendData(0x05);

  EPD_2IN13_SendCommand(0x21); // Display update control
  EPD_2IN13_SendData(0x00);
  EPD_2IN13_SendData(0x80); // Enable source output

  EPD_2IN13_SendCommand(0x18); // Read built-in temperature sensor
  EPD_2IN13_SendData(0x80);

  EPD_2IN13_SendCommand(0x4E); // set RAM x address count
  //EPD_2IN13_SendData(0x00);
  EPD_2IN13_SendData(EPD_2IN13_WIDTH / 8 - 1); // (x + w - 1) / 8 = (0 + 122 - 1) / 8 = 121/8 = 15 = 0x0F

  EPD_2IN13_SendCommand(0x4F); // set RAM y address count (init)
  EPD_2IN13_SendData((EPD_2IN13_HEIGHT - 1) & 0xFF); // (y + h - 1) LSB = 249 = 0xF9
  EPD_2IN13_SendData(((EPD_2IN13_HEIGHT - 1) >> 8) & 0xFF); // MSB = 0
  //EPD_2IN13_SendData(0x00);
  //EPD_2IN13_SendData(0x00);

  EPD_2IN13_ReadBusy();
  NRF_LOG_INFO("EPD_2IN13_Init completed");
}

/******************************************************************************
function :	Clear screen
parameter:
******************************************************************************/
void EPD_2IN13_Clear(void) {
  NRF_LOG_INFO("EPD_2IN13_Clear: Starting clear operation");

  UWORD Width, Height;
  Width = (EPD_2IN13_WIDTH % 8 == 0) ? (EPD_2IN13_WIDTH / 8)
                                     : (EPD_2IN13_WIDTH / 8 + 1);
  Height = EPD_2IN13_HEIGHT;

  NRF_LOG_INFO("EPD_2IN13_Clear: Width=%d, Height=%d, Total bytes=%d", Width, Height, Width * Height);

  // Set RAM address window before writing data
  //NRF_LOG_INFO("EPD_2IN13_Clear: Setting RAM X/Y address window");
  //EPD_2IN13_SendCommand(0x44); // set Ram-X address start/end position
  //EPD_2IN13_SendData(0x00); // x_start / 8 = 0
  //EPD_2IN13_SendData(EPD_2IN13_WIDTH / 8 - 1); // x_end / 8 = 15

  //EPD_2IN13_SendCommand(0x45); // set Ram-Y address start/end position
  //EPD_2IN13_SendData((EPD_2IN13_HEIGHT - 1) & 0xFF); // y_end LSB = 249
  //EPD_2IN13_SendData(((EPD_2IN13_HEIGHT - 1) >> 8) & 0xFF); // y_end MSB = 0
  //EPD_2IN13_SendData(0x00); // y_start LSB = 0
  //EPD_2IN13_SendData(0x00); // y_start MSB = 0

  //// Set RAM address counter to start position
  //EPD_2IN13_SendCommand(0x4E); // set RAM x address count
  //EPD_2IN13_SendData(0x00);
  //EPD_2IN13_SendCommand(0x4F); // set RAM y address count
  //EPD_2IN13_SendData((EPD_2IN13_HEIGHT - 1) & 0xFF); // y_start = 249
  //EPD_2IN13_SendData(((EPD_2IN13_HEIGHT - 1) >> 8) & 0xFF);

  // Write to current buffer (0x24)
  NRF_LOG_INFO("EPD_2IN13_Clear: Sending current buffer data (0x24)");
  EPD_2IN13_SendCommand(0x24);
  for (UWORD j = 0; j < Height; j++) {
    for (UWORD i = 0; i < Width; i++) {
      EPD_2IN13_SendData(0xFF);
    }
    if (j % 20 == 0) {
      NRF_LOG_INFO("EPD_2IN13_Clear: Progress: %d/%d rows", j, Height);
    }
  }
  NRF_LOG_INFO("EPD_2IN13_Clear: Buffer data sent complete");

  NRF_LOG_INFO("EPD_2IN13_Clear: Calling TurnOnDisplay");
  EPD_2IN13_TurnOnDisplay();
  NRF_LOG_INFO("EPD_2IN13_Clear: Clear operation completed");
}

/******************************************************************************
function :	Sends the image buffer in RAM to e-Paper and displays
parameter:
******************************************************************************/
#if 0
void EPD_2IN13_Display(const UBYTE *Image) {
  UWORD Width, Height;
  Width = (EPD_2IN13_WIDTH % 8 == 0) ? (EPD_2IN13_WIDTH / 8)
                                     : (EPD_2IN13_WIDTH / 8 + 1);
  Height = EPD_2IN13_HEIGHT;

  EPD_2IN13_SendCommand(0x24);
  for (UWORD j = 0; j < Height; j++) {
    for (UWORD i = 0; i < Width; i++) {
      EPD_2IN13_SendData(Image[i + j * Width]);
    }
  }

  EPD_2IN13_TurnOnDisplay();
}
#else

void EPD_2IN13_Display() {

  NRF_LOG_INFO("EPD_2IN13_Display: Displaying predefined image");
  EPD_2IN13_SendCommand(0x24);
  for (UWORD j = 0; j < ALLSCREEN_GRAGHBYTES; j++) {
    EPD_2IN13_SendData(gImage_1[j]);
  }

  EPD_2IN13_TurnOnDisplay();
}

#endif

/******************************************************************************
function :	Display demo image on boot (2.13" BW)
parameter:
******************************************************************************/
void EPD_2IN13_DisplayDemo(void) {
  NRF_LOG_INFO("EPD_2IN13_DisplayDemo: Drawing 4x8 black rectangle at top-right corner (0,0)");

  UWORD Width, Height;
  Width = (EPD_2IN13_WIDTH % 8 == 0) ? (EPD_2IN13_WIDTH / 8)
                                     : (EPD_2IN13_WIDTH / 8 + 1);
  Height = EPD_2IN13_HEIGHT;

  // Rectangle size
  UWORD rect_width = 4;     // pixels
  UWORD rect_height = 8;    // pixels
  UWORD rect_x_start = 0;
  UWORD rect_y_start = 0;

  NRF_LOG_INFO("Display: %dx%d, Rectangle: %dx%d at (%d,%d)", EPD_2IN13_WIDTH, EPD_2IN13_HEIGHT, rect_width, rect_height, rect_x_start, rect_y_start);

  // Set RAM windows to match init sequence
  //EPD_2IN13_SendCommand(0x44); // set Ram-X address start/end position
  //EPD_2IN13_SendData(0x00); // x_start / 8 = 0
  //EPD_2IN13_SendData(EPD_2IN13_WIDTH / 8 - 1); // x_end / 8

  //EPD_2IN13_SendCommand(0x45); // set Ram-Y address start/end position
  //EPD_2IN13_SendData((EPD_2IN13_HEIGHT - 1) & 0xFF); // y_end LSB (swapped: end first)
  //EPD_2IN13_SendData(((EPD_2IN13_HEIGHT - 1) >> 8) & 0xFF); // y_end MSB
  //EPD_2IN13_SendData(0x00); // y_start LSB
  //EPD_2IN13_SendData(0x00); // y_start MSB

  //// Reset RAM address counters
  //EPD_2IN13_SendCommand(0x4E); // set RAM x address count
  //EPD_2IN13_SendData(0x00);
  //EPD_2IN13_SendCommand(0x4F); // set RAM y address count
  //EPD_2IN13_SendData((EPD_2IN13_HEIGHT - 1) & 0xFF); // Start at Y=249
  //EPD_2IN13_SendData(((EPD_2IN13_HEIGHT - 1) >> 8) & 0xFF);

  // Write to current buffer (0x24) - white with 4x8 black rectangle at top-right corner
  EPD_2IN13_SendCommand(0x24);
  for (UWORD y = 0; y < Height; y++) {
    for (UWORD x_byte = 0; x_byte < Width; x_byte++) {
      UBYTE byte_data = 0xFF; // Start with all white
      UWORD x_pixel_start = x_byte * 8;

      // Check if this row is within the rectangle
      if (y >= rect_y_start && y < (rect_y_start + rect_height)) {
        // Check each bit in this byte
        for (UWORD bit = 0; bit < 8; bit++) {
          UWORD x_pixel = x_pixel_start + bit;
          if (x_pixel >= rect_x_start && x_pixel < (rect_x_start + rect_width)) {
            byte_data &= ~(0x80 >> bit); // Set bit to 0 (black)
          }
        }
      }

      EPD_2IN13_SendData(byte_data);
    }
  }

  EPD_2IN13_TurnOnDisplay();

  NRF_LOG_INFO("EPD_2IN13_DisplayDemo: 4x8 black rectangle displayed at top-right corner (0,0)");
}

/******************************************************************************
function :	Enter sleep mode
parameter:
******************************************************************************/

void EPD_2IN13_Sleep(void) {
  EPD_2IN13_SendCommand(0x10); // DEEP_SLEEP
  EPD_2IN13_SendData(0x01);
  DEV_Delay_ms(200);
}
