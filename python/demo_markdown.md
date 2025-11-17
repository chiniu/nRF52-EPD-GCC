# 电子纸显示器 EPD Display

## Markdown 功能展示

### Mixed Content 混合内容

**English** and **中文** text rendering with system fonts.

#### Feature List 功能列表

- Headers (H1-H4) 标题
- **Bold text** 粗体文字
- *Italic text* 斜体文字
- Lists and bullets 列表
- `Code elements` 代码元素

### Technical Specs 技术规格

- Display: 4.2" BWR EPD
- Resolution: 400x300 pixels
- Colors: Black/White/Red
- Font: Liberation Sans (system)

```python
# Code example
client = EPDClient()
await client.display_markdown("file.md")
```

**Success!** 成功显示！