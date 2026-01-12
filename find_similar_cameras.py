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

class CameraSimilaritySearch:
    def __init__(self, db_name='IR', collection_name='cameras'):
        """
        初始化相机相似度搜索引擎
        """
        self.client = MongoClient('mongodb://localhost:27017/')
        self.db = self.client[db_name]
        self.collection = self.db[collection_name]
        
        print(f"✓ 已连接到 MongoDB: {db_name}.{collection_name}")
        total_cameras = self.collection.count_documents({})
        print(f"✓ 数据库中共有 {total_cameras} 个相机")
        sys.stdout.flush()  # 强制刷新输出
    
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
    
    def calculate_camera_similarity(self, camera1_embeddings: Dict, 
                                    camera2_embeddings: Dict,
                                    dimension_weights: Dict[str, float] = None) -> Tuple[float, Dict]:
        """
        计算两个相机之间的加权相似度
        
        Args:
            camera1_embeddings: 相机1的embeddings字典
            camera2_embeddings: 相机2的embeddings字典
            dimension_weights: 各维度权重，如果为None则均等权重
        
        Returns:
            (总相似度, 各维度相似度详情)
        """
        # 获取共有的维度
        common_dimensions = set(camera1_embeddings.keys()) & set(camera2_embeddings.keys())
        
        if not common_dimensions:
            return 0.0, {}
        
        # 如果没有指定权重，使用均等权重
        if dimension_weights is None:
            dimension_weights = {dim: 1.0 / len(common_dimensions) for dim in common_dimensions}
        else:
            # 归一化权重（只考虑共有维度）
            total_weight = sum(dimension_weights.get(dim, 0) for dim in common_dimensions)
            if total_weight > 0:
                dimension_weights = {
                    dim: dimension_weights.get(dim, 0) / total_weight 
                    for dim in common_dimensions
                }
            else:
                dimension_weights = {dim: 1.0 / len(common_dimensions) for dim in common_dimensions}
        
        total_similarity = 0.0
        dimension_scores = {}
        
        for dimension_name in common_dimensions:
            vec1 = camera1_embeddings[dimension_name].get('vector', [])
            vec2 = camera2_embeddings[dimension_name].get('vector', [])
            
            if vec1 and vec2:
                similarity = self.cosine_similarity(vec1, vec2)
                weight = dimension_weights.get(dimension_name, 0)
                weighted_score = similarity * weight
                total_similarity += weighted_score
                
                dimension_scores[dimension_name] = {
                    'similarity': similarity,
                    'weight': weight,
                    'weighted_score': weighted_score
                }
        
        return total_similarity, dimension_scores
    
    def find_similar_cameras(self, camera_name: str, top_k: int = 10,
                            dimension_weights: Dict[str, float] = None,
                            same_brand_only: bool = False) -> List[Dict]:
        """
        查找与指定相机最相似的相机
        
        Args:
            camera_name: 目标相机名称
            top_k: 返回前K个相似相机
            dimension_weights: 各维度权重（可选）
            same_brand_only: 是否只返回同品牌相机
        
        Returns:
            相似相机列表，按相似度降序排列
        """
        print("\n" + "="*80)
        print(f"查找与 '{camera_name}' 最相似的相机")
        print("="*80)
        sys.stdout.flush()  # 强制刷新输出
        
        # 查找目标相机
        target_camera = self.collection.find_one({'camera_name': camera_name})
        
        if not target_camera:
            print(f"❌ 未找到相机: {camera_name}")
            print(f"\n提示：请确保相机名称完全匹配，可以先查询数据库中的相机列表")
            return []
        
        target_embeddings = target_camera.get('embeddings', {})
        if not target_embeddings:
            print(f"❌ 相机 {camera_name} 没有嵌入向量数据")
            return []
        
        target_brand = target_camera.get('brand', '')
        print(f"✓ 找到目标相机: {camera_name} (品牌: {target_brand})")
        print(f"✓ 嵌入向量维度数: {len(target_embeddings)}")
        sys.stdout.flush()  # 强制刷新输出
        
        # 构建查询条件
        query = {'camera_name': {'$ne': camera_name}}  # 排除自己
        if same_brand_only and target_brand:
            query['brand'] = target_brand
            print(f"✓ 只查找 {target_brand} 品牌的相机")
        
        # 获取所有候选相机
        all_cameras = list(self.collection.find(query))
        print(f"✓ 候选相机数量: {len(all_cameras)}")
        sys.stdout.flush()  # 强制刷新输出
        
        if not all_cameras:
            print("❌ 没有找到候选相机")
            return []
        
        # 计算相似度
        print(f"\n正在计算相似度...")
        sys.stdout.flush()  # 强制刷新输出
        similarity_results = []
        
        for camera in all_cameras:
            embeddings = camera.get('embeddings', {})
            if not embeddings:
                continue
            
            similarity, dimension_scores = self.calculate_camera_similarity(
                target_embeddings, embeddings, dimension_weights
            )
            
            similarity_results.append({
                'camera': camera,
                'similarity': similarity,
                'dimension_scores': dimension_scores
            })
        
        # 按相似度排序
        similarity_results.sort(key=lambda x: x['similarity'], reverse=True)
        
        # 返回Top K
        top_results = similarity_results[:top_k]
        
        print(f"✓ 相似度计算完成，返回 Top {len(top_results)} 结果\n")
        sys.stdout.flush()  # 强制刷新输出
        
        return top_results
    
    def display_results(self, results: List[Dict], show_details: bool = True):
        """
        显示相似相机结果
        """
        print("="*80)
        print("相似相机排名")
        print("="*80)
        sys.stdout.flush()  # 强制刷新输出
        
        if not results:
            print("没有找到相似相机")
            return
        
        for i, result in enumerate(results, 1):
            camera = result['camera']
            similarity = result['similarity']
            dimension_scores = result['dimension_scores']
            
            print(f"\n【第 {i} 名】相似度: {similarity:.4f}")
            print(f"相机: {camera.get('camera_name', 'Unknown')}")
            print(f"品牌: {camera.get('brand', 'Unknown')}")
            print(f"图片: {camera.get('image_url', '')}")
            
            if camera.get('url'):
                print(f"详情链接: {camera['url']}")
            
            if show_details and dimension_scores:
                print(f"\n各维度相似度详情:")
                # 按加权得分排序
                sorted_dims = sorted(dimension_scores.items(), 
                                   key=lambda x: x[1]['weighted_score'], 
                                   reverse=True)
                for dim_name, scores in sorted_dims:
                    print(f"  {dim_name}")
                    print(f"    相似度: {scores['similarity']:.4f} × 权重: {scores['weight']:.3f} = {scores['weighted_score']:.4f}")
            
            print("-" * 80)
    
    def list_all_cameras(self, brand: str = None):
        """
        列出数据库中所有相机（可选按品牌过滤）
        """
        query = {}
        if brand:
            query['brand'] = brand
        
        cameras = list(self.collection.find(query, {'camera_name': 1, 'brand': 1}))
        
        if not cameras:
            print(f"未找到相机" + (f"（品牌: {brand}）" if brand else ""))
            return
        
        print(f"\n数据库中的相机列表" + (f"（品牌: {brand}）" if brand else "") + f"：")
        print("="*80)
        
        # 按品牌分组
        cameras_by_brand = {}
        for cam in cameras:
            brand_name = cam.get('brand', 'Unknown')
            if brand_name not in cameras_by_brand:
                cameras_by_brand[brand_name] = []
            cameras_by_brand[brand_name].append(cam.get('camera_name', 'Unknown'))
        
        for brand_name in sorted(cameras_by_brand.keys()):
            print(f"\n{brand_name} ({len(cameras_by_brand[brand_name])} 个):")
            for cam_name in sorted(cameras_by_brand[brand_name]):
                print(f"  - {cam_name}")
    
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
        print("使用方法:")
        print('  python find_similar_cameras.py "相机名称" [top_k] [--same-brand] [--list] [--list-brand "品牌名"]')
        print("\n参数说明:")
        print("  相机名称: 要查找相似相机的目标相机名（必需）")
        print("  top_k: 返回前K个最相似的相机（可选，默认10）")
        print("  --same-brand: 只返回同品牌的相机（可选）")
        print("  --list: 列出数据库中所有相机")
        print('  --list-brand "品牌名": 列出指定品牌的所有相机')
        print("\n示例:")
        print('  python find_similar_cameras.py "Canon EOS R5"')
        print('  python find_similar_cameras.py "Sony A7 IV" 5')
        print('  python find_similar_cameras.py "Nikon Z9" 10 --same-brand')
        print('  python find_similar_cameras.py --list')
        print('  python find_similar_cameras.py --list-brand "Canon"')
        sys.exit(1)
    
    try:
        # 创建搜索引擎
        search_engine = CameraSimilaritySearch()
        
        # 处理 --list 参数
        if '--list' in sys.argv:
            search_engine.list_all_cameras()
            search_engine.close()
            return
        
        # 处理 --list-brand 参数
        if '--list-brand' in sys.argv:
            brand_index = sys.argv.index('--list-brand')
            if brand_index + 1 < len(sys.argv):
                brand = sys.argv[brand_index + 1]
                search_engine.list_all_cameras(brand=brand)
            else:
                print("❌ 错误：--list-brand 参数需要指定品牌名")
            search_engine.close()
            return
        
        # 解析参数
        camera_name = sys.argv[1]
        top_k = 10
        same_brand_only = False
        
        # 解析 top_k
        if len(sys.argv) >= 3 and sys.argv[2].isdigit():
            top_k = int(sys.argv[2])
        
        # 解析 --same-brand
        if '--same-brand' in sys.argv:
            same_brand_only = True
        
        # 默认权重（均等）
        dimension_weights = None
        
        # 也可以自定义权重，例如：
        # dimension_weights = {
        #     '規格總覽 GENERAL SPECIFICATIONS': 0.20,
        #     '曝光控制 EXPOSURE CONTROLS': 0.15,
        #     '影像規格 IMAGE SPECIFICATIONS': 0.20,
        #     '閃光燈 FLASHES': 0.05,
        #     '觀景器 VIEWFINDER': 0.10,
        #     '電源 POWER SUPPLIES': 0.10,
        #     '機身資料 PHYSICAL SPECIFICATIONS': 0.15,
        #     '其它資料 OTHERS': 0.05
        # }
        
        # 执行搜索
        results = search_engine.find_similar_cameras(
            camera_name=camera_name,
            top_k=top_k,
            dimension_weights=dimension_weights,
            same_brand_only=same_brand_only
        )
        
        # 显示结果
        if results:
            search_engine.display_results(results, show_details=True)
        else:
            print("\n💡 提示：使用 --list 查看所有可用的相机名称")
        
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
