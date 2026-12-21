import api,lib,json,re
from lib import norm,has,cl,num,jparse
def e_items(x):
    """danh muc moi thau"""
    bf=x['bidForm']
    if bf=='CGTTRG': d=api.post('lcnt_tbmcgtt_hsmt',{'id':x['id'],'processApply':'CGTTRG'})
    elif bf in ('DTRR','CHCT','DTHC','CGTT'): d=api.post('lcnt_tbmt_hsmt?token=',{'id':x['id'],'processApply':'LDT'})
    else: return None
    if not d: return None
    leaves=[];lots={};texts=[];ch5=None
    for e in d.get('bidoInvBiddingDTO') or []:
        fv=jparse(e.get('formValue'))
        if e.get('chapterCode')=='P2' and isinstance(fv,dict):
            ft=fv.get('fileTech') or ((fv.get('attachFiles') or [None])[0])
            if isinstance(ft,dict) and ft.get('fileId'): ch5={'name':ft.get('fileName'),'id':ft.get('fileId')}
        acc=[];walk(fv,acc)
        for o in acc:
            if o.get('isParent') is True: continue
            nm=o.get('name') or o.get('tenThuoc')
            if nm:
                nm=str(nm).strip()
                if norm(nm).startswith('mẫu số') or norm(nm).startswith('phạm vi cung cấp'): continue
                leaves.append({'name':nm,'qty':o.get('qty') or o.get('quantity'),'uom':o.get('uom'),
                  'spec':cl(o.get('specification') or o.get('description') or o.get('reqLabel') or ''),
                  'code':cl(o.get('code')),'hang':cl(o.get('manufacture') or o.get('brand')),'origin':cl(o.get('goodsOrigin')),
                  'parent':o.get('parent'),'hamluong':o.get('nongDo') or o.get('hamLuong')})
            elif o.get('lotName'):
                lots[str(o.get('id') or o.get('lotNo'))]={'lotName':o['lotName'],'lotPrice':o.get('lotPrice') or o.get('lotEstimatePrice'),'lotNo':o.get('lotNo')}
        tx=[];lib.strings(fv,tx);texts+=tx
    seen=set();items=[]
    for l in leaves:
        k=(l['name'],str(l['qty']),str(l['parent']))
        if k in seen: continue
        seen.add(k);items.append(l)
    lotl=[];sl=set()
    for v in lots.values():
        if v['lotName'] in sl: continue
        sl.add(v['lotName']);lotl.append(v)
    # map lot names to items
    lid={k:v['lotName'] for k,v in lots.items()}
    for it in items: it['lot']=lid.get(str(it['parent']),'')
    if not items: items=[{'name':v['lotName'],'qty':None,'uom':None,'spec':'','code':'','hang':'','origin':'','lot':v['lotName'],'lotPrice':v['lotPrice']} for v in lotl]
    return {'items':items,'lots':lotl,'texts':texts,'ch5':ch5}
def walk(o,acc):
    o=jparse(o)
    if isinstance(o,dict):
        if any(k in o for k in ('qty','uom','quantity','lotNo','tenThuoc')) and (o.get('name') or o.get('tenThuoc') or o.get('lotName')): acc.append(o)
        for v in o.values(): walk(v,acc)
    elif isinstance(o,list):
        for v in o: walk(v,acc)
def b_goods(x):
    if not x.get('inputResultId'): return None
    d=api.post('expose/contractor-input-result/get?token=',{'id':x['inputResultId']})
    if not d: return None
    dd=d.get('bideContractorInputResultDTO') or {}
    goods=[];lots=[];texts=[dd.get('bidName') or '']
    anyg=False
    for l in dd.get('lotResultDTO') or []:
        win=[c for c in (l.get('contractorList') or []) if c.get('bidResult')==1]
        wn='; '.join(dict.fromkeys((c.get('orgFullname') or '').strip() for c in win))
        wp=sum(num(c.get('bidWiningPrice') or c.get('lotFinalPrice')) for c in win)
        lots.append({'lotName':l.get('lotName') or '','lotPrice':l.get('lotPrice'),'winner':wn,'price':wp,'nwin':len(win)})
        texts.append(l.get('lotName') or '')
        gl=jparse(l.get('goodsList'))
        lg=[]
        if gl:
            anyg=True
            for g in (gl if isinstance(gl,list) else [gl]):
                g=jparse(g)
                if not isinstance(g,dict): continue
                fv=jparse(g.get('formValue'))
                tab=None
                if isinstance(fv,dict):
                    lc=jparse(fv.get('lotContent'))
                    if isinstance(lc,dict): tab=lc.get('Table')
                if tab:
                    for t in tab:
                        if t.get('isParent') is True: continue
                        lg.append(dict(item=cl(t.get('name')),model=cl(t.get('labelGood') or t.get('label')),kmh=cl(t.get('codeGood')),hang=cl(t.get('manufacturer')),xuatxu=cl(t.get('origin')),sl=num(t.get('qty')),dongia=num(t.get('bidPrice') or t.get('unitPrice')),winner=wn,lot=l.get('lotName') or ''))
                elif g.get('name'):
                    lg.append(dict(item=cl(g.get('name')),model=cl(g.get('lableGood') or g.get('labelGood')),kmh=cl(g.get('code')),hang=cl(g.get('manufacturer')),xuatxu=cl(g.get('origin')),sl=num(g.get('quantity')),dongia=num(g.get('priceUnit')),winner=wn,lot=l.get('lotName') or ''))
            tx=[];lib.strings(gl,tx);texts+=tx
        if len(lg)==1 and not lg[0]['dongia'] and lg[0]['sl']: lg[0]['dongia']=round(wp/lg[0]['sl'],2)
        goods+=lg
    if not anyg:
        lotp={x['lotName']:x for x in lots}
        for it in dd.get('lotResultItems') or []:
            fv=jparse(it.get('formValue'))
            arr=fv if isinstance(fv,list) else ([fv] if isinstance(fv,dict) else [])
            tx=[];lib.strings(fv,tx);texts+=tx
            lg=[]
            for t in arr:
                if not isinstance(t,dict) or t.get('isParent') is True or not t.get('name'): continue
                lg.append(dict(item=cl(t.get('name')),model=cl(t.get('labelGood')),kmh=cl(t.get('codeGood')),hang=cl(t.get('manufacturer')),xuatxu=cl(t.get('origin')),sl=num(t.get('qty')),dongia=num(t.get('bidPrice') or t.get('unitPrice')),winner=(it.get('contractorName') or '').strip(),lot=t.get('lotName') or (lots[0]['lotName'] if len(lots)==1 else '')))
            for g in lg:
                if not g['dongia'] and g['sl']:
                    L=lotp.get(g['lot'])
                    same=[z for z in lg if z['lot']==g['lot']]
                    if L and len(same)==1 and L['price']: g['dongia']=round(L['price']/g['sl'],2)
            goods+=lg
    # drug packages: lots as items when no goods
    return {'goods':goods,'lots':lots,'texts':texts,'investor':dd.get('investorName'),'publicDate':dd.get('publicDate')}
def period(x):
    bf=x['bidForm']
    try:
        if bf=='CGTTRG':
            d=api.post('online-reoffer/detail',{'id':x['id']})
            b=(d or {}).get('bidDetail') or {}
            v,u=b.get('cperiod'),b.get('cperiodUnit')
        elif bf in ('DTRR','CHCT','DTHC'):
            d=api.post('lcnt_tbmt_ttc_ldt?token=',{'id':x['id']})
            def f(o):
                if isinstance(o,dict):
                    if o.get('contractPeriod') is not None: return o
                    for v in o.values():
                        r=f(v)
                        if r: return r
                return None
            o=f(d) or {}
            v,u=o.get('contractPeriod'),o.get('contractPeriodUnit')
        else: return None
    except Exception: return None
    if v in (None,''): return None
    U={'M':'tháng','D':'ngày','Y':'năm','W':'tuần','Q':'quý'}
    try: v=int(float(v))
    except: pass
    return f"{v} {U.get(u,u or '')}".strip()
