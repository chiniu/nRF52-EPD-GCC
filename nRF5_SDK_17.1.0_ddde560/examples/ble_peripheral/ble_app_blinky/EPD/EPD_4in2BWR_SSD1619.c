/*****************************************************************************
 * | File      	:   EPD_4in2BWR_SSD1619.c
 * | Author      :   Waveshare team (modified for SORAFREE BWR support)
 * | Function    :   4.2inch black-white-red e-paper display driver
 * | Info        :   Supports SORAFREE 4.2" BWR display
 ******************************************************************************/

#include "EPD_4in2BWR_SSD1619.h"
#include "Color_test_400x300.h"
#include "nrf_log.h"
#define ALLSCREEN_GRAGHBYTES 15000
#define ArduinoDriver 1

/******************************************************************************
function :	Software reset
parameter:
******************************************************************************/
static void EPD_4IN2_V2_Reset(void) {
  NRF_LOG_INFO("EPD_4IN2_V2_Reset");
  DEV_Digital_Write(EPD_RST_PIN, 1);
  DEV_Delay_ms(100);
  DEV_Digital_Write(EPD_RST_PIN, 0);
  DEV_Delay_ms(2);
  DEV_Digital_Write(EPD_RST_PIN, 1);
  DEV_Delay_ms(100);
}

/******************************************************************************
function :	send command
parameter:
     Reg : Command register
******************************************************************************/
void EPD_4IN2_V2_SendCommand(UBYTE Reg) {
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
void EPD_4IN2_V2_SendData(UBYTE Data) {
  DEV_Digital_Write(EPD_DC_PIN, 1);
  DEV_Digital_Write(EPD_CS_PIN, 0);
  DEV_SPI_WriteByte(Data);
  DEV_Digital_Write(EPD_CS_PIN, 1);
}

/******************************************************************************
function :	Wait until the busy_pin goes LOW
parameter:
******************************************************************************/
void EPD_4IN2_V2_ReadBusy(void) {
  while (DEV_Digital_Read(EPD_BUSY_PIN) == 1) { // LOW: idle, HIGH: busy
    DEV_Delay_ms(10);
  }
}

/******************************************************************************
function :	Turn On Display
parameter:
******************************************************************************/
void EPD_4IN2_V2_TurnOnDisplay(void) {
  NRF_LOG_INFO("EPD_4IN2_V2_TurnOnDisplay");
  EPD_4IN2_V2_SendCommand(0x22);
  EPD_4IN2_V2_SendData(0xC7); // Display update control
  EPD_4IN2_V2_SendCommand(0x20);
  EPD_4IN2_V2_ReadBusy();
}

/******************************************************************************
function :	Initialize the e-Paper register
parameter:
******************************************************************************/
void EPD_4IN2_V2_Init(void) {
  NRF_LOG_INFO("EPD_4IN2_V2_Init");
  EPD_4IN2_V2_Reset();

  EPD_4IN2_V2_ReadBusy();
  EPD_4IN2_V2_SendCommand(0x12); // soft  reset
  EPD_4IN2_V2_ReadBusy();

  EPD_4IN2_V2_SendCommand(0x74);
  EPD_4IN2_V2_SendData(0x54);
  EPD_4IN2_V2_SendCommand(0x7E);
  EPD_4IN2_V2_SendData(0x3B);

#ifdef ArduinoDriver
  EPD_4IN2_V2_SendCommand(0x2B); // Reduce glitch under ACVCOM
  EPD_4IN2_V2_SendData(0x04);
  EPD_4IN2_V2_SendData(0x63);
#endif

  EPD_4IN2_V2_SendCommand(0x0C); // Soft start setting
  EPD_4IN2_V2_SendData(0x8B);
  EPD_4IN2_V2_SendData(0x9C);
#ifdef ArduinoDriver
  EPD_4IN2_V2_SendData(0x96);
#else // EpaperDriver
  EPD_4IN2_V2_SendData(0xD6);
#endif
  EPD_4IN2_V2_SendData(0x0F);

  EPD_4IN2_V2_SendCommand(0x01); // Set MUX as 300
  EPD_4IN2_V2_SendData(0x2B);
  EPD_4IN2_V2_SendData(0x01);
  EPD_4IN2_V2_SendData(0x00);

  EPD_4IN2_V2_SendCommand(0x11); // Data entry mode
  EPD_4IN2_V2_SendData(
      0x03); // X increment, Y increment (corrects orientation for Sorafree)
  EPD_4IN2_V2_SendCommand(0x44);
  EPD_4IN2_V2_SendData(0x00); // RAM x address start at 0
  EPD_4IN2_V2_SendData(0x31); // RAM x address end at 31h(49+1)*8->400
  EPD_4IN2_V2_SendCommand(0x45);
  EPD_4IN2_V2_SendData(
      0x00); // RAM y address start at 00h (corrected for Sorafree)
  EPD_4IN2_V2_SendData(0x00);
  EPD_4IN2_V2_SendData(0x2B); // RAM y address end at 12Bh
  EPD_4IN2_V2_SendData(0x01);
  EPD_4IN2_V2_SendCommand(0x3C); // board

#ifdef ArduinoDriver
  EPD_4IN2_V2_SendData(0x01); // HIZ
#else                         // EpaperDriver
  EPD_4IN2_V2_SendData(0x03);
#endif

  EPD_4IN2_V2_SendCommand(0x18);
  EPD_4IN2_V2_SendData(0X80);
  EPD_4IN2_V2_SendCommand(0x22);
  EPD_4IN2_V2_SendData(0XB1); // Load Temperature and waveform setting.
  EPD_4IN2_V2_SendCommand(0x20);
  EPD_4IN2_V2_ReadBusy();

  // Set initial cursor position
  EPD_4IN2_V2_SendCommand(0x4E);
  EPD_4IN2_V2_SendData(0x00);
  EPD_4IN2_V2_SendCommand(0x4F);
  EPD_4IN2_V2_SendData(0x00); // Y cursor start at 00h (corrected for Sorafree)
  EPD_4IN2_V2_SendData(0x00);

  NRF_LOG_INFO("EPD_4IN2_V2_Init completed");
}

/******************************************************************************
function :	Clear screen
parameter:
******************************************************************************/
void EPD_4IN2_V2_Clear(void) {
  UWORD Width, Height;
  Width = (EPD_4IN2_V2_WIDTH % 8 == 0) ? (EPD_4IN2_V2_WIDTH / 8)
                                       : (EPD_4IN2_V2_WIDTH / 8 + 1);
  Height = EPD_4IN2_V2_HEIGHT;

  // Reset cursor position before clearing (critical for SORAFREE)
  //EPD_4IN2_V2_SendCommand(0x4E);
  //EPD_4IN2_V2_SendData(0x00);
  //EPD_4IN2_V2_SendCommand(0x4F);
  //EPD_4IN2_V2_SendData(0x00); // Y cursor start at 00h (corrected for Sorafree)
  //EPD_4IN2_V2_SendData(0x00);
  EPD_4IN2_V2_SendCommand(0x24);

  for (UWORD j = 0; j < Height; j++) {
    for (UWORD i = 0; i < Width; i++) {
      EPD_4IN2_V2_SendData(0xFF); // White pixels
    }
  }

  //EPD_4IN2_V2_SendCommand(0x26);
  //for (UWORD j = 0; j < Height; j++) {
  //  for (UWORD i = 0; i < Width; i++) {
  //    EPD_4IN2_V2_SendData(0x0); // No red pixels (white in red channel)
  //  }
  //}

  EPD_4IN2_V2_TurnOnDisplay();
}

/******************************************************************************
function :	Sends the image buffer in RAM to e-Paper and displays
parameter:
******************************************************************************/
void EPD_4IN2_V2_Display(const UBYTE *Image) {
  UWORD Width, Height;
  Width = (EPD_4IN2_V2_WIDTH % 8 == 0) ? (EPD_4IN2_V2_WIDTH / 8)
                                       : (EPD_4IN2_V2_WIDTH / 8 + 1);
  Height = EPD_4IN2_V2_HEIGHT;

  // Reset cursor position before sending data (critical for SORAFREE)
  EPD_4IN2_V2_SendCommand(0x4E);
  EPD_4IN2_V2_SendData(0x00);
  EPD_4IN2_V2_SendCommand(0x4F);
  EPD_4IN2_V2_SendData(0x00); // Y cursor start at 00h (corrected for Sorafree)
  EPD_4IN2_V2_SendData(0x00);
  EPD_4IN2_V2_SendCommand(0x24);
  for (UWORD j = 0; j < Height; j++) {
    for (UWORD i = 0; i < Width; i++) {
      EPD_4IN2_V2_SendData(Image[i + j * Width]);
    }
  }

  // Clear red channel for black/white only displays
  EPD_4IN2_V2_SendCommand(0x26);
  for (UWORD j = 0; j < Height; j++) {
    for (UWORD i = 0; i < Width; i++) {
      EPD_4IN2_V2_SendData(0xFF); // No red pixels
    }
  }

  EPD_4IN2_V2_TurnOnDisplay();
}

/******************************************************************************
function :	Display BWR (Black-White-Red) image for SORAFREE
parameter:  Image - black/white data, RedImage - red channel data
******************************************************************************/
void EPD_4IN2_V2_DisplayBWR(const UBYTE *Image, const UBYTE *RedImage) {
  UWORD Width, Height;
  Width = (EPD_4IN2_V2_WIDTH % 8 == 0) ? (EPD_4IN2_V2_WIDTH / 8)
                                       : (EPD_4IN2_V2_WIDTH / 8 + 1);
  Height = EPD_4IN2_V2_HEIGHT;

  // Reset cursor position before sending data (critical for SORAFREE)
  EPD_4IN2_V2_SendCommand(0x4E);
  EPD_4IN2_V2_SendData(0x00);
  EPD_4IN2_V2_SendCommand(0x4F);
  EPD_4IN2_V2_SendData(0x00); // Y cursor start at 00h (corrected for Sorafree)
  EPD_4IN2_V2_SendData(0x00);
  // Send black/white data
  EPD_4IN2_V2_SendCommand(0x24);
  for (UWORD j = 0; j < Height; j++) {
    for (UWORD i = 0; i < Width; i++) {
      EPD_4IN2_V2_SendData(Image[i + j * Width]);
    }
  }

  // Send red channel data (SORAFREE supports BWR)
  // Note: Red data should be inverted (0=red, 1=no red)
  EPD_4IN2_V2_SendCommand(0x26);
  for (UWORD j = 0; j < Height; j++) {
    for (UWORD i = 0; i < Width; i++) {
      EPD_4IN2_V2_SendData(~RedImage[i + j * Width]); // Invert red data
    }
  }

  EPD_4IN2_V2_TurnOnDisplay();
}

/******************************************************************************
function :	Display demo image on boot (SORAFREE 4.2" BWR)
parameter:
******************************************************************************/
void EPD_4IN2_V2_DisplayDemo(void) {
  NRF_LOG_INFO("EPD_4IN2_V2_DisplayDemo: Showing color test pattern (BWR)");

  // Display the color test image with both black/white and red channels
  EPD_4IN2_V2_DisplayBWR(gImage_BW, gImage_R);

  NRF_LOG_INFO("EPD_4IN2_V2_DisplayDemo: BWR color test displayed");
}

/******************************************************************************
function :	Enter sleep mode
parameter:
******************************************************************************/
void EPD_4IN2_V2_Sleep(void) {
  EPD_4IN2_V2_SendCommand(0x10); // DEEP_SLEEP
  EPD_4IN2_V2_SendData(0x01);
  DEV_Delay_ms(200);
}
