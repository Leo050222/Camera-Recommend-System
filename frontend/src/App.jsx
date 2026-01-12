import React, { useState, useEffect, useRef } from 'react';
import { Search, Camera, ChevronRight, Sparkles, X, ArrowRight, ArrowLeft, Zap, Aperture, Clock, Battery, Maximize2, ArrowUp } from 'lucide-react';
import { searchCameras, findSimilarCameras, fuzzySearchCameras, getCameraDetail } from './services/cameraApi';

const DetailView = ({ camera, onClose }) => {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  
  useEffect(() => {
    let active = true;
    (async () => {
      try {
        setLoading(true);
        setError(null);
        // 使用相机名称获取详细信息
        const cameraName = camera.model || camera.camera_name || camera.id;
        console.log('获取相机详情:', cameraName);
        const res = await getCameraDetail(cameraName);
        if (active) setData(res);
      } catch (err) {
        console.error('加载详情失败:', err);
        if (active) setError(err.message);
      } finally {
        if (active) setLoading(false);
      }
    })();
    document.body.style.overflow = 'hidden';
    return () => { active = false; document.body.style.overflow = 'unset'; };
  }, [camera]);

  const getSectionIcon = (title) => {
    if (title.includes('GENERAL')) return <Maximize2 className="w-5 h-5" />;
    if (title.includes('IMAGE')) return <Aperture className="w-5 h-5" />;
    if (title.includes('EXPOSURE')) return <Clock className="w-5 h-5" />;
    if (title.includes('POWER')) return <Battery className="w-5 h-5" />;
    return <Zap className="w-5 h-5" />;
  };

  return (
    <div className="fixed inset-0 z-50 bg-white flex flex-col animate-[slideUp_0.5s_cubic-bezier(0.16,1,0.3,1)] overflow-hidden">
      <style>{`@keyframes slideUp { from { transform: translateY(100%);} to { transform: translateY(0);} } .hide-scrollbar::-webkit-scrollbar { display:none; }`}</style>
      <div className="flex items-center justify-between px-6 py-4 bg-white/80 backdrop-blur-md border-b border-gray-100 z-10">
        <button onClick={onClose} className="w-10 h-10 rounded-full bg-gray-100 flex items-center justify-center hover:bg-black hover:text-white transition-colors"><ArrowLeft className="w-5 h-5" /></button>
        <span className="font-semibold text-sm tracking-wide opacity-50">产品详情</span>
        <div className="w-10" />
      </div>
      {loading ? (
        <div className="flex-1 flex flex-col items-center justify-center">
          <div className="w-10 h-10 border-4 border-gray-100 border-t-black rounded-full animate-spin mb-4" />
          <p className="text-gray-400 text-sm">正在加载详细参数...</p>
        </div>
      ) : error ? (
        <div className="flex-1 flex flex-col items-center justify-center">
          <div className="text-red-500 mb-4">❌</div>
          <p className="text-gray-400 text-sm">{error}</p>
          <button onClick={onClose} className="mt-4 px-4 py-2 bg-black text-white rounded-lg">返回</button>
        </div>
      ) : (
        <div className="flex-1 overflow-y-auto overflow-x-hidden hide-scrollbar">
          <div className="max-w-7xl mx-auto flex flex-col lg:flex-row min-h-full">
            <div className="lg:w-1/2 p-8 lg:p-16 lg:sticky lg:top-0 lg:h-[calc(100vh-80px)] flex flex-col justify-center items-center bg-gray-50/50">
              <div className="relative w-full aspect-[4/3] max-w-lg animate-[fadeIn_0.8s_ease-out]">
                <img src={data.image_url || camera.image} alt={data.camera_name} className="w-full h-full object-contain mix-blend-multiply drop-shadow-2xl" />
              </div>
              <div className="mt-8 text-center">
                <h1 className="text-4xl md:text-5xl font-bold tracking-tight text-gray-900 mb-2">{data.camera_name}</h1>
                <p className="text-xl text-gray-500 font-light">{data.brand}</p>
                {data.url && (
                  <a href={data.url} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-2 mt-4 text-sm text-black hover:gap-3 transition-all">
                    详细页面 <ArrowRight className="w-4 h-4" />
                  </a>
                )}
              </div>
            </div>
            <div className="lg:w-1/2 p-6 md:p-12 lg:p-16 bg-white">
              <div className="space-y-16 pb-20">
                {data.specifications && Object.entries(data.specifications).map(([sectionTitle, specs], idx) => {
                  const specEntries = Object.entries(specs);
                  if (specEntries.length === 0) return null;
                  
                  return (
                    <div key={sectionTitle} className="animate-[fadeIn_0.5s_ease-out]" style={{ animationDelay: `${idx * 100}ms` }}>
                      <div className="flex items-center gap-3 mb-6 border-b border-gray-100 pb-2">
                        <div className="text-gray-400">{getSectionIcon(sectionTitle)}</div>
                        <h3 className="text-sm font-bold text-gray-400 uppercase tracking-widest">
                          {sectionTitle.split(' ').slice(-2).join(' ') || sectionTitle}
                        </h3>
                      </div>
                      <div className="grid grid-cols-1 gap-y-3">
                        {specEntries.map(([key, value]) => (
                          <div key={key} className="flex flex-col md:flex-row md:items-baseline py-2 border-b border-gray-50 last:border-0 hover:bg-gray-50/50 transition-colors px-2 rounded-lg -mx-2">
                            <span className="text-sm font-medium text-gray-500 md:w-48 shrink-0 mb-1 md:mb-0">{key}</span>
                            <span className="text-sm text-gray-900 leading-relaxed">{value || '-'}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

const CameraCard = ({ camera, delay = 0, onClick }) => {
  const [loaded, setLoaded] = useState(false);
  // 处理API返回的数据结构
  const displayData = {
    id: camera.camera_name || camera.id,
    brand: camera.brand || 'Unknown',
    model: camera.camera_name || camera.model || 'Unknown',
    image: camera.image_url || 'https://placehold.co/800x600/fafafa/333333?text=Camera',
    url: camera.url || '#',
    similarity: camera.similarity
  };
  
  return (
    <div onClick={() => onClick(displayData)} className="group relative flex flex-col bg-white rounded-2xl overflow-hidden transition-all duration-500 ease-out hover:shadow-2xl hover:-translate-y-2 border border-gray-100 cursor-pointer" style={{ animation: `fadeIn 0.6s ease-out ${delay}ms backwards` }}>
      <div className="aspect-[4/3] bg-gray-50 relative overflow-hidden flex items-center justify-center">
        {!loaded && <div className="absolute inset-0 bg-gray-100 animate-pulse" />}
        <img src={displayData.image} alt={displayData.model} onLoad={() => setLoaded(true)} className={`w-1/2 h-1/2 object-contain mix-blend-multiply transition-opacity duration-500 ${loaded ? 'opacity-100' : 'opacity-0'}`} />
        {displayData.similarity !== undefined && (
          <div className="absolute top-3 left-3 bg-black/80 backdrop-blur-sm px-3 py-1.5 rounded-full text-xs font-bold text-white shadow-sm">
            匹配度 {(displayData.similarity * 100).toFixed(1)}%
          </div>
        )}
      </div>
      <div className="p-6 flex flex-col flex-1">
        <p className="text-xs font-bold text-gray-400 uppercase tracking-wider mb-1">{displayData.brand}</p>
        <h3 className="text-xl font-semibold text-gray-900 mb-4 group-hover:text-black transition-colors">{displayData.model}</h3>
        <div className="mt-auto flex items-center justify-between pt-4 border-t border-gray-50">
          <a href={displayData.url} target="_blank" rel="noopener noreferrer" className="text-xs font-bold text-black flex items-center gap-1 group-hover:gap-2 transition-all" onClick={(e) => e.stopPropagation()}>
            详情 <ArrowRight className="w-3 h-3" />
          </a>
        </div>
      </div>
    </div>
  );
};

export default function App() {
  const [mode, setMode] = useState('nlp');
  const [loading, setLoading] = useState(false);
  const [results, setResults] = useState(null);
  const [selectedDetailCamera, setSelectedDetailCamera] = useState(null);
  const [nlpInput, setNlpInput] = useState('');
  const [simInput, setSimInput] = useState('');
  const [suggestions, setSuggestions] = useState([]);
  const [showSuggestions, setShowSuggestions] = useState(false);
  const searchContainerRef = useRef(null);

  useEffect(() => {
    const handleClickOutside = (e) => {
      if (searchContainerRef.current && !searchContainerRef.current.contains(e.target)) {
        setShowSuggestions(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const handleNlpSubmit = async () => {
    if (!nlpInput.trim()) return;
    setLoading(true); setResults(null);
    try { 
      const data = await searchCameras(nlpInput, 6);
      setResults(data); 
    } catch (error) {
      console.error('搜索失败:', error);
      alert('搜索失败: ' + error.message);
    } finally { 
      setLoading(false); 
    }
  };

  const handleSimInputChange = async (e) => {
    const val = e.target.value; 
    setSimInput(val);
    if (val.length > 0) {
      try {
        const matches = await fuzzySearchCameras(val); 
        setSuggestions(matches); 
        setShowSuggestions(true);
      } catch (error) {
        console.error('自动补全失败:', error);
        setSuggestions([]);
      }
    } else { 
      setSuggestions([]); 
      setShowSuggestions(false); 
    }
  };

  const handleSelectSimCamera = async (camera) => {
    const cameraName = camera.name || `${camera.brand} ${camera.model}`;
    setSimInput(cameraName); 
    setShowSuggestions(false);
    setLoading(true); 
    setResults(null);
    try { 
      const d = await findSimilarCameras(cameraName, 6, false); 
      setResults(d); 
    } catch (error) {
      console.error('相似查询失败:', error);
      alert('相似查询失败: ' + error.message);
    } finally { 
      setLoading(false); 
    }
  };

  const clearAll = () => { setResults(null); setNlpInput(''); setSimInput(''); };

  return (
    <div className="min-h-screen bg-white font-sans text-gray-900 selection:bg-gray-100 flex flex-col">
      <style>{`@keyframes fadeIn {from {opacity:0; transform:translateY(10px);} to {opacity:1; transform:translateY(0);} } @keyframes scaleIn {from {transform:scale(.9); opacity:0;} to {transform:scale(1); opacity:1;} }`}</style>
      {selectedDetailCamera && <DetailView camera={selectedDetailCamera} onClose={() => setSelectedDetailCamera(null)} />}
      <main className="w-full max-w-6xl mx-auto px-6 pt-32 pb-24 flex-1 flex flex-col">
        <div className="flex justify-center mb-16 animate-[fadeIn_0.8s_ease-out]">
          <div className="bg-gray-100 p-1.5 rounded-full flex gap-1 relative shadow-inner">
            {['nlp','similar'].map(m => {
              const active = mode === m; const label = m === 'nlp' ? '机器描述' : '相似推荐';
              return (
                <button key={m} onClick={() => { setMode(m); clearAll(); }} className={`relative px-8 py-3 rounded-full text-sm font-semibold transition-all duration-300 z-10 ${active ? 'text-gray-900 bg-white shadow-md scale-100' : 'text-gray-500 hover:text-white hover:bg-black'}`}>{label}</button>
              );
            })}
          </div>
        </div>
        <div className="w-full max-w-3xl mx-auto mb-20 transition-all duration-500 flex-1 flex flex-col justify-start">
          {mode === 'nlp' && (
            <div className="relative animate-[scaleIn_0.4s_cubic-bezier(0.2,0,0.2,1)]">
              <div className="relative group">
                <div className={`absolute -inset-1 bg-gradient-to-r from-gray-200 to-gray-100 rounded-3xl blur opacity-40 group-hover:opacity-70 transition duration-1000 ${loading ? 'opacity-80 animate-pulse' : ''}`}></div>
                <div className="relative bg-white rounded-3xl shadow-xl border border-gray-100 overflow-hidden transition-shadow duration-300 hover:shadow-2xl">
                  <textarea value={nlpInput} onChange={e => setNlpInput(e.target.value)} placeholder="我想找一台适合扫街的相机，要求小巧轻便..." className="w-full p-8 text-xl placeholder:text-gray-300 border-none outline-none resize-none min-h-[180px] text-gray-800 font-light leading-relaxed" />
                  <div className="bg-white px-6 pb-6 pt-2 flex justify-end items-center">
                    <button onClick={handleNlpSubmit} disabled={loading || !nlpInput} className={`group/btn flex items-center justify-center w-14 h-14 rounded-full transition-all duration-300 ease-out ${!nlpInput ? 'bg-gray-100 text-gray-300 cursor-not-allowed' : 'bg-black text-white shadow-lg hover:bg-white hover:text-black hover:border-2 hover:border-black hover:scale-110 active:scale-95 cursor-pointer'}`}>{loading ? <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" /> : <ArrowUp className="w-6 h-6 transition-transform duration-300 group-hover/btn:-rotate-45" />}</button>
                  </div>
                </div>
              </div>
            </div>
          )}
          {mode === 'similar' && (
            <div ref={searchContainerRef} className="relative animate-[scaleIn_0.4s_cubic-bezier(0.2,0,0.2,1)]">
              <div className="relative group">
                <div className="absolute -inset-1 bg-gradient-to-r from-gray-200 to-gray-100 rounded-2xl blur opacity-40 group-hover:opacity-70 transition duration-1000" />
                <div className="relative">
                  <input type="text" value={simInput} onChange={handleSimInputChange} placeholder="输入相机型号（如 Canon R5）..." className="w-full h-20 pl-14 pr-16 rounded-2xl bg-white border border-gray-100 shadow-xl focus:border-gray-300 focus:ring-0 transition-all outline-none text-2xl font-light placeholder:text-gray-300 text-gray-800" />
                  <Search className="absolute left-6 top-1/2 -translate-y-1/2 text-gray-300 w-6 h-6" />
                  {simInput && (
                    <button onClick={() => { setSimInput(''); setSuggestions([]); }} className="absolute right-4 top-1/2 -translate-y-1/2 w-10 h-10 rounded-full flex items-center justify-center text-gray-400 hover:bg-black hover:text-white transition-all duration-200"><X className="w-5 h-5" /></button>
                  )}
                </div>
              </div>
              {showSuggestions && suggestions.length > 0 && (
                <div className="absolute top-full left-2 right-2 mt-2 bg-white/95 backdrop-blur-xl rounded-2xl shadow-2xl border border-gray-100 overflow-hidden z-20 animate-[fadeIn_0.2s_ease-out]">
                  <ul>
                    {suggestions.map((cam, idx) => {
                      const displayName = cam.name || `${cam.brand} ${cam.model}`;
                      return (
                        <li key={idx} onClick={() => handleSelectSimCamera(cam)} className="px-6 py-4 hover:bg-black hover:text-white cursor-pointer flex items-center gap-4 transition-colors border-b border-gray-50 last:border-0 group">
                          <div className="w-10 h-10 bg-gray-100 rounded-full flex items-center justify-center text-gray-400 group-hover:bg-gray-800 group-hover:text-white transition-colors"><Camera className="w-5 h-5" /></div>
                          <div className="flex flex-col">
                            <span className="font-semibold text-lg">{displayName}</span>
                            <span className="text-xs opacity-60">{cam.brand}</span>
                          </div>
                          <ChevronRight className="w-4 h-4 ml-auto opacity-0 group-hover:opacity-100 transition-opacity" />
                        </li>
                      );
                    })}
                  </ul>
                </div>
              )}
            </div>
          )}
        </div>
        {loading && (
          <div className="flex flex-col items-center justify-center py-10 animate-[fadeIn_0.5s]">
            <div className="w-10 h-10 border-4 border-gray-200 border-t-black rounded-full animate-spin mb-4" />
            <p className="text-gray-400 font-medium text-sm tracking-wide">Loading</p>
          </div>
        )}
        {!loading && results && (
          <div className="animate-[fadeIn_0.6s_ease-out] border-t border-gray-100 pt-12">
            <div className="flex items-center justify-between mb-10 px-2">
              <h2 className="text-2xl font-light text-gray-900 tracking-tight">推荐结果 <span className="text-gray-300 font-thin ml-2">/ Selection</span></h2>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
              {results.length > 0 ? results.map((camera, idx) => (
                <CameraCard key={camera.camera_name || idx} camera={camera} delay={idx * 100} onClick={setSelectedDetailCamera} />
              )) : (
                <div className="col-span-full text-center py-20"><p className="text-gray-300 font-light text-lg">暂无相关相机</p></div>
              )}
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
