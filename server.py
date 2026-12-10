from aiohttp import web
from pathlib import Path
import json, os
root=Path(__file__).parent
rooms={}
async def signal(request):
 ws=web.WebSocketResponse(max_msg_size=65536,heartbeat=20);await ws.prepare(request); key=role=None
 async def pair():
  r=rooms.get(key,{})
  if len(r)==2:
   for s in r.values(): await s.send_json({'type':'paired'})
  else: await ws.send_json({'type':'waiting'})
 try:
  async for msg in ws:
   if msg.type!=web.WSMsgType.TEXT:continue
   try:d=json.loads(msg.data)
   except ValueError:continue
   if d.get('type')=='join' and key is None:
    k=d.get('room');r=d.get('role')
    if not isinstance(k,str) or not 8<=len(k)<=128 or r not in ('trainer','display'):continue
    if r in rooms.get(k,{}):await ws.send_json({'type':'error','message':'Rolle im Raum bereits belegt'});continue
    key,role=k,r;rooms.setdefault(key,{})[role]=ws;await pair()
   elif key and d.get('type') in ('offer','answer','ice','retry'):
    if d['type']=='retry':await pair();continue
    other=rooms.get(key,{}).get('display' if role=='trainer' else 'trainer')
    if other and not other.closed:await other.send_json(d)
 finally:
  if key:
   r=rooms.get(key,{});r.pop(role,None)
   for s in r.values():await s.send_json({'type':'left'})
   if not r:rooms.pop(key,None)
 return ws
async def home(request):return web.FileResponse(root/'index.html')
async def static(request):
 name=request.match_info['name'];allowed={'index.html','koerperspiele.html','projection.html','rtc.js','manifest.json','service-worker.js','icon-192.png','icon-512.png'}
 if name not in allowed:raise web.HTTPNotFound()
 return web.FileResponse(root/name)
app=web.Application();app.router.add_get('/signal',signal);app.router.add_get('/',home);app.router.add_get('/{name}',static)
if __name__=='__main__':web.run_app(app,host='0.0.0.0',port=int(os.environ.get('PORT','8080')))
