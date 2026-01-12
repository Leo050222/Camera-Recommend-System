import json
from pymongo import MongoClient
import sys

# 设置Windows控制台UTF-8编码
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

def generate_camera_list():
    """
    从MongoDB生成相机列表JSON文件
    """
    client = MongoClient('mongodb://localhost:27017/')
    db = client['IR']
    collection = db['cameras']
    
    print("📊 正在从数据库获取相机列表...")
    
    # 获取所有相机的名称和品牌
    cameras = collection.find({}, {'camera_name': 1, 'brand': 1, '_id': 0}).sort('brand', 1)
    
    camera_list = []
    for camera in cameras:
        camera_list.append({
            'name': camera.get('camera_name', ''),
            'brand': camera.get('brand', '')
        })
    
    print(f"✓ 获取了 {len(camera_list)} 个相机")
    
    # 保存到JSON文件
    output_file = 'frontend/src/data/cameras.json'
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(camera_list, f, ensure_ascii=False, indent=2)
    
    print(f"✓ 已保存到: {output_file}")
    
    # 统计各品牌相机数量
    brand_count = {}
    for camera in camera_list:
        brand = camera['brand']
        brand_count[brand] = brand_count.get(brand, 0) + 1
    
    print("\n品牌统计:")
    for brand, count in sorted(brand_count.items()):
        print(f"  {brand}: {count}")
    
    client.close()

if __name__ == "__main__":
    try:
        generate_camera_list()
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()
