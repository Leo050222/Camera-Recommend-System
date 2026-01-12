import json
import http.client
import time
import threading
from pathlib import Path
from pymongo import MongoClient
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime

class EmbeddingGenerator:
    def __init__(self, max_workers=5, delay_between_requests=0.3):
        self.max_workers = max_workers
        self.delay_between_requests = delay_between_requests
        self.request_lock = threading.Lock()
        self.last_request_time = 0
        self.api_calls_count = 0
        
    def get_embedding(self, text):
        """
        调用API获取文本的嵌入向量
        """
        try:
            # 控制请求频率
            with self.request_lock:
                current_time = time.time()
                time_since_last = current_time - self.last_request_time
                if time_since_last < self.delay_between_requests:
                    time.sleep(self.delay_between_requests - time_since_last)
                self.last_request_time = time.time()
                self.api_calls_count += 1
            
            conn = http.client.HTTPSConnection("chrisapius.top")
            payload = json.dumps({
                "input": text,
                "model": "text-embedding-3-large",
                "encoding_format": "float"
            })
            headers = {
                'Authorization': 'sk-IpWgTfC2seOaDD4MGu2Epar2uPqhh4T9uOOtDdSPBk3i8bta',
                'Content-Type': 'application/json'
            }
            
            conn.request("POST", "/v1/embeddings", payload, headers)
            res = conn.getresponse()
            data = res.read()
            
            # 解析响应
            response_json = json.loads(data.decode("utf-8"))
            if 'data' in response_json and len(response_json['data']) > 0:
                embedding = response_json['data'][0]['embedding']
                return embedding
            else:
                print(f"API响应格式错误: {response_json}")
                return None
                
        except Exception as e:
            print(f"API调用错误: {e}")
            return None
    
    def process_single_dimension(self, dimension_info):
        """
        处理单个维度的嵌入
        """
        dimension_name, description, camera_name = dimension_info
        
        try:
            vector = self.get_embedding(description)
            
            if vector:
                return {
                    'success': True,
                    'dimension_name': dimension_name,
                    'description': description,
                    'vector': vector
                }
            else:
                return {
                    'success': False,
                    'dimension_name': dimension_name,
                    'error': '向量生成失败'
                }
                
        except Exception as e:
            return {
                'success': False,
                'dimension_name': dimension_name,
                'error': str(e)
            }
    
    def process_camera_embeddings(self, camera_data):
        """
        并行处理一个相机所有维度的嵌入
        """
        camera_name = camera_data['camera_name']
        specifications = camera_data.get('specifications', {})
        
        # 准备需要嵌入的维度
        dimensions_to_process = []
        for dimension_name, dimension_data in specifications.items():
            if isinstance(dimension_data, dict) and 'AI_描述' in dimension_data:
                description = dimension_data['AI_描述']
                dimensions_to_process.append((dimension_name, description, camera_name))
        
        if not dimensions_to_process:
            return None
        
        # 并行处理所有维度
        embeddings_result = {}
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            future_to_dim = {
                executor.submit(self.process_single_dimension, dim_info): dim_info[0]
                for dim_info in dimensions_to_process
            }
            
            for future in as_completed(future_to_dim):
                result = future.result()
                if result['success']:
                    embeddings_result[result['dimension_name']] = {
                        'description': result['description'],
                        'vector': result['vector']
                    }
        
        # 构建MongoDB文档
        camera_doc = {
            'camera_name': camera_name,
            'image_url': camera_data.get('image_url', ''),
            'url': camera_data.get('url', ''),
            'brand': camera_data.get('brand', ''),
            'embeddings': embeddings_result,
            'created_at': datetime.now(),
            'vector_count': len(embeddings_result)
        }
        
        return camera_doc

def load_camera_data(json_file_path):
    """
    从JSON文件加载相机数据
    """
    try:
        with open(json_file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # 添加品牌信息
        data['brand'] = json_file_path.parent.name
        
        return data
    except Exception as e:
        print(f"读取文件错误 {json_file_path}: {e}")
        return None

def check_if_processed(collection, camera_name):
    """
    检查相机是否已经处理过
    """
    return collection.find_one({'camera_name': camera_name}) is not None

def save_to_mongodb(collection, camera_doc):
    """
    保存到MongoDB
    """
    try:
        collection.update_one(
            {'camera_name': camera_doc['camera_name']},
            {'$set': camera_doc},
            upsert=True
        )
        return True
    except Exception as e:
        print(f"MongoDB写入错误: {e}")
        return False

def process_single_camera(args):
    """
    处理单个相机（用于外部并发）
    """
    json_file, generator, collection, index, total = args
    
    try:
        # 加载相机数据
        camera_data = load_camera_data(json_file)
        if not camera_data:
            return {'status': 'error', 'camera': json_file.name}
        
        camera_name = camera_data.get('camera_name', '')
        if not camera_name:
            return {'status': 'skip', 'reason': 'no_name', 'camera': json_file.name}
        
        # 检查是否已处理
        if check_if_processed(collection, camera_name):
            return {'status': 'skip', 'reason': 'already_processed', 'camera': camera_name}
        
        print(f"[{index}/{total}] 处理: {camera_name}")
        
        # 生成嵌入向量
        camera_doc = generator.process_camera_embeddings(camera_data)
        
        if camera_doc:
            # 保存到MongoDB
            if save_to_mongodb(collection, camera_doc):
                print(f"  ✓ {camera_name}: {camera_doc['vector_count']} 个向量已保存")
                return {'status': 'success', 'camera': camera_name, 'count': camera_doc['vector_count']}
            else:
                return {'status': 'error', 'camera': camera_name}
        else:
            return {'status': 'error', 'reason': 'no_dimensions', 'camera': camera_name}
            
    except Exception as e:
        print(f"处理错误 {json_file.name}: {e}")
        return {'status': 'error', 'camera': json_file.name, 'error': str(e)}

def process_all_cameras(base_path, db_name='IR', collection_name='cameras', 
                       inner_workers=4, outer_workers=3):
    """
    处理所有相机数据（双层并发）
    inner_workers: 每个相机内部的并发数（处理不同维度）
    outer_workers: 外部并发数（同时处理多个相机）
    """
    # 连接MongoDB
    try:
        client = MongoClient('mongodb://localhost:27017/')
        db = client[db_name]
        collection = db[collection_name]
        print(f"✓ 已连接到 MongoDB: {db_name}.{collection_name}")
    except Exception as e:
        print(f"MongoDB连接失败: {e}")
        return
    
    # 创建嵌入生成器（共享）
    generator = EmbeddingGenerator(max_workers=inner_workers, delay_between_requests=0.15)
    
    # 获取所有JSON文件
    base_path = Path(base_path)
    all_files = list(base_path.rglob("*.json"))
    total_files = len(all_files)
    
    print(f"\n找到 {total_files} 个JSON文件")
    print(f"内部并发: {inner_workers} 个线程（每个相机的维度并行处理）")
    print(f"外部并发: {outer_workers} 个线程（同时处理多个相机）")
    print("=" * 80)
    
    # 统计信息
    processed_count = 0
    skipped_count = 0
    success_count = 0
    error_count = 0
    start_time = time.time()
    
    # 准备任务参数
    tasks = [(json_file, generator, collection, i, total_files) 
             for i, json_file in enumerate(all_files, 1)]
    
    # 外部并发处理相机
    try:
        with ThreadPoolExecutor(max_workers=outer_workers) as executor:
            future_to_file = {executor.submit(process_single_camera, task): task[0] 
                             for task in tasks}
            
            for future in as_completed(future_to_file):
                result = future.result()
                processed_count += 1
                
                if result['status'] == 'success':
                    success_count += 1
                elif result['status'] == 'skip':
                    skipped_count += 1
                else:
                    error_count += 1
                
                # 显示进度
                if processed_count % 20 == 0 or processed_count == total_files:
                    elapsed_time = time.time() - start_time
                    avg_time = elapsed_time / processed_count if processed_count > 0 else 0
                    remaining = total_files - processed_count
                    estimated_time = remaining * avg_time
                    
                    print(f"\n--- 进度报告 ---")
                    print(f"已处理: {processed_count}/{total_files}")
                    print(f"成功: {success_count} | 跳过: {skipped_count} | 错误: {error_count}")
                    print(f"API调用次数: {generator.api_calls_count}")
                    print(f"平均速度: {processed_count/elapsed_time*60:.1f} 相机/分钟")
                    print(f"预计剩余时间: {estimated_time/60:.1f} 分钟")
                    print("-" * 80)
                    
    except KeyboardInterrupt:
        print(f"\n\n用户中断处理")
    except Exception as e:
        print(f"处理异常: {e}")
    
    # 最终统计
    total_time = time.time() - start_time
    print(f"\n\n" + "=" * 80)
    print(f"处理完成!")
    print(f"总耗时: {total_time/60:.1f} 分钟")
    print(f"已处理: {processed_count} 个相机")
    print(f"成功: {success_count} 个")
    print(f"跳过: {skipped_count} 个")
    print(f"错误: {error_count} 个")
    print(f"API调用总数: {generator.api_calls_count}")
    print(f"平均速度: {processed_count/total_time*60:.1f} 相机/分钟")
    
    # 显示数据库统计
    print(f"\n数据库统计:")
    total_docs = collection.count_documents({})
    print(f"总相机数: {total_docs}")
    
    # 按品牌统计
    pipeline = [
        {'$group': {'_id': '$brand', 'count': {'$sum': 1}}},
        {'$sort': {'count': -1}}
    ]
    print(f"\n按品牌统计:")
    for result in collection.aggregate(pipeline):
        print(f"  {result['_id']}: {result['count']} 个")

def main():
    # 配置参数
    base_path = r"C:\Users\Leo\Desktop\Course\CISC3014\Project\crawler\detailed_info_simple"
    db_name = 'IR'
    collection_name = 'cameras'
    inner_workers = 8  # 每个相机内部的并发数
    outer_workers = 5  # 外部并发数（同时处理5个相机）
    
    print("开始生成嵌入向量并存储到MongoDB（双层并发）...")
    print(f"源路径: {base_path}")
    print(f"目标数据库: {db_name}.{collection_name}")
    print()
    
    process_all_cameras(
        base_path=base_path,
        db_name=db_name,
        collection_name=collection_name,
        inner_workers=inner_workers,
        outer_workers=outer_workers
    )

if __name__ == "__main__":
    main()
