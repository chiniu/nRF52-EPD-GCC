/*****************************************************************************
* | File      	:   EPD_5in83b_HD_test.c
* | Author      :   Waveshare team
* | Function    :   5.83inch B HD e-paper test demo
* | Info        :
*----------------
* |	This version:   V1.0
* | Date        :   2020-07-13
* | Info        :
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
#include "EPD_Test.h"
#include "EPD_5in65f.h"
#include "ImageData.h"

int EPD_5IN65f_test(void)
{
		printf("5.65inch e-Paper F demo\r\n");
		DEV_Module_Init();
		
		EPD_5IN65F_Init();
		EPD_5IN65F_Clear(EPD_5IN65F_WHITE);
		DEV_Delay_ms(300);
		
		UBYTE *BlackImage;
		/* you have to edit the startup_stm32fxxx.s file and set a big enough heap size */
		UDOUBLE Imagesize = ((EPD_5IN65F_WIDTH % 2 == 0)? (EPD_5IN65F_WIDTH / 2 ): (EPD_5IN65F_WIDTH / 2 + 1)) * EPD_5IN65F_HEIGHT;
		Imagesize = Imagesize/16;
		printf("Not enough memory, only part of the window is displayed\r\n");
		printf("Imagesize %d\r\n",Imagesize);
		if((BlackImage = (UBYTE *)malloc(Imagesize)) == NULL) {
				printf("Failed to apply for black memory...\r\n");
				return -1;
		}
		Paint_NewImage(BlackImage, EPD_5IN65F_WIDTH/4, EPD_5IN65F_HEIGHT/4, 0, EPD_5IN65F_WHITE);
		Paint_SetScale(7);
		
#if 1
   /*show image for array*/
		printf("5.65inch e-Paper F Display\r\n");
		EPD_5IN65F_Display_part(gImage_5in65f, 0, 0, 192, 143);
		DEV_Delay_ms(4000);
#endif

#if 1
		Paint_Clear(EPD_5IN65F_WHITE);		
		
		Paint_DrawPoint(10, 70, EPD_5IN65F_BLACK, DOT_PIXEL_1X1, DOT_STYLE_DFT);
		Paint_DrawPoint(10, 80, EPD_5IN65F_BLACK, DOT_PIXEL_2X2, DOT_STYLE_DFT);
		Paint_DrawPoint(10, 90, EPD_5IN65F_BLACK, DOT_PIXEL_3X3, DOT_STYLE_DFT);
		Paint_DrawRectangle(25, 70, 65, 110, EPD_5IN65F_BLACK, DOT_PIXEL_1X1, DRAW_FILL_EMPTY);
		Paint_DrawRectangle(85, 70, 125, 110, EPD_5IN65F_BLACK, DOT_PIXEL_1X1, DRAW_FILL_FULL);
		Paint_DrawCircle(45, 90, 20, EPD_5IN65F_BLACK, DOT_PIXEL_1X1, DRAW_FILL_EMPTY);
		Paint_DrawCircle(105, 90, 20, EPD_5IN65F_WHITE, DOT_PIXEL_1X1, DRAW_FILL_FULL);
		Paint_DrawLine(85, 90, 125, 90, EPD_5IN65F_BLACK, DOT_PIXEL_1X1, LINE_STYLE_SOLID);
		Paint_DrawLine(105, 70, 105, 110, EPD_5IN65F_BLACK, DOT_PIXEL_1X1, LINE_STYLE_DOTTED);
		Paint_DrawString_EN(10, 0, "waveshare", &Font16, EPD_5IN65F_BLACK, EPD_5IN65F_WHITE);
		Paint_DrawString_EN(10, 20, "hello world", &Font12, EPD_5IN65F_WHITE, EPD_5IN65F_BLACK);
		Paint_DrawNum(10, 33, 123456789, &Font12, EPD_5IN65F_BLACK, EPD_5IN65F_WHITE);
		Paint_DrawNum(10, 50, 987654321, &Font16, EPD_5IN65F_WHITE, EPD_5IN65F_BLACK);
		
		EPD_5IN65F_Display_part(BlackImage, 0, 0, 150, 112);
		DEV_Delay_ms(4000); 
#endif
		printf("Clear...\r\n");
		EPD_5IN65F_Clear(EPD_5IN65F_WHITE);
		
		printf("Goto Sleep...\r\n");
		EPD_5IN65F_Sleep();
		
		printf("close 5V, Module enters 0 power consumption ...\r\n");
		DEV_Module_Exit();
		
		return 0;
}

