import http.client
import re
from pymongo import MongoClient
from urllib.parse import urlparse
import time
import sys

# 设置Windows控制台UTF-8编码
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

def fetch_html(url):
    """
    获取网页HTML内容
    """
    try:
        parsed = urlparse(url)
        conn = http.client.HTTPSConnection(parsed.netloc, timeout=10)
        
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }
        
        conn.request("GET", parsed.path + ('?' + parsed.query if parsed.query else ''), headers=headers)
        response = conn.getresponse()
        
        if response.status == 200:
            html = response.read().decode('utf-8', errors='ignore')
            conn.close()
            return html
        else:
            print(f"  ⚠ HTTP {response.status}: {url}")
            conn.close()
            return None
            
    except Exception as e:
        print(f"  ❌ 请求失败: {e}")
        return None

def extract_image_url(html):
    """
    从HTML中提取图片URL
    匹配第一个 https://cdn09.dcfever.com/media/cameras/ 开头，.jpg 结尾的URL
    """
    if not html:
        return None
    
    pattern = r'https://cdn09\.dcfever\.com/media/cameras/[^"\s]+\.jpg'
    match = re.search(pattern, html)
    
    if match:
        return match.group(0)
    return None

def fix_image_urls():
    """
    修复数据库中所有相机的图片URL
    """
    # 连接MongoDB
    client = MongoClient('mongodb://localhost:27017/')
    db = client['IR']
    collection = db['cameras']
    
    # 获取所有文档
    total = collection.count_documents({})
    print(f"📊 数据库中共有 {total} 个相机文档\n")
    
    cameras = collection.find({})
    
    success_count = 0
    fail_count = 0
    skip_count = 0
    
    for i, camera in enumerate(cameras, 1):
        camera_name = camera.get('camera_name', 'Unknown')
        url = camera.get('url', '')
        old_image_url = camera.get('image_url', '')
        
        print(f"[{i}/{total}] 处理: {camera_name}")
        print(f"  详情页: {url}")
        
        if not url:
            print(f"  ⚠ 跳过：没有URL")
            skip_count += 1
            continue
        
        # 获取HTML
        html = fetch_html(url)
        if not html:
            fail_count += 1
            time.sleep(1)  # 失败后等待1秒
            continue
        
        # 提取图片URL
        new_image_url = extract_image_url(html)
        
        if new_image_url:
            print(f"  ✓ 找到图片: {new_image_url}")
            
            # 更新数据库
            collection.update_one(
                {'_id': camera['_id']},
                {'$set': {'image_url': new_image_url}}
            )
            
            success_count += 1
            print(f"  ✓ 已更新数据库")
        else:
            print(f"  ❌ 未找到图片URL")
            fail_count += 1
        
        print()
        
        # 每10个请求休息一下，避免请求过快
        if i % 10 == 0:
            print(f"--- 已处理 {i}/{total}，休息2秒 ---\n")
            time.sleep(2)
        else:
            time.sleep(0.5)  # 每次请求间隔0.5秒
    
    print("="*80)
    print("处理完成！")
    print(f"成功: {success_count}")
    print(f"失败: {fail_count}")
    print(f"跳过: {skip_count}")
    print("="*80)
    
    client.close()

if __name__ == "__main__":
    print("="*80)
    print("修复相机图片URL脚本")
    print("="*80)
    print()
    
    try:
        fix_image_urls()
    except KeyboardInterrupt:
        print("\n\n用户中断")
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()
