import http.client
import json
input  = "这款相机搭载双像素 CMOS 自动对焦与 Hybrid CMOS AF III 系统，结合 DIGIC 7 影像处理器与最高可扩展至 ISO 25600 的感光能力，支持 14-bit RAW 静态拍摄及 Full HD、微缩景观视频录制，并内置多种创意滤镜，能在静态与动态拍摄中实现迅速精准的对焦、细腻丰富的画质，以及在低光环境下保持良好成像，同时提供多样化的趣味创作体验。"
conn = http.client.HTTPSConnection("chrisapius.top")
payload = json.dumps({
   "input": input,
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
print(data.decode("utf-8"))