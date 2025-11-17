# YuWeiShuFaXingShuFanTi Font

This directory should contain the YuWeiShuFaXingShuFanTi-1.ttf font file.

## Installation

1. Obtain the YuWeiShuFaXingShuFanTi-1.ttf font file
2. Place it in this directory as: `YuWeiShuFaXingShuFanTi-1.ttf`

## File Structure

```
YuWeiShuFaXingShuFanTi/
├── README.md (this file)
└── YuWeiShuFaXingShuFanTi-1.ttf (font file - to be added)
```

## Usage

The EPD BLE client will automatically detect and use this font if available.
If not found, it will fall back to other available Chinese fonts or system fonts.

## Verification

To check if the font is properly installed, run:

```bash
python ../download_yuwei_font.py --check
```