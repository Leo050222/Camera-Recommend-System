import requests
import re
import json
import os
from bs4 import BeautifulSoup

ids = [2, 305, 6, 199, 205, 338, 12, 14, 15, 323, 16, 17, 18, 22, 20, 10]
# ids = [2]  # 测试单个品牌时使用

base_url = "https://www.dcfever.com/cameras/brand.php?id="


pattern1 = r'https://cdn09\.dcfever\.com/media/cameras[^\s]*\.jpg'
pattern2 = r'specification\.php\?[^\s]*\d+'


for id in ids:
    camera_brand = ""
    count = 1
    retry_max = 3
    retry = 0
    while True:
        try:
            # 正确构建URL
            if count == 1:
                url = base_url + str(id)
            else:
                url = base_url + str(id) + "&page=" + str(count)
            
            response = requests.get(url)
            print(f"Fetching URL: {response.url} (Status Code: {response.status_code})")
            text = response.text
            if "對不起, 找不到附合條件的相機。" in text:
                break
            if camera_brand == "" and count == 1:
                soup = BeautifulSoup(text, 'html.parser')
                # 从面包屑导航中提取品牌名称
                brand_link = soup.find('a', href=f'/cameras/brand.php?id={id}')
                if brand_link:
                    camera_brand = brand_link.text.strip()
                    print(f"Found brand for ID {id}: {camera_brand}")
            
            img_urls = list(set(re.findall(pattern1, text)))
            spec_urls = list(set(re.findall(pattern2, text)))       
            
            print(f"Brand: {camera_brand}, Images: {len(img_urls)}, Specs: {len(spec_urls)}")
            
            # 创建输出目录
            if camera_brand:
                output_dir = f"crawler/pecific_url_output/{camera_brand}"
                os.makedirs(output_dir, exist_ok=True)
                
                # 组合数据为字典列表
                data = []
                max_len = max(len(img_urls), len(spec_urls))
                for i in range(max_len):
                    item = {
                        "image_url": img_urls[i] if i < len(img_urls) else None,
                        "spec_url": spec_urls[i] if i < len(spec_urls) else None
                    }
                    data.append(item)
                
                # 保存为JSON文件
                json_filename = f"{output_dir}/page_{count}.json"
                with open(json_filename, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=2)
                
                print(f"Saved {len(data)} items to {json_filename}")
            
            # 保存原始HTML文本
            # with open(f'test_response_{id}_page_{count}.html', 'w', encoding='utf-8') as f:
            #     f.write(text)
                
            count += 1
            retry = 0
            
            
        except Exception as e:
            print(f"Error occurred: {e}. Retrying ({count}/{retry_max})...")
            if retry > retry_max:
                print("Max retries reached. Moving to next ID.")
                break
            else:
                retry += 1
                continue