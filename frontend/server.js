import express from 'express';
import cors from 'cors';
import { spawn } from 'child_process';
import path from 'path';
import { fileURLToPath } from 'url';
import fs from 'fs';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const app = express();
const PORT = 3001;

app.use(cors());
app.use(express.json());

// 执行Python脚本的辅助函数
function runPythonScript(scriptName, args, timeout = 120000) { // 默认120秒超时
  return new Promise((resolve, reject) => {
    // 使用conda环境的Python
    const pythonPath = process.env.CONDA_PREFIX 
      ? path.join(process.env.CONDA_PREFIX, 'python.exe')
      : 'python';
    const scriptPath = path.join(__dirname, '..', scriptName);
    
    console.log(`执行: ${pythonPath} ${scriptPath} ${args.join(' ')}`);
    
    // 设置环境变量强制UTF-8编码
    const env = { ...process.env };
    if (process.platform === 'win32') {
      env.PYTHONIOENCODING = 'utf-8';
    }
    
    const python = spawn(pythonPath, [scriptPath, ...args], { env });
    
    let stdout = '';
    let stderr = '';
    let killed = false;
    
    // 设置超时
    const timer = setTimeout(() => {
      killed = true;
      python.kill();
      reject(new Error(`Python脚本执行超时（${timeout}ms）`));
    }, timeout);
    
    python.stdout.on('data', (data) => {
      const chunk = data.toString('utf-8');
      stdout += chunk;
      console.log('[Python输出]', chunk.substring(0, 200)); // 打印前200字符用于调试
    });
    
    python.stderr.on('data', (data) => {
      const chunk = data.toString('utf-8');
      stderr += chunk;
      console.error('[Python错误]', chunk);
    });
    
    python.on('close', (code) => {
      clearTimeout(timer);
      if (killed) return; // 已经被超时处理了
      
      if (code !== 0) {
        console.error('Python错误:', stderr);
        reject(new Error(stderr || `Python脚本退出码: ${code}`));
      } else {
        console.log('[Python完成] 输出长度:', stdout.length);
        resolve(stdout);
      }
    });
    
    python.on('error', (err) => {
      clearTimeout(timer);
      reject(new Error(`无法启动Python: ${err.message}`));
    });
  });
}

// 从Python输出中提取JSON数据
function extractResultsFromOutput(output) {
  try {
    // 查找"搜索结果"或"相似相机排名"部分
    const lines = output.split('\n');
    const results = [];
    
    let inResultSection = false;
    let currentCamera = null;
    
    for (let i = 0; i < lines.length; i++) {
      const line = lines[i].trim();
      
      // 检测结果部分开始
      if (line.includes('搜索结果') || line.includes('相似相机排名')) {
        inResultSection = true;
        continue;
      }
      
      if (!inResultSection) continue;
      
      // 解析相机信息
      if (line.startsWith('【第') && line.includes('名】')) {
        if (currentCamera) {
          results.push(currentCamera);
        }
        // 处理两种格式：
        // 1. find_similar_cameras.py: "【第 1 名】相似度: 0.5431"
        // 2. search_cameras.py: "【第 1 名】" (相似度在下一行)
        const similarityMatch = line.match(/相似度[：:]\s*([\d.]+)/);
        currentCamera = {
          similarity: similarityMatch ? parseFloat(similarityMatch[1]) : 0,
          camera_name: '',
          brand: '',
          url: '',
          image_url: ''
        };
      } else if (currentCamera) {
        if (line.startsWith('相机:') || line.startsWith('相机：')) {
          currentCamera.camera_name = line.substring(line.indexOf(':') + 1).trim() || line.substring(line.indexOf('：') + 1).trim();
        } else if (line.startsWith('品牌:') || line.startsWith('品牌：')) {
          currentCamera.brand = line.substring(line.indexOf(':') + 1).trim() || line.substring(line.indexOf('：') + 1).trim();
        } else if (line.startsWith('总相似度:') || line.startsWith('总相似度：')) {
          // search_cameras.py格式：相似度在单独一行
          const simValue = line.substring(line.indexOf(':') + 1).trim() || line.substring(line.indexOf('：') + 1).trim();
          currentCamera.similarity = parseFloat(simValue);
        } else if (line.startsWith('图片:') || line.startsWith('图片：')) {
          currentCamera.image_url = line.substring(line.indexOf(':') + 1).trim() || line.substring(line.indexOf('：') + 1).trim();
        } else if (line.startsWith('详情链接:') || line.startsWith('详情链接：')) {
          currentCamera.url = line.substring(line.indexOf(':') + 1).trim() || line.substring(line.indexOf('：') + 1).trim();
        }
      }
    }
    
    if (currentCamera) {
      results.push(currentCamera);
    }
    
    return results;
  } catch (error) {
    console.error('解析输出错误:', error);
    return [];
  }
}

// API端点：自然语言搜索相机
app.post('/api/search', async (req, res) => {
  try {
    const { query, top_k = 10 } = req.body;
    
    if (!query) {
      return res.status(400).json({ error: '查询内容不能为空' });
    }
    
    console.log('收到搜索请求:', query);
    console.log('开始调用Python脚本...');
    
    const output = await runPythonScript('search_cameras.py', [query, String(top_k)], 180000); // 3分钟超时
    console.log('Python执行完成，开始解析结果...');
    
    const results = extractResultsFromOutput(output);
    console.log('解析结果数量:', results.length);
    console.log('前3个结果示例:', JSON.stringify(results.slice(0, 3), null, 2));
    
    res.json({
      success: true,
      query,
      results,
      count: results.length
    });
    
  } catch (error) {
    console.error('搜索错误:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
});

// API端点：查找相似相机
app.post('/api/similar', async (req, res) => {
  try {
    const { camera_name, top_k = 10, same_brand = false } = req.body;
    
    if (!camera_name) {
      return res.status(400).json({ error: '相机名称不能为空' });
    }
    
    console.log('收到相似查询:', camera_name);
    
    const args = [camera_name, String(top_k)];
    if (same_brand) {
      args.push('--same-brand');
    }
    
    const output = await runPythonScript('find_similar_cameras.py', args);
    const results = extractResultsFromOutput(output);
    
    res.json({
      success: true,
      camera_name,
      results,
      count: results.length
    });
    
  } catch (error) {
    console.error('相似查询错误:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
});

// API端点：列出所有相机
app.get('/api/cameras/list', async (req, res) => {
  try {
    const { brand } = req.query;
    
    const args = brand ? ['--list-brand', brand] : ['--list'];
    const output = await runPythonScript('find_similar_cameras.py', args);
    
    // 简单解析相机列表
    const cameras = [];
    const lines = output.split('\n');
    let currentBrand = '';
    
    for (const line of lines) {
      const trimmed = line.trim();
      if (trimmed.includes('(') && trimmed.includes('个)')) {
        currentBrand = trimmed.split('(')[0].trim();
      } else if (trimmed.startsWith('- ')) {
        const cameraName = trimmed.substring(2).trim();
        cameras.push({ brand: currentBrand, name: cameraName });
      }
    }
    
    res.json({
      success: true,
      cameras,
      count: cameras.length
    });
    
  } catch (error) {
    console.error('列表查询错误:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
});

// API端点：获取相机详细信息
app.get('/api/camera/detail/:cameraName', async (req, res) => {
  try {
    const { cameraName } = req.params;
    
    if (!cameraName) {
      return res.status(400).json({ error: '相机名称不能为空' });
    }
    
    console.log('获取相机详情:', cameraName);
    
    // 创建临时Python脚本来查询数据库
    const pythonCode = `
from pymongo import MongoClient
import json
import sys

if sys.platform == 'win32':
    import codecs
    sys.stdout = codecs.getwriter('utf-8')(sys.stdout.buffer, 'strict')

client = MongoClient('mongodb://localhost:27017/')
db = client['IR']
camera = db.cameras.find_one({'camera_name': '${cameraName.replace(/'/g, "\\'")}' })

if camera:
    result = {
        'camera_name': camera.get('camera_name'),
        'brand': camera.get('brand'),
        'image_url': camera.get('image_url'),
        'url': camera.get('url'),
        'specifications': camera.get('specifications', {})
    }
    print(json.dumps(result, ensure_ascii=False))
else:
    print('null')
`;

    // 写入临时文件
    const tempScriptPath = path.join(__dirname, '..', 'temp_get_camera.py');
    fs.writeFileSync(tempScriptPath, pythonCode, 'utf-8');
    
    try {
      const output = await runPythonScript('temp_get_camera.py', [], 30000);
      const data = JSON.parse(output.trim());
      
      // 删除临时文件
      fs.unlinkSync(tempScriptPath);
      
      if (!data) {
        return res.status(404).json({
          success: false,
          error: '未找到该相机'
        });
      }
      
      res.json({
        success: true,
        camera: data
      });
    } catch (parseError) {
      // 删除临时文件
      if (fs.existsSync(tempScriptPath)) {
        fs.unlinkSync(tempScriptPath);
      }
      throw parseError;
    }
    
  } catch (error) {
    console.error('获取详情错误:', error);
    res.status(500).json({
      success: false,
      error: error.message
    });
  }
});

// 健康检查
app.get('/api/health', (req, res) => {
  res.json({ status: 'ok', timestamp: new Date().toISOString() });
});

app.listen(PORT, () => {
  console.log(`✓ API服务器运行在 http://localhost:${PORT}`);
  console.log(`✓ 可用端点:`);
  console.log(`  POST /api/search - 自然语言搜索相机`);
  console.log(`  POST /api/similar - 查找相似相机`);
  console.log(`  GET  /api/camera/detail/:cameraName - 获取相机详细信息`);
  console.log(`  GET  /api/cameras/list - 列出所有相机`);
  console.log(`  GET  /api/cameras/list - 列出所有相机`);
  console.log(`  GET  /api/health - 健康检查`);
});
