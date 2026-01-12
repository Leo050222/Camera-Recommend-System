import json
import glob
import os
from pymongo import MongoClient, ASCENDING
import sys

# 设置Windows控制台UTF-8编码
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

def import_specifications():
    """
    将JSON文件中的原始规格数据导入MongoDB
    """
    # 连接MongoDB
    client = MongoClient('mongodb://localhost:27017/')
    db = client['IR']
    collection = db['cameras']
    
    print("="*80)
    print("导入原始规格数据到MongoDB")
    print("="*80)
    print()
    
    # 获取所有品牌目录
    detailed_info_dir = 'crawler/detailed_info'
    brands = [d for d in os.listdir(detailed_info_dir) 
              if os.path.isdir(os.path.join(detailed_info_dir, d))]
    
    print(f"📁 找到 {len(brands)} 个品牌目录")
    print()
    
    success_count = 0
    fail_count = 0
    not_found_count = 0
    
    for brand in brands:
        brand_dir = os.path.join(detailed_info_dir, brand)
        json_files = glob.glob(os.path.join(brand_dir, '*.json'))
        
        print(f"处理品牌: {brand} ({len(json_files)} 个文件)")
        
        for json_file in json_files:
            try:
                # 读取JSON文件
                with open(json_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                camera_name = data.get('camera_name')
                specifications = data.get('specifications', {})
                
                if not camera_name:
                    print(f"  ⚠ 跳过：{json_file} (没有camera_name)")
                    fail_count += 1
                    continue
                
                # 查找数据库中的相机
                camera = collection.find_one({'camera_name': camera_name})
                
                if not camera:
                    print(f"  ⚠ 未找到: {camera_name}")
                    not_found_count += 1
                    continue
                
                # 更新数据库，添加specifications字段
                collection.update_one(
                    {'_id': camera['_id']},
                    {'$set': {'specifications': specifications}}
                )
                
                success_count += 1
                
                if success_count % 50 == 0:
                    print(f"  ✓ 已处理 {success_count} 个相机")
                
            except Exception as e:
                print(f"  ❌ 错误 ({os.path.basename(json_file)}): {e}")
                fail_count += 1
        
        print()
    
    print("="*80)
    print("数据导入完成！")
    print(f"成功: {success_count}")
    print(f"失败: {fail_count}")
    print(f"未找到: {not_found_count}")
    print("="*80)
    print()
    
    # 创建索引
    print("="*80)
    print("创建索引")
    print("="*80)
    print()
    
    # 为camera_name创建唯一索引
    print("为 camera_name 字段创建唯一索引...")
    try:
        collection.create_index([('camera_name', ASCENDING)], unique=True, name='camera_name_unique')
        print("✓ camera_name 唯一索引创建成功")
    except Exception as e:
        print(f"⚠ camera_name 索引已存在或创建失败: {e}")
    
    # 为brand创建普通索引
    print("为 brand 字段创建索引...")
    try:
        collection.create_index([('brand', ASCENDING)], name='brand_index')
        print("✓ brand 索引创建成功")
    except Exception as e:
        print(f"⚠ brand 索引已存在或创建失败: {e}")
    
    print()
    
    # 列出所有索引
    print("当前所有索引:")
    indexes = collection.list_indexes()
    for idx in indexes:
        print(f"  - {idx['name']}: {idx.get('key', {})}")
    
    print()
    print("="*80)
    
    client.close()

if __name__ == "__main__":
    try:
        import_specifications()
    except KeyboardInterrupt:
        print("\n\n用户中断")
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()
