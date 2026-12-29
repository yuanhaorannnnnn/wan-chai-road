"""Start the delivered launcher on loopback, advance a new session and read its own camera and scanner."""
import hashlib
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler
from urllib.parse import urlsplit, urlencode
from urllib.error import HTTPError
from PIL import Image
from io import BytesIO
from contextlib import closing
import subprocess,tempfile,sys,json,os,signal,time,math

OUT=Path(os.environ['HK_AD_ROOT']).resolve()
D=OUT/'D/world'
STUDY=OUT/'study'
def read(path):
    return json.loads(path.read_bytes())
def write(path, value):
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+'\n')
def digest(path):
    with path.open('rb') as src:return hashlib.file_digest(src,'sha256').hexdigest()

def capture(folder):
    with tempfile.TemporaryDirectory()as scratch:
        env=dict(os.environ,PYTHONDONTWRITEBYTECODE='1',NUMBA_CACHE_DIR=scratch)
        env.pop('PYTHONPATH',None)
        env.pop('HK_AD_ROOT',None)
        proc=subprocess.Popen([sys.executable,'-u',str(OUT/'open_world.py'),'--server-only',
                 '--recordings',str(Path(scratch)/'recordings')],env=env,cwd=scratch,
                 stdout=subprocess.PIPE,text=True,start_new_session=True)
        try:
            url=next(x.strip() for x in proc.stdout if x.startswith('http://127.0.0.1:') and 'district.html?' in x)
            bits=urlsplit(url)
            assert bits.hostname=='127.0.0.1'
            base='http://127.0.0.1:'+str(bits.port)+'/api/'
            query=urlencode(dict(world=read(D/'manifest.json')['id'],version=digest(D/'manifest.json')))
            get=build_opener(ProxyHandler({}))
            def request(path,body=None,fmt='json',method=None):
                req=Request(base+path+'?'+query,None if body is None else json.dumps(body).encode(),
                      {'Content-Type':'application/json','Accept':'image/jpeg' if fmt=='photo'else 'application/json'},method=method)
                try:
                    with get.open(req,timeout=185)as reply:
                        payload=reply.read()
                        if fmt=='photo':assert reply.headers.get_content_type()=='image/jpeg'
                        return json.loads(payload) if payload and fmt=='json'else payload
                except HTTPError as exc:
                    print('API error',exc.code,exc.read()[:530],flush=True)
                    raise
            status=request('status')
            print('physics',status['physics'],'ready',status['ready'],flush=True)
            assert status['ready'] and status['physics']['provider']=='wan_chai_r5:MountedScene',status.get('error')
            init=request('sessions',dict(scenario='solo',view='cockpit',synchronous_mode=True))
            mine='sessions/'+init['session_id']
            try:
                records=[]
                for n in range(7):
                    after=request(mine+'/advance',dict(control=dict(throttle=.39)))
                    assert after['session_id']==init['session_id'] and after['run_id']==init['run_id']
                    records.append(after['observations'])
                print('observations',str(records[-1])[:290],flush=True)
                assert all(records[-1][k]for k in ('camera','lidar'))
                jpeg=request(mine+'/camera',fmt='photo')
                scan=request(mine+'/lidar')
                print('beam fields',list(scan),flush=True)
                folder.mkdir(exist_ok=True,parents=True)
                photo=folder/'driver.jpg'
                photo.write_bytes(jpeg)
                with Image.open(BytesIO(jpeg))as im:
                    size=list(im.size);im.verify()
                output=dict(provider=status['physics']['provider'],api='Roadworld Session',world=read(D/'manifest.json')['id'],
                    manifest=digest(D/'manifest.json'),launcher=digest(OUT/'open_world.py'),component=digest(OUT/'D/wan_chai_r5.py'),
                    synchronous=True,advances=len(records),observations=records,live_photo_sha256=digest(photo),
                    view='cockpit',photo_size=size,read_camera=True,read_lidar=True,
                    renderer=status['camera'],sensor=status['lidar'],physics=status['physics'],event_types=[item['type']for item in after.get('events',[])])
                write(folder/'driver-scan.json',scan)
                write(folder/'session.json',output)
                print('finished',size,output['event_types'],flush=True)
            finally:
                request(mine,fmt='empty',method='DELETE')
        finally:
            if proc.poll() is None:
                os.killpg(proc.pid,signal.SIGINT)
                try:proc.wait(timeout=17)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid,signal.SIGTERM);proc.wait(timeout=9)

if __name__=='__main__':
    dest=Path(sys.argv[1])if len(sys.argv)>1 else STUDY/'transport'
    if dest.exists():raise FileExistsError(dest)
    capture(dest)
