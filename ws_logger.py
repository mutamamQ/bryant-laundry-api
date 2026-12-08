import asyncio,json,csv,os,sys,time,random
from datetime import datetime,timezone
import websockets
# Live Bryant laundry logger: Alliance Wash Alert websocket -> data/ws_events.csv (+ ws_changes.csv)
URL='wss://websocket.alliancelaundrydigital.com/?app=wa&ver=3.0.1'
ORIGIN='https://wa.sqinsights.com'
ROOMS=['16324','19153','19154','19155','19156','19157','19158','19159','19160','19161','19162','19163','19164',
       '19166','19167','19168','19169','19170','19172','19173','19174','19175','19176','19178']
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data')
HDR=['ts_utc','room_id','machine_id','status','remaining_s','door_open','cycle','received_at']
APP={'app':'wa','ver':'3.0.1'}
last={}  # machine_id -> (status,door,cycle), for change detection

def writer(name,hdr):
    f=os.path.join(OUT,name);new=not os.path.exists(f) or os.path.getsize(f)==0
    fh=open(f,'a',newline='');w=csv.writer(fh)
    if new:w.writerow(hdr);fh.flush()
    return fh,w

def row(m):
    d=m.get('data') or {}
    ts=datetime.fromtimestamp(m.get('ts') or time.time(),timezone.utc).isoformat(timespec='seconds')
    return [ts,d.get('roomId') or m.get('topic','').split(':')[-1],m.get('machineId') or d.get('id'),d.get('statusId'),
            d.get('remainingSeconds'),d.get('isDoorOpen'),(d.get('selectedCycle') or {}).get('name'),d.get('receivedAt')]

async def pinger(ws,every=90):
    while True:
        await asyncio.sleep(every)
        await ws.send(json.dumps({'eventType':'PING',**APP}))

async def session(ev,ch,drop=0):
    async with websockets.connect(URL,origin=ORIGIN,ping_interval=None,open_timeout=20,max_size=2**22) as ws:
        for r in ROOMS:await ws.send(json.dumps({'eventType':'SUBSCRIBE','roomId':r,'topics':[f'room:{r}'],**APP}))
        await ws.send(json.dumps({'eventType':'PING',**APP}))
        log('connected, subscribed',len(ROOMS),'rooms')
        p=asyncio.create_task(pinger(ws));t0=time.time()
        try:
            while True:
                if drop and time.time()-t0>drop:log('test drop');await ws.close();return
                try:raw=await asyncio.wait_for(ws.recv(),timeout=min(300,drop) if drop else 300)
                except asyncio.TimeoutError:
                    if drop:continue
                    log('no data 300s, reconnecting');return  # silence >5 min -> reconnect
                try:m=json.loads(raw)
                except ValueError:log('raw',str(raw)[:80]);continue
                if m.get('eventType')=='PONG':log('pong');continue
                if m.get('eventType')!='MACHINE_STATUS':log('other',str(m)[:120]);continue
                r=row(m);ev[1].writerow(r);ev[0].flush()
                k=(r[3],r[5],r[6])
                if last.get(r[2])!=k:  # status/door/cycle changed (first sighting counts too)
                    ch[1].writerow(r+[(last.get(r[2]) or [None])[0]]);ch[0].flush();last[r[2]]=k
        finally:p.cancel()

def log(*a):print(datetime.now().strftime('%H:%M:%S'),*a,flush=True)

async def main(dur=0,drop=0):
    os.makedirs(OUT,exist_ok=True)
    ev=writer('ws_events.csv',HDR);ch=writer('ws_changes.csv',HDR+['prev_status'])
    t0=time.time();back=1
    while not dur or time.time()-t0<dur:
        s=time.time()
        try:
            await asyncio.wait_for(session(ev,ch,drop),timeout=dur-(time.time()-t0) if dur else None)
        except asyncio.TimeoutError:break
        except Exception as e:log('closed:',type(e).__name__,e)
        back=1 if time.time()-s>60 else min(back*2,120)  # reset backoff after a healthy session
        log(f'reconnect in {back}s');await asyncio.sleep(back+random.random())

if __name__=='__main__':
    # python ws_logger.py [run_seconds] [drop_every_s]   (0 = forever; drop is for reconnect testing)
    a=[int(x) for x in sys.argv[1:3]]+[0,0]
    try:asyncio.run(main(a[0],a[1]))
    except KeyboardInterrupt:pass
