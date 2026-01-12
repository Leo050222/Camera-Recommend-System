import cameraListData from '../data/cameras.json';

const API_BASE = 'http://localhost:3001/api';

/**
 * 自然语言搜索相机
 * @param {string} query - 用户的自然语言描述
 * @param {number} topK - 返回结果数量
 */
export async function searchCameras(query, topK = 6) {
  try {
    const response = await fetch(`${API_BASE}/search`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({ query, top_k: topK }),
    });

    if (!response.ok) {
      throw new Error(`搜索失败: ${response.statusText}`);
    }

    const data = await response.json();
    
    if (!data.success) {
      throw new Error(data.error || '搜索失败');
    }

    return data.results;
  } catch (error) {
    console.error('搜索相机错误:', error);
    throw error;
  }
}

/**
 * 查找相似相机
 * @param {string} cameraName - 相机名称
 * @param {number} topK - 返回结果数量
 * @param {boolean} sameBrand - 是否只返回同品牌
 */
export async function findSimilarCameras(cameraName, topK = 6, sameBrand = false) {
  try {
    const response = await fetch(`${API_BASE}/similar`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        camera_name: cameraName,
        top_k: topK,
        same_brand: sameBrand,
      }),
    });

    if (!response.ok) {
      throw new Error(`查询失败: ${response.statusText}`);
    }

    const data = await response.json();
    
    if (!data.success) {
      throw new Error(data.error || '查询失败');
    }

    return data.results;
  } catch (error) {
    console.error('查找相似相机错误:', error);
    throw error;
  }
}

/**
 * 获取所有相机列表
 * @param {string} brand - 品牌过滤（可选）
 */
export async function listAllCameras(brand = null) {
  try {
    const url = brand 
      ? `${API_BASE}/cameras/list?brand=${encodeURIComponent(brand)}`
      : `${API_BASE}/cameras/list`;
    
    const response = await fetch(url);

    if (!response.ok) {
      throw new Error(`获取列表失败: ${response.statusText}`);
    }

    const data = await response.json();
    
    if (!data.success) {
      throw new Error(data.error || '获取列表失败');
    }

    return data.cameras;
  } catch (error) {
    console.error('获取相机列表错误:', error);
    throw error;
  }
}

/**
 * 模糊搜索相机名称（用于自动补全）
 * @param {string} input - 输入的关键词
 */
export async function fuzzySearchCameras(input) {
  try {
    if (!input || input.trim().length === 0) {
      return [];
    }
    
    const lowerInput = input.toLowerCase();
    
    // 使用静态列表进行快速匹配
    const results = cameraListData.filter(camera => 
      camera.name.toLowerCase().includes(lowerInput) ||
      camera.brand.toLowerCase().includes(lowerInput)
    ).slice(0, 10); // 最多返回10个建议
    
    return results;
  } catch (error) {
    console.error('模糊搜索错误:', error);
    return [];
  }
}

/**
 * 获取相机详细信息
 * @param {string} cameraName - 相机名称
 */
export async function getCameraDetail(cameraName) {
  try {
    const response = await fetch(`${API_BASE}/camera/detail/${encodeURIComponent(cameraName)}`);

    if (!response.ok) {
      throw new Error(`获取详情失败: ${response.statusText}`);
    }

    const data = await response.json();
    
    if (!data.success) {
      throw new Error(data.error || '获取详情失败');
    }

    return data.camera;
  } catch (error) {
    console.error('获取相机详情错误:', error);
    throw error;
  }
}
