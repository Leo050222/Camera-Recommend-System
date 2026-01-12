import json
import http.client
import os
import time
from pathlib import Path

def call_ai_api(section_name, section_data):
    """
    调用AI API获取对特定规格部分的描述
    """
    try:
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
        print(f"API调用错误: {e}")
        return None

def process_camera_specs(json_file_path):
    """
    处理单个相机规格JSON文件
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
        
        print(f"处理相机: {camera_name}")
        
        # 为每个规格部分添加AI描述
        sections_processed = 0
        for section_name, section_data in specifications.items():
            if isinstance(section_data, dict) and section_data:
                print(f"  处理部分: {section_name}")
                
                # 调用AI API
                ai_description = call_ai_api(section_name, section_data)
                
                if ai_description:
                    # 添加AI描述到这个部分
                    section_data['AI_描述'] = ai_description
                    sections_processed += 1
                    print(f"    ✓ AI描述已添加")
                else:
                    print(f"    ✗ AI描述获取失败")
                
                # 添加延迟避免API限制
                time.sleep(1)
        
        # 保存修改后的文件
        with open(json_file_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        
        print(f"  完成处理: {sections_processed} 个部分已添加AI描述")
        return True
        
    except Exception as e:
        print(f"处理文件错误 {json_file_path}: {e}")
        return False

def batch_process_cameras(base_path, start_from_file=None, max_files=None):
    """
    批量处理所有相机规格文件
    """
    base_path = Path(base_path)
    processed_count = 0
    success_count = 0
    total_files = 0
    
    # 获取所有JSON文件
    all_files = list(base_path.rglob("*.json"))
    total_files = len(all_files)
    
    print(f"找到 {total_files} 个JSON文件")
    
    # 如果指定了开始文件，找到其位置
    start_index = 0
    if start_from_file:
        for i, file_path in enumerate(all_files):
            if file_path.name == start_from_file:
                start_index = i
                break
        print(f"从文件 {start_from_file} 开始处理 (第 {start_index + 1} 个文件)")
    
    # 处理文件
    for i, json_file in enumerate(all_files[start_index:], start_index):
        if max_files and processed_count >= max_files:
            print(f"达到最大处理文件数限制: {max_files}")
            break
            
        print(f"\\n[{i + 1}/{total_files}] 处理文件: {json_file.name}")
        
        success = process_camera_specs(json_file)
        processed_count += 1
        if success:
            success_count += 1
        
        # 每10个文件显示一次进度
        if processed_count % 10 == 0:
            print(f"\\n--- 进度报告 ---")
            print(f"已处理: {processed_count} 个文件")
            print(f"成功: {success_count} 个文件")
            print(f"失败: {processed_count - success_count} 个文件")
            print(f"剩余: {total_files - i - 1} 个文件")
    
    print(f"\\n=== 最终统计 ===")
    print(f"总文件数: {total_files}")
    print(f"已处理: {processed_count}")
    print(f"成功: {success_count}")
    print(f"失败: {processed_count - success_count}")

def main():
    # 配置参数
    base_path = r"C:\\Users\\Leo\\Desktop\\Course\\CISC3014\\Project\\crawler\\detailed_info_simple"
    
    # 可选：从特定文件开始处理（用于中断后继续）
    start_from_file = None  # 例如: "spec_1697.json"
    
    # 可选：限制处理文件数量（用于测试）
    max_files = 5  # 设置为None表示处理所有文件，这里设置5用于测试
    
    print("开始批量处理相机规格文件...")
    print(f"目标路径: {base_path}")
    print("=" * 60)
    
    batch_process_cameras(base_path, start_from_file, max_files)

if __name__ == "__main__":
    main()