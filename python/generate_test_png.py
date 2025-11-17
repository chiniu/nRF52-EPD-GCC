#!/usr/bin/env python3
"""
Generate test PNG images for EPD display testing
Tests Chinese character support and various layouts before sending to device
"""

import os
import sys
import argparse
from PIL import Image, ImageDraw, ImageFont

def get_yuwei_font(size: int = 24):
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
    print(f"Using default font (size: {size}px) - Chinese characters may not display correctly")
    return ImageFont.load_default()

def create_chinese_test_image(width=400, height=300, font_size=24):
    """Create test image with Chinese characters"""
    img = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(img)
    
    # Get Chinese font
    font = get_yuwei_font(font_size)
    
    # Test Chinese text
    chinese_texts = [
        "你好世界",
        "中文測試",
        "顯示器測試",
        "電子紙顯示"
    ]
    
    # Draw title
    title = "Chinese Text Test"
    try:
        title_bbox = draw.textbbox((0, 0), title, font=font)
        title_width = title_bbox[2] - title_bbox[0]
    except AttributeError:
        title_width, _ = draw.textsize(title, font=font)
    
    draw.text(((width - title_width) // 2, 20), title, fill='black', font=font)
    
    # Draw Chinese text samples
    y_offset = 80
    for i, text in enumerate(chinese_texts):
        try:
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
        except AttributeError:
            text_width, _ = draw.textsize(text, font=font)
        
        x = (width - text_width) // 2
        y = y_offset + i * (font_size + 10)
        
        # Alternate colors for visibility test
        color = 'black' if i % 2 == 0 else 'red'
        draw.text((x, y), text, fill=color, font=font)
    
    return img

def create_mixed_language_test(width=400, height=300, font_size=24):
    """Create test image with mixed English and Chinese"""
    img = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(img)
    
    font = get_yuwei_font(font_size)
    
    # Mixed text samples
    mixed_texts = [
        "Hello 你好",
        "Test 測試",
        "Display 顯示器",
        "EPD 電子紙",
        "Success 成功"
    ]
    
    # Title
    title = "Mixed Language Test"
    try:
        title_bbox = draw.textbbox((0, 0), title, font=font)
        title_width = title_bbox[2] - title_bbox[0]
    except AttributeError:
        title_width, _ = draw.textsize(title, font=font)
    
    draw.text(((width - title_width) // 2, 20), title, fill='black', font=font)
    
    # Draw mixed text
    y_offset = 80
    for i, text in enumerate(mixed_texts):
        try:
            bbox = draw.textbbox((0, 0), text, font=font)
            text_width = bbox[2] - bbox[0]
        except AttributeError:
            text_width, _ = draw.textsize(text, font=font)
        
        x = (width - text_width) // 2
        y = y_offset + i * (font_size + 15)
        
        # Use red for mixed text to test color rendering
        color = 'red' if '你' in text or '測' in text or '顯' in text or '電' in text or '成' in text else 'black'
        draw.text((x, y), text, fill=color, font=font)
    
    return img

def create_layout_test(width=400, height=300):
    """Create test image for layout verification"""
    img = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(img)
    
    # Border
    draw.rectangle([5, 5, width-5, height-5], outline='black', width=2)
    
    # Corner markers
    corner_size = 15
    draw.rectangle([10, 10, 10+corner_size, 10+corner_size], fill='red')
    draw.rectangle([width-25, 10, width-10, 25], fill='red')
    draw.rectangle([10, height-25, 25, height-10], fill='red')
    draw.rectangle([width-25, height-25, width-10, height-10], fill='red')
    
    # Center cross
    center_x, center_y = width // 2, height // 2
    draw.line([(center_x-20, center_y), (center_x+20, center_y)], fill='black', width=3)
    draw.line([(center_x, center_y-20), (center_x, center_y+20)], fill='black', width=3)
    
    # Size indicator
    font = get_yuwei_font(16)
    size_text = f"{width}×{height}"
    try:
        bbox = draw.textbbox((0, 0), size_text, font=font)
        text_width = bbox[2] - bbox[0]
    except AttributeError:
        text_width, _ = draw.textsize(size_text, font=font)
    
    draw.text(((width - text_width) // 2, center_y + 30), size_text, fill='black', font=font)
    
    return img

def create_font_test(width=400, height=300):
    """Create test image for font rendering verification"""
    img = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(img)
    
    # Test different font sizes
    sizes = [16, 20, 24, 28, 32]
    chinese_text = "中文字体测试"
    english_text = "Font Size Test"
    
    y_offset = 20
    for size in sizes:
        font = get_yuwei_font(size)
        
        # English text
        draw.text((20, y_offset), f"{english_text} {size}px", fill='black', font=font)
        
        # Chinese text
        draw.text((20, y_offset + size + 5), chinese_text, fill='red', font=font)
        
        y_offset += (size * 2) + 20
    
    return img

def generate_test_images():
    """Generate all test images"""
    print("Generating EPD test images...")
    
    # Standard EPD sizes
    sizes = {
        "2.13": (250, 122),
        "4.2": (400, 300)
    }
    
    test_types = {
        "chinese": create_chinese_test_image,
        "mixed": create_mixed_language_test,
        "layout": create_layout_test,
        "font": create_font_test
    }
    
    generated_files = []
    
    for size_name, (width, height) in sizes.items():
        for test_name, test_func in test_types.items():
            print(f"\nGenerating {test_name} test for {size_name} display ({width}x{height})...")
            
            if test_name in ["chinese", "mixed"]:
                img = test_func(width, height, 24)
            else:
                img = test_func(width, height)
            
            filename = f"test_{test_name}_{size_name.replace('.', '_')}.png"
            img.save(filename)
            generated_files.append(filename)
            print(f"✅ Saved: {filename}")
    
    return generated_files

def test_specific_text(text, width=400, height=300, font_size=24, output_file=None):
    """Generate test image for specific text"""
    print(f"Generating test image for text: '{text}'")
    
    img = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(img)
    
    # Get font
    font = get_yuwei_font(font_size)
    
    # Draw border
    draw.rectangle([5, 5, width-5, height-5], outline='black', width=1)
    
    # Handle multiline text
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
            draw.text((line_x, current_y), line, font=font, fill='black')
        
        # Move to next line position
        current_y += line_heights[i] + (font_size // 4)  # Add line spacing
    
    # Add info text
    info_font = get_yuwei_font(12)
    info_text = f"Font: {font_size}px, Size: {width}x{height}"
    draw.text((10, height - 25), info_text, fill='black', font=info_font)
    
    # Save image
    if not output_file:
        # Generate filename from text (handle newlines properly)
        safe_text = text.replace('\n', '_NL_')  # Replace newlines with shorter readable marker
        # Remove only problematic filename characters
        forbidden_chars = r'/\:*?"<>|'
        safe_text = "".join(c if c not in forbidden_chars else '_' for c in safe_text).strip()
        safe_text = safe_text.replace(' ', '_')[:30]  # Increased length for multiline text
        output_file = f"test_text_{safe_text}.png"
    
    img.save(output_file)
    print(f"✅ Saved: {output_file}")
    return output_file

def test_markdown_file(markdown_file, width=400, height=300, output_file=None):
    """Generate test PNG for markdown file using system fonts"""
    print(f"Generating test image for markdown file: '{markdown_file}'")
    
    # Import EPD client here to avoid circular imports
    import sys
    sys.path.append(os.path.dirname(__file__))
    
    # Create a mock EPD client to use markdown rendering
    class MockEPDClient:
        def __init__(self):
            self.display_config = {'width': width, 'height': height, 'colors': 3}
        
        def get_system_font(self, size: int = 24, bold: bool = True):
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
                        print(f"Using system font: {os.path.basename(font_path)} (size: {size}px)")
                        return font
                except Exception as e:
                    continue
            
            # Final fallback to default font
            print(f"Using default font (size: {size}px) for markdown rendering")
            return ImageFont.load_default()
        
        def parse_markdown_text(self, markdown_text: str):
            """Parse markdown text into styled text elements"""
            import re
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
        
        def create_markdown_image(self, markdown_file: str):
            """Create an image from markdown file content"""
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
    
    # Create mock client and generate image
    client = MockEPDClient()
    img = client.create_markdown_image(markdown_file)
    
    # Save image
    if not output_file:
        # Generate filename from markdown filename
        base_name = os.path.splitext(os.path.basename(markdown_file))[0]
        output_file = f"test_markdown_{base_name}.png"
    
    img.save(output_file)
    print(f"✅ Saved: {output_file}")
    return output_file

def main():
    parser = argparse.ArgumentParser(description="Generate EPD test images")
    parser.add_argument("--text", help="Generate test image for specific text")
    parser.add_argument("--markdown", help="Generate test image for markdown file")
    parser.add_argument("--size", default="4.2", choices=["2.13", "4.2"], help="Display size")
    parser.add_argument("--font-size", type=int, default=24, help="Font size")
    parser.add_argument("--output", help="Output filename")
    parser.add_argument("--all", action="store_true", help="Generate all test images")
    
    args = parser.parse_args()
    
    if args.all:
        generated_files = generate_test_images()
        print(f"\n🎉 Generated {len(generated_files)} test images:")
        for file in generated_files:
            print(f"  • {file}")
        print("\nTest these images before sending to device:")
        print("python epd_ble_client_bleak.py --image <filename>")
        
    elif args.markdown:
        # Get display dimensions
        if args.size == "2.13":
            width, height = 250, 122
        else:
            width, height = 400, 300
        
        output_file = test_markdown_file(args.markdown, width, height, args.output)
        print(f"\nTest the markdown image:")
        print(f"python epd_ble_client_bleak.py --image {output_file}")
        print(f"Or display directly:")
        print(f"python epd_ble_client_bleak.py --markdown {args.markdown}")
        
    elif args.text:
        # Get display dimensions
        sizes = {"2.13": (250, 122), "4.2": (400, 300)}
        width, height = sizes[args.size]
        
        output_file = test_specific_text(
            args.text, 
            width, 
            height, 
            args.font_size, 
            args.output
        )
        print(f"\nTest the image:")
        print(f"python epd_ble_client_bleak.py --image {output_file}")
        
    else:
        # Generate default Chinese test
        print("Generating default Chinese test image...")
        width, height = (400, 300)  # 4.2" default
        output_file = test_specific_text("你好世界", width, height, 24, "test_chinese_default.png")
        print(f"\nTest the image:")
        print(f"python epd_ble_client_bleak.py --image {output_file}")

if __name__ == "__main__":
    main()