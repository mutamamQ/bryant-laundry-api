import asyncio,json,sys,urllib.request,websockets
# attach to each visible tab, reload, log network requests+responses
import os
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'net_%s.json')
async def cap(t,secs):
    reqs={};log=[]
    async with websockets.connect(t['webSocketDebuggerUrl'],max_size=2**28) as ws:
        i=0
        async def send(m,**p):
            nonlocal i;i+=1;await ws.send(json.dumps({'id':i,'method':m,'params':p}));return i
        await send('Network.enable');await send('Page.reload',ignoreCache=True)
        pend={}
        end=asyncio.get_event_loop().time()+secs
        while True:
            left=end-asyncio.get_event_loop().time()
            if left<=0:break
            try:msg=json.loads(await asyncio.wait_for(ws.recv(),left))
            except asyncio.TimeoutError:break
            m=msg.get('method')
            if m=='Network.requestWillBeSent':
                r=msg['params'];reqs[r['requestId']]={'url':r['request']['url'],'method':r['request']['method'],'postData':r['request'].get('postData'),'headers':r['request']['headers'],'type':r.get('type')}
            elif m=='Network.responseReceived':
                r=msg['params']
                if r['requestId'] in reqs:reqs[r['requestId']].update(status=r['response']['status'],mime=r['response']['mimeType'],rheaders=r['response']['headers'])
            elif m=='Network.loadingFinished':
                rid=msg['params']['requestId']
                if rid in reqs and reqs[rid].get('type') in('XHR','Fetch','Document','Script','Other'):
                    pend[await send('Network.getResponseBody',requestId=rid)]=rid
            elif m in('Network.webSocketFrameReceived','Network.webSocketFrameSent'):
                log.append({'ws':m,'data':msg['params']['response']['payloadData'][:5000]})
            elif m=='Network.webSocketCreated':
                log.append({'wsurl':msg['params']['url']})
            elif 'id' in msg and msg['id'] in pend:
                rid=pend.pop(msg['id']);b=msg.get('result',{}).get('body','')
                reqs[rid]['body']=b[:200000]
    return list(reqs.values())+log
async def main():
    secs=int(sys.argv[1]) if len(sys.argv)>1 else 20
    ts=[t for t in json.load(urllib.request.urlopen('http://localhost:9333/json')) if t['type']=='page' and t['url'].startswith('http') and 'recaptcha' not in t['url']]
    res=await asyncio.gather(*[cap(t,secs) for t in ts],return_exceptions=True)
    for t,r in zip(ts,res):
        n=t['url'].split('//')[1].replace('/','_').replace('?','_')[:60]
        if isinstance(r,Exception):print(t['url'],r);continue
        json.dump(r,open(OUT%n,'w'),indent=1);print(n,len(r))
asyncio.run(main())
