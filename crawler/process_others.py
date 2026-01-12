import sys
import os
sys.path.append(os.path.dirname(__file__))
from batch_ai_concurrent import batch_process_cameras_concurrent

def main():
    base_path = r"C:\Users\Leo\Desktop\Course\CISC3014\Project\crawler\detailed_info_simple"
    brands = ['Panasonic', 'Olympus', 'OM System', "Hasselblad", "GoPro", "Leica", "Insta360", "Sigma", "DJI", "Pentax", "Ricoh", "OM System"]  # 处理其他品牌
    
    print("=" * 60)
    print(f"🎯 专用处理器 - 其他品牌 (Panasonic, Olympus, OM System)")
    print("=" * 60)
    
    batch_process_cameras_concurrent(
        base_path=base_path,
        max_workers=8,
        max_files=None,
        start_from_file=None,
        brands=brands
    )

if __name__ == "__main__":
    main()