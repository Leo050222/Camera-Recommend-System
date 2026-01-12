import sys
import os
sys.path.append(os.path.dirname(__file__))
from batch_ai_concurrent import batch_process_cameras_concurrent

def main():
    base_path = r"C:\Users\Leo\Desktop\Course\CISC3014\Project\crawler\detailed_info_simple"
    brands = ['Fujifilm']  # 只处理Fujifilm
    
    print("=" * 60)
    print(f"🎯 专用处理器 - Fujifilm 品牌")
    print("=" * 60)
    
    batch_process_cameras_concurrent(
        base_path=base_path,
        max_workers=4,
        max_files=None,
        start_from_file=None,
        brands=brands
    )

if __name__ == "__main__":
    main()