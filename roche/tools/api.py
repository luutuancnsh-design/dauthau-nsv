import requests,json,time,hashlib,os,threading
B='https://muasamcong.mof.gov.vn/o/egp-portal-contractor-selection-v2/services/'
import ssl
from requests.adapters import HTTPAdapter
class _A(HTTPAdapter):
    def init_poolmanager(self,*a,**k):
        ctx=ssl.create_default_context(cafile=os.environ.get('REQUESTS_CA_BUNDLE'))
        ctx.set_ciphers('DEFAULT:@SECLEVEL=0')
        k['ssl_context']=ctx; return super().init_poolmanager(*a,**k)
    def proxy_manager_for(self,*a,**k):
        ctx=ssl.create_default_context(cafile=os.environ.get('REQUESTS_CA_BUNDLE'))
        ctx.set_ciphers('DEFAULT:@SECLEVEL=0')
        k['ssl_context']=ctx; return super().proxy_manager_for(*a,**k)
S=requests.Session()
S.mount('https://',_A(pool_maxsize=12))
C=os.environ.get('MSC_CACHE','/tmp/msc_cache');os.makedirs(C,exist_ok=True)
lock=threading.Semaphore(6)
def post(path,body,cache=True,tries=6):
    k=hashlib.md5((path+json.dumps(body,sort_keys=True)).encode()).hexdigest()
    f=os.path.join(C,k+'.json')
    if cache and os.path.exists(f):
        return json.load(open(f))
    sep='&' if '?' in path else ''
    for i in range(tries):
        try:
            with lock:
                r=S.post(B+path,json=body,headers={'Content-Type':'application/json'},timeout=60)
            if r.status_code in (403,429,502,503,504):
                time.sleep(3*(i+1)); continue
            if r.status_code!=200:
                return None
            d=r.json()
            if cache: json.dump(d,open(f,'w'),ensure_ascii=False)
            return d
        except Exception as e:
            time.sleep(2*(i+1))
    return None
def getfile(fid,out):
    if os.path.exists(out) and os.path.getsize(out)>0: return out
    for i in range(4):
        try:
            r=S.get('https://muasamcong.mof.gov.vn/api/unau/edocproxy/file/share/'+fid,timeout=120)
            if r.status_code==200 and r.content:
                open(out,'wb').write(r.content); return out
            time.sleep(3)
        except Exception: time.sleep(3)
    return None
def search(kw,datefield,frm,to,fields=("notifyNo","bidName"),typ="es-notify-contractor",extra=None,cache=False):
    out=[];p=0
    while True:
        flt=[{"fieldName":"type","searchType":"in","fieldValues":[typ]},{"fieldName":datefield,"searchType":"range","from":frm,"to":to}]
        if extra: flt+=extra
        body=[{"pageSize":50,"pageNumber":p,"query":[{"index":"es-contractor-selection","keyWord":kw,"matchType":"all-1","matchFields":list(fields),"filters":flt}]}]
        d=post('smart/search?token=',body,cache=cache)
        if not d: break
        c=d.get('page',{}).get('content',[])
        out+=c
        if len(c)<50 or p>40: break
        p+=1
    return out
