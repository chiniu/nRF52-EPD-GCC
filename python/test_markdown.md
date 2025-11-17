# EPD Markdown Test

## Features 功能

This is a **test document** to demonstrate markdown rendering on EPD displays.

### Supported Elements

- Headers (H1, H2, H3, H4)
- **Bold text** and *italic text*
- Lists and bullet points
- `Inline code` and code blocks

### Mixed Languages 混合语言

English and 中文 can be displayed together seamlessly.

#### Technical Details

- Display: 4.2" BWR EPD
- Resolution: 400x300 pixels  
- Colors: Black, White, Red
- Font: System default fonts

### Code Example

```python
async def display_markdown(file):
    client = EPDClient()
    await client.display_markdown(file)
```

**Note**: Headers are displayed in red for better visibility on EPD.

Thank you for testing! 谢谢测试！