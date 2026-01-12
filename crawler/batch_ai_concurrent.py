import json
import http.client
import os
import time
import threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from queue import Queue
import traceback

class AIProcessor:
    def __init__(self, max_workers=5, delay_between_requests=0.5):
        self.max_workers = max_workers
        self.delay_between_requests = delay_between_requests
        self.request_lock = threading.Lock()
        self.last_request_time = 0
        
    def call_ai_api(self, section_name, section_data):
        """
        调用AI API获取对特定规格部分的描述（带延迟控制）
        """
        try:
            # 控制请求频率
            with self.request_lock:
                current_time = time.time()
                time_since_last = current_time - self.last_request_time
                if time_since_last < self.delay_between_requests:
                    time.sleep(self.delay_between_requests - time_since_last)
                self.last_request_time = time.time()
            
            # 构建输入内容
            input_content = f'"{section_name}": {json.dumps(section_data, ensure_ascii=False, indent=2)}'
            
            conn = http.client.HTTPSConnection("chrisapius.top")
            payload = json.dumps({
                "model": "gpt-5",
                "messages": [
                    {
                        "role": "user",
                        "content": f"""{input_content}
用一句自然语言客观，全面的描述这个相机的在上述内容中体现出来的功能，并可以简要描述这些参数会带来什么样的使用体验"""
                    }
                ]
            })
            headers = {
                'Authorization': 'sk-IpWgTfC2seOaDD4MGu2Epar2uPqhh4T9uOOtDdSPBk3i8bta',
                'Content-Type': 'application/json'
            }
            
            conn.request("POST", "/v1/chat/completions", payload, headers)
            res = conn.getresponse()
            data = res.read()
            
            # 解析响应
            response_json = json.loads(data.decode("utf-8"))
            if 'choices' in response_json and len(response_json['choices']) > 0:
                return response_json['choices'][0]['message']['content']
            else:
                print(f"API响应格式错误: {response_json}")
                return None
                
        except Exception as e:
            print(f"API调用错误 ({section_name}): {e}")
            return None

    def process_single_section(self, section_info):
        """
        处理单个规格部分
        """
        section_name, section_data, file_path, camera_name = section_info
        
        try:
            print(f"  [{threading.current_thread().name}] 处理 {camera_name} -> {section_name}")
            
            ai_description = self.call_ai_api(section_name, section_data)
            
            if ai_description:
                return {
                    'success': True,
                    'section_name': section_name,
                    'ai_description': ai_description,
                    'file_path': file_path
                }
            else:
                return {
                    'success': False,
                    'section_name': section_name,
                    'error': 'AI描述获取失败',
                    'file_path': file_path
                }
                
        except Exception as e:
            return {
                'success': False,
                'section_name': section_name,
                'error': str(e),
                'file_path': file_path
            }

    def process_camera_specs_parallel(self, json_file_path):
        """
        并行处理单个相机规格JSON文件的所有部分
        """
        try:
            # 读取原始文件
            with open(json_file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if 'specifications' not in data:
                print(f"跳过文件 {json_file_path.name}: 没有specifications字段")
                return False
            
            specifications = data['specifications']
            camera_name = data.get('camera_name', '未知相机')
            
            # 检查是否已经处理过
            total_sections = 0
            processed_sections = 0
            sections_to_process = []
            
            for section_name, section_data in specifications.items():
                if isinstance(section_data, dict) and section_data:
                    total_sections += 1
                    if 'AI_描述' in section_data:
                        processed_sections += 1
                    else:
                        sections_to_process.append((section_name, section_data, json_file_path, camera_name))
            
            # 如果全部已处理，跳过
            if processed_sections == total_sections and total_sections > 0:
                print(f"跳过文件 {json_file_path.name}: 所有部分已有AI描述 ({processed_sections}/{total_sections})")
                return True
            
            # 如果部分已处理，显示进度
            if processed_sections > 0:
                print(f"\\n继续处理相机: {camera_name} ({json_file_path.name}) - 已完成 {processed_sections}/{total_sections} 部分")
            else:
                print(f"\\n处理相机: {camera_name} ({json_file_path.name})")
            
            if not sections_to_process:
                if total_sections == 0:
                    print(f"  没有可处理的规格部分")
                    return False
                else:
                    print(f"  所有部分已处理完成")
                    return True
            
            # 并行处理所有部分
            results = []
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                future_to_section = {
                    executor.submit(self.process_single_section, section_info): section_info[0] 
                    for section_info in sections_to_process
                }
                
                for future in as_completed(future_to_section):
                    result = future.result()
                    results.append(result)
            
            # 应用结果到原始数据
            success_count = 0
            for result in results:
                if result['success']:
                    section_name = result['section_name']
                    specifications[section_name]['AI_描述'] = result['ai_description']
                    success_count += 1
                    print(f"    ✓ {section_name}: AI描述已添加")
                else:
                    print(f"    ✗ {result['section_name']}: {result.get('error', '未知错误')}")
            
            # 保存修改后的文件
            with open(json_file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            
            total_processed_now = processed_sections + success_count
            print(f"  完成处理: 本次添加 {success_count} 个，总计 {total_processed_now}/{total_sections} 个部分有AI描述")
            return success_count > 0 or processed_sections > 0
            
        except Exception as e:
            print(f"处理文件错误 {json_file_path}: {e}")
            traceback.print_exc()
            return False

def get_available_brands(base_path):
    """
    获取所有可用的品牌名称
    """
    base_path = Path(base_path)
    brands = []
    for item in base_path.iterdir():
        if item.is_dir() and not item.name.startswith('.'):
            brands.append(item.name)
    return sorted(brands)

def get_processing_status(base_path, brands=None):
    """
    获取所有文件的处理状态
    """
    base_path = Path(base_path)
    if brands:
        all_files = []
        for brand in brands:
            brand_path = base_path / brand
            if brand_path.exists():
                all_files.extend(list(brand_path.rglob("*.json")))
    else:
        all_files = list(base_path.rglob("*.json"))
    
    fully_processed = 0
    partially_processed = 0
    not_processed = 0
    
    for json_file in all_files:
        try:
            with open(json_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            if 'specifications' not in data:
                continue
                
            specifications = data['specifications']
            total_sections = 0
            processed_sections = 0
            
            for section_name, section_data in specifications.items():
                if isinstance(section_data, dict) and section_data:
                    total_sections += 1
                    if 'AI_描述' in section_data:
                        processed_sections += 1
            
            if total_sections == 0:
                continue
            elif processed_sections == total_sections:
                fully_processed += 1
            elif processed_sections > 0:
                partially_processed += 1
            else:
                not_processed += 1
                
        except Exception:
            continue
    
    return {
        'total': len(all_files),
        'fully_processed': fully_processed,
        'partially_processed': partially_processed,
        'not_processed': not_processed
    }

def batch_process_cameras_concurrent(base_path, max_workers=3, max_files=None, start_from_file=None, brands=None):
    """
    并发批量处理所有相机规格文件
    """
    processor = AIProcessor(max_workers=max_workers, delay_between_requests=0.2)
    base_path = Path(base_path)
    
    # 显示处理状态
    status = get_processing_status(base_path, brands)
    if brands:
        print(f"指定品牌处理状态 ({', '.join(brands)}):")
    else:
        print(f"文件处理状态:")
    print(f"  总文件数: {status['total']}")
    print(f"  完全处理: {status['fully_processed']} 个")
    print(f"  部分处理: {status['partially_processed']} 个")
    print(f"  未处理: {status['not_processed']} 个")
    
    # 获取指定品牌的JSON文件
    if brands:
        all_files = []
        for brand in brands:
            brand_path = base_path / brand
            if brand_path.exists():
                brand_files = list(brand_path.rglob("*.json"))
                all_files.extend(brand_files)
                print(f"  {brand}: {len(brand_files)} 个文件")
    else:
        all_files = list(base_path.rglob("*.json"))
    
    total_files = len(all_files)
    
    print(f"\n找到 {total_files} 个JSON文件")
    
    # 如果指定了开始文件，找到其位置
    start_index = 0
    if start_from_file:
        for i, file_path in enumerate(all_files):
            if file_path.name == start_from_file:
                start_index = i
                break
        print(f"从文件 {start_from_file} 开始处理 (第 {start_index + 1} 个文件)")
    
    # 限制处理的文件数量
    files_to_process = all_files[start_index:]
    if max_files:
        files_to_process = files_to_process[:max_files]
    
    print(f"将处理 {len(files_to_process)} 个文件")
    
    # 处理统计
    processed_count = 0
    success_count = 0
    start_time = time.time()
    
    # 顺序处理文件（但每个文件内部的部分是并行的）
    for i, json_file in enumerate(files_to_process):
        print(f"\\n[{i + 1}/{len(files_to_process)}] 开始处理: {json_file.name}")
        
        try:
            success = processor.process_camera_specs_parallel(json_file)
            processed_count += 1
            if success:
                success_count += 1
                
            # 显示进度
            elapsed_time = time.time() - start_time
            avg_time_per_file = elapsed_time / processed_count
            remaining_files = len(files_to_process) - processed_count
            estimated_remaining_time = remaining_files * avg_time_per_file
            
            print(f"  进度: {processed_count}/{len(files_to_process)} | "
                  f"成功: {success_count} | "
                  f"平均耗时: {avg_time_per_file:.1f}s/文件 | "
                  f"预计剩余: {estimated_remaining_time/60:.1f}分钟")
                  
        except KeyboardInterrupt:
            print(f"\\n用户中断处理")
            break
        except Exception as e:
            print(f"处理文件异常 {json_file}: {e}")
            processed_count += 1
    
    # 最终统计
    total_time = time.time() - start_time
    print(f"\\n=== 处理完成 ===")
    print(f"总耗时: {total_time/60:.1f} 分钟")
    print(f"已处理: {processed_count} 个文件")
    print(f"成功: {success_count} 个文件")
    print(f"失败: {processed_count - success_count} 个文件")
    print(f"平均速度: {processed_count/total_time*60:.1f} 文件/分钟")

def main():
    # 配置参数
    base_path = r"C:\\Users\\Leo\\Desktop\\Course\\CISC3014\\Project\\crawler\\detailed_info_simple"
    
    # 显示所有可用品牌
    available_brands = get_available_brands(base_path)
    print("可用品牌:")
    for i, brand in enumerate(available_brands, 1):
        print(f"  {i:2d}. {brand}")
    
    print("\n请选择处理模式:")
    print("  1. 处理所有品牌")
    print("  2. 处理指定品牌")
    print("  3. 快速启动模式 (Canon, Nikon, Sony, Fujifilm)")
    
    while True:
        try:
            choice = input("\n请输入选择 (1-3): ").strip()
            if choice == '1':
                selected_brands = None
                break
            elif choice == '2':
                print("\n输入要处理的品牌编号，用逗号分隔 (例如: 1,3,5):")
                brand_input = input("品牌编号: ").strip()
                if brand_input:
                    indices = [int(x.strip()) - 1 for x in brand_input.split(',')]
                    selected_brands = [available_brands[i] for i in indices if 0 <= i < len(available_brands)]
                    if selected_brands:
                        break
                    else:
                        print("无效的品牌编号，请重新输入")
                else:
                    print("请输入有效的品牌编号")
            elif choice == '3':
                selected_brands = ['Canon', 'Nikon', 'Sony', 'Fujifilm']
                # 过滤存在的品牌
                selected_brands = [b for b in selected_brands if b in available_brands]
                break
            else:
                print("请输入 1, 2 或 3")
        except (ValueError, IndexError):
            print("输入格式错误，请重新输入")
    
    # 并发配置
    max_workers = 4  # 每个文件内部的并发数
    max_files = None # 限制处理文件数量用于测试，设置为None处理所有文件
    start_from_file = None  # 从特定文件开始
    
    print("\n开始并发批量处理相机规格文件...")
    print(f"目标路径: {base_path}")
    if selected_brands:
        print(f"处理品牌: {', '.join(selected_brands)}")
    else:
        print("处理品牌: 所有品牌")
    print(f"并发度: 每个文件内部最多 {max_workers} 个线程")
    print(f"模式: {'测试模式 - 最多处理 ' + str(max_files) + ' 个文件' if max_files else '处理所有文件'}")
    print("=" * 80)
    
    batch_process_cameras_concurrent(
        base_path=base_path,
        max_workers=max_workers,
        max_files=max_files,
        start_from_file=start_from_file,
        brands=selected_brands
    )

if __name__ == "__main__":
    main()