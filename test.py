import http.client
import json

conn = http.client.HTTPSConnection("chrisapius.top")
payload = json.dumps({
   "model": "gpt-5",
   "messages": [
      {
         "role": "system",
         "content": "你是一个有帮助的助手。"
      },
      {
         "role": "user",
         "content": "你能做什么？"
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
print(data.decode("utf-8"))