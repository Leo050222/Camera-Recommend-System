"""
DCFever 相机详细规格爬虫
从 specific_url_output 读取相机URL列表，提取详细规格并保存到 detailed_info
"""

import requests
import json
import os
import time
import glob
from bs4 import BeautifulSoup


def extract_camera_specs(spec_url):
    """
    从specification页面提取相机规格信息
    
    Args:
        spec_url: specification页面的完整URL
    
    Returns:
        包含相机规格的字典
    """
    try:
        print(f"  Fetching: {spec_url}")
        response = requests.get(spec_url, timeout=10)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # 初始化数据结构
        camera_data = {
            "url": spec_url,
            "specifications": {}
        }
        
        # 提取相机名称
        title_tag = soup.find('title')
        if title_tag:
            # 从标题中提取相机型号 (格式: "Canon PowerShot V10 香港價錢、評測報告、相機規格...")
            title_text = title_tag.get_text()
            camera_name = title_text.split('香港價錢')[0].strip() if '香港價錢' in title_text else title_text
            camera_data["camera_name"] = camera_name
        
        # 查找规格表格
        spec_table = soup.find('table', class_='spec_table')
        if not spec_table:
            print(f"    ⚠ 未找到规格表格")
            return None
        
        current_section = None
        
        # 遍历表格行
        for row in spec_table.find_all('tr'):
            # 检查是否是分类标题行（如"規格總覽 GENERAL SPECIFICATIONS"）
            subsection = row.find('td', class_='subsection')
            if subsection:
                section_title = subsection.get_text(strip=True)
                # 清理标题
                section_title = section_title.replace('\n', ' ').strip()
                current_section = section_title
                camera_data["specifications"][current_section] = {}
                continue
            
            # 检查是否是数据行
            if current_section:
                item_cell = row.find('td', class_='item')
                if item_cell and item_cell.find('strong'):
                    all_tds = row.find_all('td')
                    if len(all_tds) >= 2:
                        # 提取字段名和值
                        field_name = item_cell.get_text(strip=True).replace('**', '').strip()
                        field_value = all_tds[1].get_text(strip=True)
                        
                        # 存储到对应分类下
                        camera_data["specifications"][current_section][field_name] = field_value
        
        return camera_data
    
    except requests.Timeout:
        print(f"    ✗ 请求超时")
        return None
    except requests.RequestException as e:
        print(f"    ✗ 网络错误: {e}")
        return None
    except Exception as e:
        print(f"    ✗ 提取规格时出错: {e}")
        return None


def process_brand(brand_name, input_dir, output_dir, skip_existing=True):
    """
    处理某个品牌的所有相机
    
    Args:
        brand_name: 品牌名称
        input_dir: 输入目录（specific_url_output/{brand}）
        output_dir: 输出目录（detailed_info/{brand}）
        skip_existing: 是否跳过已存在的文件
    """
    print(f"\n{'='*60}")
    print(f"处理品牌: {brand_name}")
    print(f"{'='*60}")
    
    # 创建输出目录
    os.makedirs(output_dir, exist_ok=True)
    
    # 读取所有页面的JSON文件
    json_files = sorted(glob.glob(f"{input_dir}/page_*.json"))
    
    if not json_files:
        print(f"  ⚠ 未找到任何页面数据")
        return
    
    print(f"  找到 {len(json_files)} 个页面文件")
    
    total_cameras = 0
    downloaded = 0
    skipped = 0
    failed = 0
    
    # 遍历每个页面
    for json_file in json_files:
        page_num = json_file.split('page_')[-1].replace('.json', '')
        print(f"\n  处理第 {page_num} 页...")
        
        # 读取页面数据
        with open(json_file, 'r', encoding='utf-8') as f:
            cameras = json.load(f)
        
        # 处理每台相机
        for camera in cameras:
            spec_url = camera.get('spec_url')
            image_url = camera.get('image_url')  # 获取图片URL
            
            if not spec_url:
                continue
            
            total_cameras += 1
            
            # 提取相机ID
            spec_id = spec_url.split('id=')[-1]
            output_file = f"{output_dir}/spec_{spec_id}.json"
            
            # 检查是否已存在
            if skip_existing and os.path.exists(output_file):
                skipped += 1
                continue
            
            # 提取规格
            camera_data = extract_camera_specs(spec_url)
            
            if camera_data:
                # 添加图片URL到数据中
                camera_data['image_url'] = image_url
                
                # 保存到文件
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(camera_data, f, ensure_ascii=False, indent=2)
                
                camera_name = camera_data.get('camera_name', spec_id)
                print(f"    ✓ {camera_name} -> spec_{spec_id}.json")
                downloaded += 1
            else:
                print(f"    ✗ 提取失败: spec_{spec_id}")
                failed += 1
            
            # 添加延迟避免请求过快
            time.sleep(0.5)
    
    # 统计信息
    print(f"\n  {'─'*56}")
    print(f"  品牌 {brand_name} 处理完成:")
    print(f"    总相机数: {total_cameras}")
    print(f"    成功下载: {downloaded}")
    print(f"    跳过已存在: {skipped}")
    print(f"    失败: {failed}")
    print(f"  {'─'*56}")


def crawl_all_brands(skip_existing=True):
    """
    爬取所有品牌的详细规格
    
    Args:
        skip_existing: 是否跳过已存在的文件
    """
    input_base = "crawler/specific_url_output"
    output_base = "crawler/detailed_info"
    
    # 获取所有品牌目录
    brand_dirs = [d for d in os.listdir(input_base) 
                  if os.path.isdir(os.path.join(input_base, d))]
    
    print(f"\n找到 {len(brand_dirs)} 个品牌:")
    for brand in brand_dirs:
        print(f"  - {brand}")
    
    # 处理每个品牌
    for brand_name in brand_dirs:
        input_dir = f"{input_base}/{brand_name}"
        output_dir = f"{output_base}/{brand_name}"
        
        try:
            process_brand(brand_name, input_dir, output_dir, skip_existing)
        except Exception as e:
            print(f"  ✗ 处理品牌 {brand_name} 时出错: {e}")
            continue


if __name__ == "__main__":
    print("="*60)
    print("DCFever 相机详细规格爬虫")
    print("="*60)
    print("\n数据流:")
    print("  输入: crawler/specific_url_output/{品牌}/page_*.json")
    print("  输出: crawler/detailed_info/{品牌}/spec_*.json")
    print("="*60)
    
    # 开始爬取
    # skip_existing=True: 跳过已下载的文件（推荐）
    # skip_existing=False: 重新下载所有文件
    crawl_all_brands(skip_existing=True)
    
    print("\n" + "="*60)
    print("爬取完成！")
    print("="*60)
