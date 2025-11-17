/*****************************************************************************
* | File      	:   EPD_5in83_V2_test.c
* | Author      :   Waveshare team
* | Function    :   5.83inch e-paper test demo
* | Info        :
*----------------
* |	This version:   V1.0
* | Date        :   2020-11-23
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
#include "EPD_5in83_V2.h"
#include "time.h"

int EPD_5in83_V2_test(void)
{
    printf("EPD_5IN83_V2_test Demo\r\n");
    if(DEV_Module_Init()!=0){
        return -1;
    }

    printf("e-Paper Init and Clear...\r\n");
    EPD_5in83_V2_Init();
    EPD_5in83_V2_Clear();
    DEV_Delay_ms(500);

#if 0
	/*show sd card pic*/
	printf("show sd card pic\r\n");
	//1.Initialize the SD card
	SDCard_Init();

	//2.Create a new image cache named IMAGE_BW and fill it with white
	Paint_NewImage(IMAGE_BW, EPD_5in83_V2_WIDTH, EPD_5in83_V2_HEIGHT, IMAGE_ROTATE_0, IMAGE_COLOR_INVERTED);
	Paint_Clear(WHITE);

	//3.Read BMP pictures into RAM
	SDCard_ReadBMP("5in83_V2.bmp", 0, 0);

	//4.Refresh the picture in RAM to e-Paper
	printf("EPD_5IN83_Display\r\n");
	EPD_5in83_V2_Display();
	DEV_Delay_ms(2000);
#else 
	 /*show image for array*/
	printf("show image for array\r\n");
	//1.Create a new image cache named IMAGE_BW and fill it with white
	Paint_NewImage(IMAGE_BW, EPD_5in83_V2_WIDTH, EPD_5in83_V2_HEIGHT, IMAGE_ROTATE_0, IMAGE_COLOR_INVERTED);
	Paint_Clear(WHITE);		

	printf("Paint_DrawBitMap\r\n");
	//2.show image for array, IMAGE_ROTATE_0 and IMAGE_COLOR_POSITIVE will not affect reading
	Paint_DrawBitMap(gImage_5in83_V2);

	printf("EPD_5IN83_V2_Display\r\n");
	//3.Refresh the picture in RAM to e-Paper
	EPD_5in83_V2_Display();
	DEV_Delay_ms(2000);
		
#endif
	
#if 1   // Drawing on the image
    //1.Select Image
    printf("SelectImage:BlackImage\r\n");
	Paint_NewImage(IMAGE_BW, EPD_5in83_V2_WIDTH, EPD_5in83_V2_HEIGHT, IMAGE_ROTATE_0, IMAGE_COLOR_POSITIVE);
    Paint_Clear(WHITE);

    // 2.Drawing on the image
    printf("Drawing:BlackImage\r\n");
    Paint_DrawPoint(10, 80, BLACK, DOT_PIXEL_1X1, DOT_STYLE_DFT);
    Paint_DrawPoint(10, 90, BLACK, DOT_PIXEL_2X2, DOT_STYLE_DFT);
    Paint_DrawPoint(10, 100, BLACK, DOT_PIXEL_3X3, DOT_STYLE_DFT);
    Paint_DrawLine(20, 70, 70, 120, BLACK, LINE_STYLE_SOLID, DOT_PIXEL_1X1);
    Paint_DrawLine(70, 70, 20, 120, BLACK, LINE_STYLE_SOLID, DOT_PIXEL_1X1);
    Paint_DrawRectangle(20, 70, 70, 120, BLACK, DRAW_FILL_EMPTY, DOT_PIXEL_1X1);
    Paint_DrawRectangle(80, 70, 130, 120, BLACK, DRAW_FILL_FULL, DOT_PIXEL_1X1);
    Paint_DrawCircle(45, 95, 20, BLACK, DRAW_FILL_EMPTY, DOT_PIXEL_1X1);
    Paint_DrawCircle(105, 95, 20, WHITE, DRAW_FILL_FULL, DOT_PIXEL_1X1);
    Paint_DrawLine(85, 95, 125, 95, BLACK, LINE_STYLE_DOTTED, DOT_PIXEL_1X1);
    Paint_DrawLine(105, 75, 105, 115, BLACK, LINE_STYLE_DOTTED, DOT_PIXEL_1X1);
    Paint_DrawString_EN(10, 0, "waveshare", &Font16, BLACK, WHITE);
    Paint_DrawString_EN(10, 20, "hello world", &Font12, WHITE, BLACK);
    Paint_DrawNum(10, 33, 123456789, &Font12, BLACK, WHITE);
    Paint_DrawNum(10, 50, 987654321, &Font16, WHITE, BLACK);
    Paint_DrawString_CN(130, 0, " ÄãºÃabc", &Font12CN, BLACK, WHITE);
    Paint_DrawString_CN(130, 20, "Î¢Ñ©µç×Ó", &Font24CN, WHITE, BLACK);

    printf("EPD_Display\r\n");
    EPD_5in83_V2_Display();
    DEV_Delay_ms(2000);
#endif

    printf("Clear...\r\n");
    EPD_5in83_V2_Clear();

    printf("Goto Sleep...\r\n");
    EPD_5in83_V2_Sleep();
    DEV_Delay_ms(2000);//important, at least 2s
    // close 5V
    printf("close 5V, Module enters 0 power consumption ...\r\n");
    DEV_Module_Exit();
    
    return 0;
}

