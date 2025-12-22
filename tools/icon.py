def icon_create(icon_path: str):
    """生成一个简单的纯色 16x16 图标，并保存为文件。"""
    try:
        from PIL import Image, ImageDraw

        # 创建一个16x16的图像，填充为蓝色
        img = Image.new('RGB', (16, 16), color='#2d89ef')
        draw = ImageDraw.Draw(img)
        # 画一个白色的叉号
        draw.line((4, 4, 12, 12), fill='white', width=2)
        draw.line((12, 4, 4, 12), fill='white', width=2)

        # 保存图标文件
        img.save(icon_path, format='ICO')
        return True
    except Exception as e:
        print(f"生成图标失败: {e}")
        return False
    
# 示例使用
if __name__ == "__main__":
    icon_path = "app_icon.ico"
    if icon_create(icon_path):
        print(f"图标已保存到 {icon_path}")
    else:
        print("图标生成失败")