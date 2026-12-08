import json,csv,os,sys,time,urllib.request
from datetime import datetime,timezone
# Bryant laundry API: snapshot peak-times + log live machine status
LCL='https://laundryconnectlive.com/api'
UA={'User-Agent':'Mozilla/5.0'}
OUT=os.path.join(os.path.dirname(os.path.abspath(__file__)),'data')

def get(u,tries=3):
    for i in range(tries):
        try:return json.loads(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30).read())
        except Exception:
            if i==tries-1:raise
            time.sleep(3)

def rooms():
    return get(f'{LCL}/school-rooms/bulldogs')['rooms']

def peak_times():
    os.makedirs(OUT,exist_ok=True)
    days=['Sun','Mon','Tue','Wed','Thu','Fri','Sat']
    rows=[]
    for r in rooms():
        d=get(f'{LCL}/alliance/rooms/{r["id"]}/peak-times')
        for di,hrs in enumerate(d['grid']):
            for h,v in enumerate(hrs):rows.append([r['id'],r['name'],days[di],h,v,d.get('totalSamples')])
        time.sleep(1)
    f=os.path.join(OUT,f'peak_times_{datetime.now():%Y%m%d}.csv')
    with open(f,'w',newline='') as fh:
        w=csv.writer(fh);w.writerow(['loc_id','room','day','hour','busy_frac','total_samples']);w.writerows(rows)
    print(f,len(rows))

def snapshot(rs):
    ts=datetime.now(timezone.utc).isoformat(timespec='seconds')
    rows=[]
    for r in rs:
        try:ms=get(f'{LCL}/alliance/locations/{r["id"]}/machines')['data']
        except Exception as e:print('err',r['id'],e,file=sys.stderr);continue
        for m in ms:
            s=m.get('status') or {};t=m['machineType']
            rows.append([ts,r['id'],r['name'],m['id'],m['machineNumber'],'dryer' if t['isDryer'] else 'washer',
                         s.get('statusId'),s.get('remainingSeconds'),s.get('isDoorOpen'),(s.get('selectedCycle') or {}).get('name'),s.get('receivedAt')])
        time.sleep(0.5)
    return rows

def log(every=300):
    os.makedirs(OUT,exist_ok=True)
    f=os.path.join(OUT,'machine_log.csv');new=not os.path.exists(f)
    rs=rooms()
    while True:
        rows=snapshot(rs)
        with open(f,'a',newline='') as fh:
            w=csv.writer(fh)
            if new:w.writerow(['ts_utc','loc_id','room','machine_id','machine_no','type','status','remaining_s','door_open','cycle','received_at']);new=False
            w.writerows(rows)
        print(datetime.now().strftime('%H:%M'),len(rows),'rows',flush=True)
        if every<=0:break
        time.sleep(every)

if __name__=='__main__':
    cmd=sys.argv[1] if len(sys.argv)>1 else 'log'
    if cmd=='peak':peak_times()
    elif cmd=='once':log(0)
    else:log(int(sys.argv[2]) if len(sys.argv)>2 else 300)
