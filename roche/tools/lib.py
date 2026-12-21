import re,json,unicodedata,subprocess,os,api
TONE={'oá':'óa','oà':'òa','oả':'ỏa','oã':'õa','oạ':'ọa','uý':'úy','uỳ':'ùy','uỷ':'ủy','uỹ':'ũy','uỵ':'ụy','oé':'óe','oè':'òe'}
def norm(s):
    s=unicodedata.normalize('NFC',str(s or '')).lower()
    for a,b in TONE.items(): s=s.replace(a,b)
    return re.sub(r'\s+',' ',s)
def has(s,kws):
    s=norm(s)
    for k in kws:
        k=norm(k)
        if re.search(r'(?<![\w])'+re.escape(k)+r'(?![\w])',s): return True
    return False
def first(s,kws):
    s=norm(s)
    for k in kws:
        if s.startswith(norm(k)): return True
    return False
def jparse(v):
    if isinstance(v,str):
        t=v.strip()
        if t[:1] in '[{':
            try: return json.loads(t)
            except Exception: return v
    return v
SKIP=['mượn','cho mượn','đặt máy']
DEV=['máy','thiết bị','hệ thống','bộ máy','kính hiển vi','tủ an toàn','tủ ấm','tủ lạnh','tủ sấy','tủ hút','tủ bảo quản','tủ mát','tủ đông','tủ cấy','tủ thao tác','nồi hấp','bể ổn nhiệt','bể điều nhiệt','cân phân tích','cân điện tử','cân kỹ thuật','monitor','robot']
CONS=['catheter','ống thông','sonde','kim','bơm tiêm','dây truyền','dây nối','dây dẫn','dây garo','bộ dây','túi','băng','gạc','chỉ','stent','bóng nong','giá đỡ','mạch máu nhân tạo','nhân tạo','cấy ghép','ốc tai','điện cực','đầu dò','cảm biến','mặt nạ','mask','găng','bàn chải','lưỡi dao','dao mổ','kẹp','clip','ghim','vít','nẹp','lọ','ống nghiệm','ống','đầu côn','tip','pipet','lam','lamen','khay','hộp','giấy','màng','phin lọc','bộ lọc','filter','van','khóa','nút','nắp','dùng một lần','dùng 1 lần','tiêu hao','vô trùng','tiệt trùng','sử dụng cho máy','dùng cho máy','cho máy','của máy','theo máy','tương thích','thay thế','linh kiện','phụ kiện','pin','bóng đèn','trợ thính','tích hợp','cuvet','cóng','que']
CHEM=['hóa chất','sinh phẩm','thuốc thử','dung dịch','chất chuẩn','chất kiểm','chất hiệu chuẩn','hiệu chuẩn','calibrator','control','kit','test','que thử','môi trường','reagent','diluent','lyse','cleaner','đệm','buffer','huyết thanh','kháng thể','kháng nguyên','mẫu nội kiểm','mẫu ngoại kiểm','nội kiểm','ngoại kiểm','methanol','ethanol','giemsa','nhuộm','chỉ thị','thạch','cartridge','cassette','khay thử','strip','định lượng','định tính','probe','primer','master mix','enzyme','chất nền','chất pha loãng','nước cất','axit','acid','hóa phẩm']
REPAIR=['thay thế','sửa chữa','bảo dưỡng','bảo trì','linh kiện']
def clean_name(n):
    n=re.sub(r'^\s*[\(\[]?\s*\d+(\.\d+)*\s*[\)\].:\-]?\s+','',str(n or '').strip())
    return n
def item_type(name,pkg=''):
    n=clean_name(name); s=norm(n)
    if not s or has(s,SKIP): return None
    if s.startswith('thuốc') and not s.startswith('thuốc thử') and not s.startswith('thuốc nhuộm'): return 'Thuốc'
    if first(s,DEV):
        if s.startswith('máy xét nghiệm') or (not has(s,CONS)):
            return 'Vật tư' if has(pkg,REPAIR) else 'Thiết bị'
    if has(s,CHEM): return 'Hóa chất'
    return 'Vật tư'
ORD=['Thiết bị','Hóa chất','Vật tư','Thuốc']
def loai_of(names,pkg):
    t={item_type(n,pkg) for n in names}-{None}
    return ', '.join(x for x in ORD if x in t)
def loai_by_pkg(pkg):
    s=norm(pkg);t=set()
    if (has(s,['máy','thiết bị','trang thiết bị']) and not has(s,['cho máy','theo máy','của máy','dùng cho','sử dụng cho','sử dụng trên','chạy máy','trên máy','là vật tư','linh kiện','vật tư thiết bị'])) or has(s,['mua máy','mua sắm máy']): t.add('Thiết bị')
    if has(s,['hóa chất','sinh phẩm','thuốc thử','kit','test','chất chuẩn','hóa phẩm']): t.add('Hóa chất')
    if has(s,['vật tư','dụng cụ','ống','kim']): t.add('Vật tư')
    if s.startswith('thuốc') or has(s,['mua thuốc','cung cấp thuốc','gói thuốc']): t.add('Thuốc')
    if not t: t.add('Vật tư')
    return ', '.join(x for x in ORD if x in t)
SP=[('Huyết học',['huyết học','tế bào máu','công thức máu','celltac','hemolynac','isotonac','cleanac','mek','cbc','hemoglobin','hồng cầu lưới']),
 ('Sinh hóa',['sinh hóa','glucose','cholesterol','triglycerid','triglyceride','ure','urea','creatinin','creatinine','ast','alt','got','gpt','ggt','bilirubin','albumin','protein toàn phần','acid uric','amylase','hba1c','hdl','ldl','ck-mb','crp','ldh','alp','lipase','calci','magie','sắt']),
 ('Điện giải',['điện giải','ise','na+','k+','natri','kali','clo']),
 ('Khí máu',['khí máu','blood gas']),
 ('Miễn dịch',['miễn dịch','elisa','hbsag','hiv','hcv','troponin','tsh','ft4','ft3','cea','afp','psa','ca 125','ca 19-9','ferritin','procalcitonin','hormon','kháng thể','kháng nguyên','test nhanh','dengue','vitamin d','insulin','cortisol','beta hcg','βhcg']),
 ('Nước tiểu',['nước tiểu','urine','cặn nước tiểu','urilyzer']),
 ('Đông máu',['đông máu','aptt','fibrinogen','d-dimer','thrombin','prothrombin','thromboplastin','thrombolyzer','pt-inr','inr']),
 ('Máu lắng',['máu lắng','esr','tốc độ lắng','microsed']),
 ('Ngưng tập tiểu cầu',['ngưng tập tiểu cầu']),
 ('Nội kiểm',['nội kiểm','qc','chất kiểm']),
 ('HP hơi thở',['hơi thở','c13 urea','c14 urea','urea 13c','urea 14c','13c-urea','14c-urea','urea (13c)','urea (14c)','helicobacter','urea c13','urea c14']),
 ('Sinh học phân tử',['pcr','realtime pcr','real-time pcr','tách chiết','phân tích di truyền','điện di','giải trình tự','máy nhân gen','kit phát hiện','xét nghiệm gen','dna','rna','adn','arn','sinh học phân tử','master mix','primer','probe']),
 ('Nhóm máu',['định nhóm máu','định danh nhóm máu','nhóm máu','anti-a','anti-b','anti-d']),
 ('Tủy xương',['chọc hút tủy xương','sinh thiết tủy xương','chọc tủy xương','tủy xương'])]
def sanpham_of(names,pkg='',lots=()):
    from collections import Counter
    c=Counter()
    for n in list(names)+list(lots)+[pkg]:
        s=norm(n)
        for g,kws in SP:
            if has(s,kws): c[g]+=1
    if not c: return 'Khác'
    return ', '.join(g for g,_ in c.most_common(3))
def strings(o,acc,skipkeys=('formContent',)):
    o=jparse(o)
    if isinstance(o,dict):
        for k,v in o.items():
            if k in skipkeys: continue
            strings(v,acc,skipkeys)
    elif isinstance(o,list):
        for v in o: strings(v,acc,skipkeys)
    elif isinstance(o,str):
        t=o.strip()
        if t and not re.fullmatch(r'[\w\-]{30,}|[\d\-:T.\s]+|null|None',t): acc.append(t)
def nhan_batch(d):
    import tempfile
    a=tempfile.mktemp(suffix='.json');b=tempfile.mktemp(suffix='.json')
    json.dump(d,open(a,'w'),ensure_ascii=False)
    subprocess.run(['node',os.path.join(os.path.dirname(os.path.abspath(__file__)),'nhan.js'),a,b],check=True)
    return json.load(open(b))
EMPTY={'xxx','không yêu cầu','khong yeu cau','-','/','none','null','n/a',''}
PFX=['Hãng sản xuất (máy chính):','Hãng, nước chủ sở hữu:','Xuất xứ (máy chính):','Nhãn hiệu:','Model:','Ký mã hiệu:']
def cl(v):
    s=str(v if v is not None else '').replace('\r',' ').replace('\n',' ')
    for p in PFX: s=re.sub(re.escape(p),'',s,flags=re.I)
    s=re.sub(r'\s+',' ',s).strip(' -;')
    return '' if norm(s) in EMPTY else s
def num(v):
    try:
        if v is None or v=='': return 0.0
        if isinstance(v,str): v=v.replace(',','')
        return float(v)
    except Exception: return 0.0
