import requests
import json
import os
from bs4 import BeautifulSoup

def extract_camera_specs(spec_url, brand):
    """
    从specification页面提取相机规格信息
    
    Args:
        spec_url: specification页面的URL（可以是完整URL或相对路径）
        brand: 相机品牌名称
    
    Returns:
        包含相机规格的字典
    """
    # 构建完整URL
    if spec_url.startswith('http'):
        url = spec_url
    else:
        base_url = "https://www.dcfever.com/cameras/"
        url = base_url + spec_url
    
    try:
        response = requests.get(url)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # 初始化数据结构
        camera_data = {
            "url": url,
            "brand": brand,
            "specifications": {}
        }
        
        # 查找规格表格
        spec_table = soup.find('table', class_='spec_table')
        if not spec_table:
            print(f"未找到规格表格: {url}")
            return None
        
        current_section = None
        
        # 遍历表格行
        for row in spec_table.find_all('tr'):
            # 检查是否是分类标题行（如"規格總覽 GENERAL SPECIFICATIONS"）
            if row.find('td', class_='subsection'):
                section_title = row.find('td', class_='subsection').get_text(strip=True)
                # 移除图标和多余空格
                section_title = section_title.replace('\n', ' ').strip()
                current_section = section_title
                camera_data["specifications"][current_section] = {}
            
            # 检查是否是数据行
            elif current_section and row.find('strong'):
                item_cell = row.find('td', class_='item')
                value_cell = row.find_all('td')[1] if len(row.find_all('td')) > 1 else None
                
                if item_cell and value_cell:
                    # 提取字段名和值
                    field_name = item_cell.get_text(strip=True)
                    field_value = value_cell.get_text(strip=True)
                    
                    # 清理字段名中的"**"标记
                    field_name = field_name.replace('**', '').strip()
                    
                    # 存储到对应分类下
                    camera_data["specifications"][current_section][field_name] = field_value
        
        return camera_data
    
    except Exception as e:
        print(f"提取规格时出错 {url}: {e}")
        return None


def save_camera_spec(camera_data, output_dir):
    """
    将相机规格保存为JSON文件
    
    Args:
        camera_data: 相机规格数据字典
        output_dir: 输出目录路径
    """
    if not camera_data:
        return
    
    # 从URL中提取相机ID
    spec_id = camera_data["url"].split("id=")[-1]
    
    # 确保输出目录存在
    os.makedirs(output_dir, exist_ok=True)
    
    # 保存为JSON
    filename = f"{output_dir}/spec_{spec_id}.json"
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(camera_data, f, ensure_ascii=False, indent=2)
    
    print(f"保存相机规格: {filename}")
    return filename


# 测试代码
if __name__ == "__main__":
    # 测试单个URL
    test_url = "specification.php?id=2447"
    camera_data = extract_camera_specs(test_url, "Canon")
    
    if camera_data:
        print(f"\n提取到的相机型号: {camera_data['specifications'].get('規格總覽 GENERAL SPECIFICATIONS', {}).get('型號', 'Unknown')}")
        print(f"规格分类数量: {len(camera_data['specifications'])}")
        
        # 保存到测试目录
        save_camera_spec(camera_data, "crawler/output/Canon/specs")
        
        # 打印前几个字段示例
        print("\n示例规格数据:")
        for section, fields in list(camera_data['specifications'].items())[:2]:
            print(f"\n{section}:")
            for field, value in list(fields.items())[:3]:
                print(f"  {field}: {value}")
