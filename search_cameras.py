import json
import http.client
import sys
import os
from pymongo import MongoClient
from typing import List, Dict, Tuple
import numpy as np

# 设置Windows控制台UTF-8编码
if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')
    sys.stderr = codecs.getwriter('utf-8')(sys.stderr.buffer, 'strict')

class CameraSearchEngine:
    def __init__(self, db_name='IR', collection_name='cameras'):
        """
        初始化相机搜索引擎
        """
        self.client = MongoClient('mongodb://localhost:27017/')
        self.db = self.client[db_name]
        self.collection = self.db[collection_name]
        
        # 规范的维度名称映射
        self.dimension_mapping = {
            '規格總覽 GENERAL SPECIFICATIONS': '規格總覽 GENERAL SPECIFICATIONS',
            '曝光控制 EXPOSURE CONTROLS': '曝光控制 EXPOSURE CONTROLS',
            '影像規格 IMAGE SPECIFICATIONS': '影像規格 IMAGE SPECIFICATIONS',
            '閃光燈 FLASHES': '閃光燈 FLASHES',
            '觀景器 VIEWFINDER': '觀景器 VIEWFINDER',
            '電源 POWER SUPPLIES': '電源 POWER SUPPLIES',
            '機身資料 PHYSICAL SPECIFICATIONS': '機身資料 PHYSICAL SPECIFICATIONS',
            '其它資料 OTHERS': '其它資料 OTHERS'
        }
        
        print(f"✓ 已连接到 MongoDB: {db_name}.{collection_name}")
        total_cameras = self.collection.count_documents({})
        print(f"✓ 数据库中共有 {total_cameras} 个相机")
    
    def call_llm_for_analysis(self, user_query: str) -> Dict:
        """
        调用大模型分析用户查询，返回：
        1. 各维度权重
        2. 扩写后的详细描述
        """
        try:
            conn = http.client.HTTPSConnection("chrisapius.top")
            
            # 构造提示词
            system_prompt = """你是一个专业的相机检索助手。用户会用自然语言描述他想要的相机。

你的任务是：
1. 分析用户需求，为以下8个相机规格维度分配权重（总和为1.0）：
   - 規格總覽 GENERAL SPECIFICATIONS（基本规格：传感器、像素、类型等）
   - 曝光控制 EXPOSURE CONTROLS（曝光相关：ISO、快门、测光等）
   - 影像規格 IMAGE SPECIFICATIONS（影像格式：照片/视频格式、分辨率等）
   - 閃光燈 FLASHES（闪光灯相关功能）
   - 觀景器 VIEWFINDER（取景器规格）
   - 電源 POWER SUPPLIES（电池、续航等）
   - 機身資料 PHYSICAL SPECIFICATIONS（机身尺寸、重量、防护等级等）
   - 其它資料 OTHERS（其他特殊功能）

2. 扩写用户的查询，使其更详细、更专业，便于向量检索。扩写要点：
   - 补充相关专业术语
   - 明确具体需求指标
   - 保持原始意图

请严格按照以下JSON格式输出（不要有任何其他文字）：
{
  "weights": {
    "規格總覽 GENERAL SPECIFICATIONS": 0.15,
    "曝光控制 EXPOSURE CONTROLS": 0.20,
    "影像規格 IMAGE SPECIFICATIONS": 0.15,
    "閃光燈 FLASHES": 0.05,
    "觀景器 VIEWFINDER": 0.05,
    "電源 POWER SUPPLIES": 0.10,
    "機身資料 PHYSICAL SPECIFICATIONS": 0.25,
    "其它資料 OTHERS": 0.05
  },
  "expanded_query": "扩写后的详细查询文本..."
}"""

            payload = json.dumps({
                "model": "gpt-5",
                "messages": [
                    {
                        "role": "system",
                        "content": system_prompt
                    },
                    {
                        "role": "user",
                        "content": f"用户查询：{user_query}"
                    }
                ],
                "temperature": 0.3
            })
            
            headers = {
                'Authorization': 'sk-IpWgTfC2seOaDD4MGu2Epar2uPqhh4T9uOOtDdSPBk3i8bta',
                'Content-Type': 'application/json'
            }
            
            conn.request("POST", "/v1/chat/completions", payload, headers)
            res = conn.getresponse()
            data = res.read()
            
            response_json = json.loads(data.decode("utf-8"))
            
            if 'choices' in response_json and len(response_json['choices']) > 0:
                content = response_json['choices'][0]['message']['content']
                
                # 尝试解析JSON（可能包含markdown代码块）
                content = content.strip()
                if content.startswith('```json'):
                    content = content[7:]
                if content.startswith('```'):
                    content = content[3:]
                if content.endswith('```'):
                    content = content[:-3]
                content = content.strip()
                
                result = json.loads(content)
                
                # 验证权重总和
                total_weight = sum(result['weights'].values())
                if abs(total_weight - 1.0) > 0.01:
                    print(f"⚠ 警告：权重总和为 {total_weight}，已归一化")
                    # 归一化
                    for key in result['weights']:
                        result['weights'][key] /= total_weight
                
                return result
            else:
                print(f"LLM API响应错误: {response_json}")
                return None
                
        except Exception as e:
            print(f"调用LLM错误: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def get_embedding(self, text: str) -> List[float]:
        """
        获取文本的嵌入向量
        """
        try:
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
            
            response_json = json.loads(data.decode("utf-8"))
            if 'data' in response_json and len(response_json['data']) > 0:
                return response_json['data'][0]['embedding']
            else:
                print(f"Embedding API响应错误: {response_json}")
                return None
                
        except Exception as e:
            print(f"获取嵌入向量错误: {e}")
            return None
    
    def cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """
        计算余弦相似度
        """
        vec1 = np.array(vec1)
        vec2 = np.array(vec2)
        
        dot_product = np.dot(vec1, vec2)
        norm1 = np.linalg.norm(vec1)
        norm2 = np.linalg.norm(vec2)
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)
    
    def calculate_weighted_similarity(self, query_vector: List[float], 
                                     camera_embeddings: Dict, 
                                     weights: Dict[str, float]) -> Tuple[float, Dict]:
        """
        计算加权相似度
        返回：(总相似度, 各维度相似度详情)
        """
        total_similarity = 0.0
        dimension_scores = {}
        
        for dimension_name, weight in weights.items():
            if dimension_name in camera_embeddings:
                camera_vector = camera_embeddings[dimension_name].get('vector', [])
                if camera_vector:
                    similarity = self.cosine_similarity(query_vector, camera_vector)
                    weighted_score = similarity * weight
                    total_similarity += weighted_score
                    
                    dimension_scores[dimension_name] = {
                        'similarity': similarity,
                        'weight': weight,
                        'weighted_score': weighted_score
                    }
        
        return total_similarity, dimension_scores
    
    def search(self, user_query: str, top_k: int = 6) -> List[Dict]:
        """
        执行搜索
        """
        # print("\n" + "="*80)
        # print("步骤 1: 分析用户查询...")
        # print("="*80)
        # print(f"原始查询: {user_query}\n")
        sys.stdout.flush()  # 强制刷新输出
        
        # 调用LLM分析查询
        analysis_result = self.call_llm_for_analysis(user_query)
        if not analysis_result:
            print("❌ 查询分析失败")
            sys.stdout.flush()
            return []
        
        weights = analysis_result['weights']
        expanded_query = analysis_result['expanded_query']
        
        # print("✓ 查询分析完成")
        # print(f"\n扩写后的查询:\n{expanded_query}\n")
        # print("各维度权重:")
        # for dim, weight in weights.items():
        #     print(f"  {dim}: {weight:.3f}")
        sys.stdout.flush()  # 强制刷新输出
        
        # 生成查询向量
        # print("\n" + "="*80)
        # print("步骤 2: 生成查询向量...")
        # print("="*80)
        sys.stdout.flush()  # 强制刷新输出
        query_vector = self.get_embedding(expanded_query)
        if not query_vector:
            print("❌ 查询向量生成失败")
            sys.stdout.flush()
            return []
        # print(f"✓ 查询向量生成完成 (维度: {len(query_vector)})")
        sys.stdout.flush()  # 强制刷新输出
        
        # 从数据库获取所有相机
        # print("\n" + "="*80)
        # print("步骤 3: 计算相似度...")
        # print("="*80)
        sys.stdout.flush()  # 强制刷新输出
        all_cameras = list(self.collection.find({}))
        # print(f"✓ 从数据库读取 {len(all_cameras)} 个相机")
        sys.stdout.flush()  # 强制刷新输出
        
        # 计算每个相机的相似度
        camera_scores = []
        for camera in all_cameras:
            embeddings = camera.get('embeddings', {})
            if not embeddings:
                continue
            
            total_similarity, dimension_scores = self.calculate_weighted_similarity(
                query_vector, embeddings, weights
            )
            
            camera_scores.append({
                'camera': camera,
                'total_similarity': total_similarity,
                'dimension_scores': dimension_scores
            })
        
        # 按相似度排序
        camera_scores.sort(key=lambda x: x['total_similarity'], reverse=True)
        
        # 返回Top K
        top_results = camera_scores[:top_k]
        
        print(f"✓ 相似度计算完成，返回 Top {len(top_results)} 结果\n")
        sys.stdout.flush()  # 强制刷新输出
        
        
        return top_results
    
    def display_results(self, results: List[Dict], show_details: bool = True):
        """
        显示搜索结果
        """
        print("="*80)
        print("搜索结果")
        print("="*80)
        sys.stdout.flush()  # 强制刷新输出
        
        for i, result in enumerate(results, 1):
            camera = result['camera']
            similarity = result['total_similarity']
            dimension_scores = result['dimension_scores']
            
            print(f"\n【第 {i} 名】")
            print(f"相机: {camera.get('camera_name', 'Unknown')}")
            print(f"品牌: {camera.get('brand', 'Unknown')}")
            print(f"总相似度: {similarity:.4f}")
            print(f"图片: {camera.get('image_url', '')}")
            
            if camera.get('url'):
                print(f"详情链接: {camera['url']}")
            
            if show_details and dimension_scores:
                print(f"\n各维度得分:")
                # 按加权得分排序
                sorted_dims = sorted(dimension_scores.items(), 
                                   key=lambda x: x[1]['weighted_score'], 
                                   reverse=True)
                for dim_name, scores in sorted_dims:
                    print(f"  {dim_name}")
                    print(f"    相似度: {scores['similarity']:.4f} × 权重: {scores['weight']:.3f} = {scores['weighted_score']:.4f}")
            
            print("-" * 80)
            sys.stdout.flush()  # 强制刷新输出
    
    def close(self):
        """
        关闭数据库连接
        """
        self.client.close()


def main():
    """
    主函数
    """
    # 检查命令行参数
    if len(sys.argv) < 2:
        print("使用方法: python search_cameras.py \"你的查询\"")
        print("\n示例:")
        print('  python search_cameras.py "我想要一个能够和我一起旅行的相机，我想用它来拍摄风光美景，我希望他能够耐用，适合户外环境，适应极端天气"')
        print('  python search_cameras.py "适合拍摄体育赛事的专业相机"')
        print('  python search_cameras.py "轻便的vlog相机，视频性能要好"')
        sys.exit(1)
    
    user_query = sys.argv[1]
    top_k = 10
    
    # 如果有第二个参数，作为返回结果数量
    if len(sys.argv) >= 3:
        try:
            top_k = int(sys.argv[2])
        except:
            print(f"⚠ 警告：无效的结果数量 '{sys.argv[2]}'，使用默认值 10")
    
    try:
        # 创建搜索引擎
        search_engine = CameraSearchEngine()
        
        # 执行搜索
        results = search_engine.search(user_query, top_k=top_k)
        
        # 显示结果
        if results:
            search_engine.display_results(results, show_details=True)
        else:
            print("\n❌ 没有找到匹配的结果")
        
        # 关闭连接
        search_engine.close()
        
    except KeyboardInterrupt:
        print("\n\n用户中断")
    except Exception as e:
        print(f"\n❌ 发生错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()