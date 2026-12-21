#!/usr/bin/env python3
"""Thu thập dữ liệu đấu thầu liên quan Roche từ muasamcong và ghi vào roche/data/.
Chạy: python3 roche/tools/run.py   (từ gốc repo dauthau-nsv)
Chỉ ghi trong roche/data/. Không đụng data/ của site cũ."""
import os, sys, json, re, datetime, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import api, lib, details
from lib import norm, has, item_type, num, cl, jparse

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)                      # roche/
DATA = os.path.join(ROOT, 'data')
OLD_HD = os.path.join(os.path.dirname(ROOT), 'data', 'hd', 'donvi.json')
NOW = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=7)
NOW = NOW.replace(tzinfo=None)
T = NOW.strftime('%Y-%m-%d')
D3 = (NOW - datetime.timedelta(days=2)).strftime('%Y-%m-%d')
LOG = []
def log(*a):
    s = ' '.join(str(x) for x in a); LOG.append(s); print(s, flush=True)

# ---------------- từ khóa ----------------
S1 = ["miễn dịch", "sinh học phân tử", "PCR", "realtime", "real-time", "tách chiết", "giải trình tự", "xét nghiệm gen",
      "di truyền", "HPV", "giải phẫu bệnh", "mô bệnh học", "hóa mô miễn dịch", "hoá mô miễn dịch", "tế bào học",
      "Roche", "cobas", "Elecsys", "Ventana", "BenchMark", "LightCycler", "MagNA Pure", "AVENIO", "CoaguChek",
      "Accu-Chek", "Liat", "HbA1c", "axit nucleic", "acid nucleic", "sàng lọc máu", "tải lượng virus"]
# Nhóm xét nghiệm khác (giữ cả khi không nhắc Roche; gói có Roche được gắn nhãn riêng)
S2 = ["sinh hóa", "sinh hoá", "huyết học", "đông máu", "nước tiểu", "khí máu", "điện giải", "đường huyết", "HbA1c",
      "miễn dịch", "dấu ấn ung thư", "hormon", "tim mạch", "xét nghiệm"]
BROAD = ["xét nghiệm", "hóa chất", "hoá chất", "sinh phẩm", "thuốc thử", "in vitro", "IVD", "chẩn đoán"]
INV = ["bệnh viện", "trung tâm y tế", "kiểm soát bệnh tật", "chẩn đoán", "huyết học", "truyền máu", "pasteur",
       "vệ sinh dịch tễ", "viện", "y tế", "phòng khám"]
YCBG_KW = ["miễn dịch", "sinh học phân tử", "PCR", "giải phẫu bệnh", "Roche", "cobas", "Elecsys", "Ventana",
           "hóa chất xét nghiệm", "hoá chất xét nghiệm", "xét nghiệm", "máy xét nghiệm", "sinh phẩm"]
INVOK = ['bệnh viện', 'y tế', 'kiểm soát bệnh tật', 'chẩn đoán', 'kiểm nghiệm', 'huyết học', 'truyền máu', 'pasteur',
         'vệ sinh dịch tễ', 'sốt rét', 'dinh dưỡng', 'da liễu', 'phòng khám', 'nội tiết', 'ban quản lý dự án',
         'ban qlda', 'bqlda', 'quản lý dự án', 'viện', 'học viện quân y', 'đại học y']
NOISE = ['cải tạo', 'xây dựng', 'xây lắp', 'tư vấn', 'giám sát', 'thiết kế', 'thi công', 'nội thất', 'phần mềm',
         'bảo hiểm', 'suất ăn', 'thực phẩm', 'kiểm toán', 'đào tạo', 'vận chuyển', 'thuê', 'vắc xin', 'vaccine',
         'thú y', 'chăn nuôi', 'thủy sản', 'bảo vệ thực vật', 'văn phòng phẩm', 'ấn chỉ', 'biểu mẫu', 'in ấn', 'nha khoa',
         'sửa chữa', 'bảo dưỡng', 'bảo trì', 'dịch vụ', 'đổ mực', 'nhà thuốc', 'chỉ phẫu thuật', 'ngoại kiểm', 'gửi mẫu',
         'khí y tế', 'oxy', 'đồ vải', 'đồng phục']
QL = ['ban quản lý dự án', 'ban qlda', 'bqlda', 'quản lý dự án']

# nhóm sản phẩm Roche
G_MD = ['miễn dịch', 'elisa', 'điện hóa phát quang', 'eclia', 'hóa phát quang', 'clia', 'hbsag', 'anti-hbs', 'anti hbs',
        'hbeag', 'anti-hcv', 'anti hcv', 'hiv', 'troponin', 'tsh', 'ft4', 'ft3', 'cea', 'afp', 'psa', 'ca 125', 'ca 19-9',
        'ca 15-3', 'ca 72-4', 'cyfra', 'he4', 'pivka', 'ferritin', 'procalcitonin', 'nt-probnp',
        'probnp', 'bnp', 'beta hcg', 'β-hcg', 'βhcg', 'hcg', 'vitamin d', 'insulin', 'c-peptid', 'cortisol', 'amh',
        'il-6', 'interleukin', 'prolactin', 'estradiol', 'testosteron', 'progesteron', 'fsh', 'pth', 'calcitonin',
        'thyroglobulin', 'anti-tpo', 'trab', 'toxoplasma', 'rubella', 'cmv', 'syphilis', 'giang mai', 'chagas',
        'covid', 'sars-cov-2', 'kháng thể', 'kháng nguyên', 'immuno', 'immunoassay']
G_SH = ['sinh học phân tử', 'pcr', 'realtime', 'real-time', 'real time', 'tách chiết', 'giải trình tự', 'xét nghiệm gen',
        'dna', 'rna', 'adn', 'arn', 'tải lượng', 'đột biến', 'egfr', 'kras', 'brca', 'master mix', 'mastermix', 'primer',
        'probe', 'nucleic', 'nhân gen', 'genotyp', 'định type', 'hpv', 'mtb', 'di truyền']
G_GP = ['giải phẫu bệnh', 'mô bệnh học', 'hóa mô miễn dịch', 'hoá mô miễn dịch', 'hóa mô', 'hoá mô', 'ihc', 'tế bào học',
        'hematoxylin', 'eosin', 'papanicolaou', 'pap smear', 'nhuộm he', 'nhuộm h&e', 'nhuộm hóa mô',
        'sáp parafin', 'sáp paraffin', 'lam nhuộm', 'cắt mô', 'đúc mô', 'xử lý mô', 'microtome', 'fish', 'sish', 'her2', 'pd-l1',
        'ki-67', 'ki67']
NOT_ROCHE = ['test nhanh', 'que thử', 'khay thử', 'cassette', 'sắc ký', 'kit test nhanh', 'thử nhanh']
G_SHOA = ['sinh hóa', 'sinh hoá', 'glucose', 'cholesterol', 'triglycerid', 'triglyceride', 'urea', 'ure', 'creatinin',
          'creatinine', 'ast', 'alt', 'got', 'gpt', 'ggt', 'bilirubin', 'albumin', 'protein toàn phần', 'acid uric', 'axit uric',
          'amylase', 'hdl', 'ldl', 'ck-mb', 'crp', 'ldh', 'alp', 'lipase', 'calci', 'calcium', 'magie', 'sắt huyết thanh',
          'phospho', 'cholinesterase', 'microalbumin', 'hba1c', 'đường huyết']
G_HH = ['huyết học', 'tế bào máu', 'công thức máu', 'cbc', 'hồng cầu lưới', 'ly giải hồng cầu', 'dung dịch pha loãng máy huyết học']
G_DM = ['đông máu', 'aptt', 'fibrinogen', 'd-dimer', 'thrombin', 'prothrombin', 'thromboplastin', 'pt-inr', 'inr']
G_NT = ['nước tiểu', 'urine', 'cặn nước tiểu']
G_KM = ['khí máu', 'blood gas']
G_DG = ['điện giải', 'ise', 'na/k', 'na+', 'k+', 'cl-', 'điện cực']
GROUPS = [('Miễn dịch', G_MD), ('Sinh học phân tử', G_SH), ('Giải phẫu bệnh', G_GP), ('Sinh hóa', G_SHOA),
          ('Huyết học', G_HH), ('Đông máu', G_DM), ('Nước tiểu', G_NT), ('Khí máu', G_KM), ('Điện giải', G_DG)]
BRAND_GROUP = {'cobas e (miễn dịch)': 'Miễn dịch', 'Elecsys': 'Miễn dịch', 'cobas c (sinh hóa)': 'Sinh hóa',
               'Tina-quant': 'Sinh hóa', 'cobas integra': 'Sinh hóa', 'cobas pro': 'Sinh hóa', 'cobas pure': 'Sinh hóa',
               'cobas b (khí máu)': 'Khí máu', 'cobas u (nước tiểu)': 'Nước tiểu', 'cobas t (đông máu)': 'Đông máu',
               'CoaguChek': 'Đông máu', 'Accu-Chek': 'Đường huyết', 'cobas m (huyết học)': 'Huyết học', 'cobas 6500 (nước tiểu)': 'Nước tiểu', 'cobas SHPT': 'Sinh học phân tử',
               'cobas Liat': 'Sinh học phân tử', 'LightCycler': 'Sinh học phân tử', 'MagNA Pure': 'Sinh học phân tử',
               'AVENIO': 'Sinh học phân tử', 'Ventana': 'Giải phẫu bệnh', 'BenchMark': 'Giải phẫu bệnh'}
NONLAB = ['khử khuẩn', 'sát khuẩn', 'lọc thận', 'thẩm phân', 'rửa tay', 'vắc xin', 'vaccine', 'tiêm chủng',
          'huyết thanh kháng', 'kháng độc tố', 'kháng dại', 'globulin miễn dịch', 'immunoglobulin', 'ức chế miễn dịch',
          'thuốc', 'mũ', 'găng']

def groups_of(text, name=None):
    s = norm(text)
    if name is not None:
        t = item_type(name)
        if t in (None, 'Thuốc'): return set()
        nn = norm(name)
        if has(nn, ['bơm tiêm', 'kim tiêm', 'dầu parafin', 'dầu paraffin', 'găng', 'khẩu trang']): return set()
        if re.match(r'^(test|que|khay|bộ test|kit test|cassette test)\b', nn) and not has(s, ['elecsys', 'cobas', 'roche']): return set()
        if t == 'Vật tư':
            g = set()
            if has(s, ['pcr', 'realtime', 'tách chiết', 'nucleic', 'giải trình tự']): g.add('Sinh học phân tử')
            if has(s, ['giải phẫu bệnh', 'mô bệnh học', 'hóa mô', 'hoá mô', 'cắt mô', 'đúc mô', 'xử lý mô', 'microtome', 'lam nhuộm', 'sáp parafin', 'sáp paraffin', 'nến parafin']): g.add('Giải phẫu bệnh')
            return g
    if has(s, NONLAB) and not has(s, ['xét nghiệm', 'thuốc thử']): return set()
    g = set()
    for name, kws in GROUPS:
        if has(s, kws): g.add(name)
    if 'Giải phẫu bệnh' in g and has(s, ['hóa mô', 'hoá mô', 'ihc']): g.discard('Miễn dịch')
    if 'Miễn dịch' in g and has(s, NOT_ROCHE) and not has(s, ['elecsys', 'cobas', 'roche']): g.discard('Miễn dịch')
    return g
def rows_sp(item_groups, nh):
    from collections import Counter
    c = Counter()
    for gs in item_groups:
        for x in gs: c[x] += 1
    for t in nh:
        if t in BRAND_GROUP: c[BRAND_GROUP[t]] += 1
    return ', '.join(k for k, _ in c.most_common(3)) or 'Khác'

def d10(s): return (s or '')[:10]
def dm(s): return f"{s[8:10]}/{s[5:7]} {s[11:16]}" if s else ''
def dfull(s): return f"{s[8:10]}/{s[5:7]}/{s[0:4]} {s[11:16]}" if s else ''
def first(v):
    if isinstance(v, list): return v[0] if v else ''
    return v or ''

# ---------------- 1. tìm kiếm ----------------
HH = [{"fieldName": "investField", "searchType": "in", "fieldValues": ["HH"]}]
def collect():
    jobs = []
    for df in ['publicDate', 'bidCloseDate']:
        rng = (T + 'T00:00:00', T + 'T23:59:59')
        for k in S1: jobs.append(('s1', k, df, rng, ("notifyNo", "bidName"), None))
        for k in BROAD: jobs.append(('br', k, df, rng, ("notifyNo", "bidName"), HH))
        for k in S2: jobs.append(('s2', k, df, rng, ("notifyNo", "bidName"), None))
        for k in INV: jobs.append(('inv', k, df, rng, ("investorName",), HH))
    rng = (D3 + 'T00:00:00', T + 'T23:59:59')
    for k in S1: jobs.append(('s1', k, 'publicDateKqlcnt', rng, ("notifyNo", "bidName"), None))
    for k in BROAD: jobs.append(('br', k, 'publicDateKqlcnt', rng, ("notifyNo", "bidName"), HH))
    for k in S2: jobs.append(('s2', k, 'publicDateKqlcnt', rng, ("notifyNo", "bidName"), None))
    for k in INV: jobs.append(('inv', k, 'publicDateKqlcnt', rng, ("investorName",), HH))
    def run(j):
        src, k, df, rng, fl, ex = j
        return j, api.search(k, df, rng[0], rng[1], fields=fl, extra=ex)
    C = {}; fails = 0
    with cf.ThreadPoolExecutor(6) as ex:
        for j, res in ex.map(run, jobs):
            for x in res:
                n = x['notifyNo']; cur = C.get(n)
                if cur is None or str(x.get('notifyVersion', '')) > str(cur['x'].get('notifyVersion', '')):
                    C[n] = {'x': x, 'src': (cur or {}).get('src', set())}
                C[n]['src'].add(j[0] + ':' + j[1])
    log('ung vien', len(C))
    return C

def ycbg_collect():
    R = {}
    rng = (T + 'T00:00:00', T + 'T23:59:59')
    jobs = [(k, ("notifyNo", "name")) for k in YCBG_KW] + [(k, ("investorName",)) for k in INV]
    def run(j):
        return api.search(j[0], 'publicDate', rng[0], rng[1], fields=j[1], typ='es-ycbg')
    with cf.ThreadPoolExecutor(6) as ex:
        for res in ex.map(run, jobs):
            for x in res: R[x.get('notifyNo') or x['id']] = x
    out = {}
    def get(x): return x, api.post('get-request-quote', {'id': x['id']})
    with cf.ThreadPoolExecutor(6) as ex:
        for x, d in ex.map(get, R.values()):
            q = (d or {}).get('bidoRequestQuote') or {}
            if not q: continue
            fv = jparse(q.get('formValue'))
            forms = fv.get('forms') if isinstance(fv, dict) else fv
            if isinstance(forms, dict): forms = [forms] if 'Table' in forms else list(forms.values())
            items = []
            for f in forms or []:
                f = jparse(f); tab = f.get('Table') if isinstance(f, dict) else None
                if isinstance(tab, dict): tab = [tab]
                for t in tab or []:
                    if isinstance(t, dict) and t.get('category'):
                        items.append({'name': str(t['category']).strip(), 'desc': cl(t.get('description')), 'qty': t.get('qty'), 'unit': t.get('unit')})
            tx = []; lib.strings(fv, tx)
            out[q.get('requestQuoteNo')] = {'q': q, 'x': x, 'items': items, 'texts': tx}
    log('ycbg', len(out))
    return out

# ---------------- 2. chi tiết + lọc ----------------
def main():
    C = collect()
    cand = {}
    for n, v in C.items():
        x = v['x']; src = {s.split(':')[0] for s in v['src']}
        name = first(x.get('bidName')); inv = first(x.get('investorName'))
        pub = d10(x.get('publicDate')) == T; clo = d10(x.get('bidCloseDate')) == T
        kq = d10(x.get('publicDateKqlcnt')); kq3 = bool(kq) and D3 <= kq <= T
        if not (pub or clo or kq3): continue
        if has(name, NOISE) or x.get('bidField') in ('TV', 'XL', 'PTV'): continue
        if 'thuốc' in norm(name) and not has(name, ['thuốc thử']) and not has(name, S1[15:24]): continue
        if has(inv, ['thú y', 'chăn nuôi', 'thủy sản', 'nông nghiệp']): continue
        med = has(inv, INVOK)
        s1 = 's1' in src and has(name, S1)
        s2 = 's2' in src and has(name, S2)
        if not (s1 or med or s2): continue
        cand[n] = dict(x=x, name=name, inv=inv, pub=pub, clo=clo, kq=kq, kq3=kq3, s1=s1, med=med, s2=s2, src=sorted(src))
    log('sau loc ten', len(cand))

    def fetch(n):
        o = cand[n]; x = o['x']; r = {}
        if (o['pub'] or o['clo']) and x['bidForm'] in ('DTRR', 'CHCT', 'DTHC', 'CGTTRG', 'CGTT'):
            r['e'] = details.e_items(x); r['period'] = details.period(x)
        if x.get('inputResultId') and (o['kq3'] or o['pub'] or o['clo']):
            r['b'] = details.b_goods(x)
        return n, r
    with cf.ThreadPoolExecutor(8) as ex:
        for n, r in ex.map(fetch, list(cand)): cand[n]['det'] = r

    texts = {}
    for n, o in cand.items():
        e = o['det'].get('e') or {}; b = o['det'].get('b') or {}
        o['items'] = [i['name'] for i in (e.get('items') or [])] + [g['item'] for g in (b.get('goods') or [])]
        o['lots'] = [l['lotName'] for l in (e.get('lots') or [])] + [l['lotName'] for l in (b.get('lots') or [])]
        if not o['items'] and b.get('lots'): o['items'] = [l['lotName'] for l in b['lots'] if l['lotName']]
        texts[n] = '\n'.join([o['name']] + o['lots'] + o['items'] + (e.get('texts') or []) + (b.get('texts') or []))
    NH = lib.nhan_batch(texts)

    keep = {}
    for n, o in cand.items():
        nh = NH.get(n) or []
        e = o['det'].get('e') or {}
        specs = {i['name']: i.get('spec', '') for i in (e.get('items') or [])}
        ig = [groups_of(i + ' ' + specs.get(i, ''), i) for i in o['items']]
        hit = any(ig) or bool(nh)
        if (o['s1'] or o.get('s2')) and not o['items']:
            hit = hit or bool(groups_of(o['name'] + ' ' + ' '.join(o['lots']))) or has(o['name'], S1) or has(o['name'], S2)
        if not hit: continue
        o['nh'] = nh; o['ig'] = ig
        keep[n] = o
    log('giu lai', len(keep), 'roche', sum(1 for o in keep.values() if o['nh']))

    start, close, results, award, equip, supply = [], [], [], [], [], []
    for n, o in keep.items():
        x = o['x']; det = o['det']; e = det.get('e') or {}; b = det.get('b') or {}
        name = o['name']; inv = o['inv'] or b.get('investor') or ''
        names = o['items']
        loai = lib.loai_of(names, name) if names else lib.loai_by_pkg(name)
        sp = rows_sp([g for g in o['ig'] if g] or [groups_of(name)], o['nh'])
        lk = f"{x['id']}|{x.get('inputResultId') or ''}|{x['bidForm']}"
        budget = num(first(x.get('bidPrice')) if isinstance(x.get('bidPrice'), list) else x.get('bidPrice'))
        row = {'notifyNo': n, 'loai': loai or lib.loai_by_pkg(name), 'sanpham': sp, 'name': name.strip(), 'investor': inv.strip(),
               'ic': x.get('investorCode') or '', 'budget': budget}
        if x.get('publicDate'): row.update(startAt=dm(x['publicDate']), publicAt=dfull(x['publicDate']))
        if x.get('bidCloseDate'): row.update(closeAt=dm(x['bidCloseDate']), closeFull=dfull(x['bidCloseDate']), closeTime=x['bidCloseDate'][11:16])
        row['lk'] = lk
        if not (o['s1'] or o.get('s2')): row['mr'] = 1
        if has(inv, QL): row['qlda'] = 1
        if o['nh']: row['nhan'] = o['nh']; row['roche'] = 1
        sc = dict(row)
        if det.get('period'): sc['period'] = det['period']
        if e.get('ch5'): sc['ch5'] = e['ch5']
        if o['pub']: start.append(dict(sc, day=T))
        if o['clo']: close.append(dict(sc, day=T))
        goods = b.get('goods') or []
        kq = x.get('publicDateKqlcnt') or ''
        if kq[:10] == T and b:
            rr = dict(sc, day=T, kqAt=dm(kq))
            lw = [l for l in b.get('lots', []) if l['winner']]
            if lw:
                rr['winner'] = '; '.join(dict.fromkeys(w.strip() for l in lw for w in l['winner'].split('; ') if w.strip()))
                rr['price'] = sum(l['price'] for l in lw)
            rr['goods'] = [{k: g[k] for k in ('item', 'model', 'kmh', 'hang', 'xuatxu', 'sl', 'dongia', 'winner')} for g in goods if g['dongia'] > 0][:80]
            results.append(rr)
            aw = {k: rr[k] for k in ('notifyNo', 'loai', 'sanpham', 'name', 'investor', 'ic', 'lk', 'budget', 'winner', 'price', 'nhan', 'roche', 'mr', 'qlda') if k in rr}
            aw.update(date=f"{T[8:10]}/{T[5:7]}", day=T); award.append(aw)
        if o['kq3'] and goods:
            k3 = o['kq']; dt = f"{k3[8:10]}/{k3[5:7]}/{k3[0:4]}"
            for g in goods:
                it = g['item']; t = item_type(it, name)
                txt = ' '.join([it, g['model'], g['kmh'], g['hang']])
                gg = groups_of(txt, it); gn = lib.nhan_batch({'a': txt})['a'] if re.search(r'roche|cobas|elecsys|ventana|lightcycler|magna|avenio|chek|liat|tina', txt, re.I) else []
                if not gg and not gn: continue
                spi = rows_sp([gg], gn)
                if t == 'Thiết bị' and g['dongia'] >= 5e6:
                    equip.append(dict(notifyNo=n, sanpham=spi, model=g['model'], kmh=g['kmh'], hang=g['hang'], xuatxu=g['xuatxu'], sl=g['sl'], dongia=g['dongia'],
                                      thanhtien=round(g['sl'] * g['dongia'], 2), winner=g['winner'], investor=inv, date=dt, lk=lk, item=it, roche=1 if gn else 0))
                elif t in ('Hóa chất', 'Vật tư') and g['dongia'] > 0:
                    supply.append(dict(date=dt, notifyNo=n, lk=lk, loai=t, sanpham=spi, item=it, kmh=g['kmh'], hang=g['hang'], xuatxu=g['xuatxu'], sl=g['sl'],
                                       dongia=g['dongia'], investor=inv, winner=g['winner'], roche=1 if gn else 0))

    # YCBG
    Y = ycbg_collect()
    ynh = lib.nhan_batch({k: v['q'].get('requestQuoteName', '') + '\n' + '\n'.join(v['texts']) for k, v in Y.items()}) if Y else {}
    for no, v in Y.items():
        q = v['q']; pkg = q.get('requestQuoteName') or q.get('bidName') or ''
        inv = q.get('investorName') or ''
        if not has(inv, INVOK) or has(pkg, NOISE) or has(inv, ['thú y', 'chăn nuôi', 'thủy sản', 'nông nghiệp']): continue
        ig = [groups_of(i['name'] + ' ' + i['desc'], i['name']) for i in v['items']]
        nh = ynh.get(no) or []
        if not (any(ig) or nh): continue
        rf = q.get('requestQuoteFile') or {}
        row = {'notifyNo': no, 'day': T, 'loai': lib.loai_of([i['name'] for i in v['items']], pkg) or lib.loai_by_pkg(pkg),
               'sanpham': rows_sp([g for g in ig if g], nh), 'name': pkg.strip(), 'investor': inv.strip(), 'ic': q.get('investorCode') or v['x'].get('investorCode') or '',
               'startAt': dm(q.get('publicDate')), 'publicAt': dfull(q.get('publicDate')), 'closeAt': dm(q.get('receptionDateTo')),
               'closeFull': dfull(q.get('receptionDateTo')), 'closeTime': (q.get('receptionDateTo') or '')[11:16], 'lk': q['id'] + '||YCBG'}
        if isinstance(rf, dict) and rf.get('decisionFileId'): row['ch5'] = {'name': rf.get('decisionFileName'), 'id': rf.get('decisionFileId')}
        if has(inv, QL): row['qlda'] = 1
        if nh: row['nhan'] = nh; row['roche'] = 1
        start.append(row)

    merge(start, close, results, award, equip, supply)
    mothau()
    hd(C, Y)
    report()

# ---------------- 3. gộp ----------------
def ld(f, d):
    try: return json.load(open(os.path.join(DATA, f)))
    except Exception: return d
def sv(f, v):
    p = os.path.join(DATA, f); os.makedirs(os.path.dirname(p), exist_ok=True)
    json.dump(v, open(p, 'w'), ensure_ascii=False)
STATS = {}
def merge(start, close, results, award, equip, supply):
    cut = (NOW - datetime.timedelta(days=365)).strftime('%Y-%m-%d')
    for f, new in (('start', start), ('close', close), ('results', results), ('award', award)):
        old = ld(f + '.json', [])
        oldT = {x['notifyNo']: x for x in old if x.get('day') == T}
        rest = [x for x in old if x.get('day') != T and x.get('day', '9') >= cut]
        m = {}
        for r in new:
            o = oldT.get(r['notifyNo'])
            m[r['notifyNo']] = {**o, **r} if o else r
        for k, o in oldT.items(): m.setdefault(k, o)
        sv(f + '.json', list(m.values()) + rest)
        STATS[f] = len(m); STATS[f + '_roche'] = sum(1 for x in m.values() if x.get('roche'))
    def dmy(s):
        try: return datetime.datetime.strptime(s, '%d/%m/%Y')
        except Exception: return None
    c365 = NOW - datetime.timedelta(days=365)
    for f, new, key in (('equip', equip, lambda x: (x['notifyNo'], x.get('item'), x.get('dongia'))),
                        ('supply', supply, lambda x: (x['notifyNo'], x.get('item'), x.get('dongia'), x.get('kmh'), x.get('winner')))):
        old = ld(f + '.json', []); ok = {key(x) for x in old}
        seen = set(); out = []
        for x in new + old:
            k = key(x)
            if k in seen: continue
            d = dmy(x.get('date', ''))
            if d and d < c365: continue
            seen.add(k); out.append(x)
        out.sort(key=lambda x: dmy(x.get('date', '')) or c365, reverse=True)
        sv(f + '.json', out); STATS[f + '_new'] = len({key(x) for x in new} - ok)
    for f, d in (('match.json', {}), ('detail.json', {})):
        if not os.path.exists(os.path.join(DATA, f)): sv(f, d)

# ---------------- 4. mở thầu ----------------
def mothau():
    close = ld('close.json', []); mo = ld('mothau.json', {})
    lim = (NOW - datetime.timedelta(days=3)).strftime('%Y-%m-%d')
    todo = []
    for x in close:
        if x.get('day', '') < lim or x['notifyNo'] in mo: continue
        bf = x['lk'].split('|')[-1]
        if bf not in ('DTRR', 'DTHC', 'CHCT', 'CGTTRG') or not x.get('closeFull'): continue
        t = datetime.datetime.strptime(x['closeFull'], '%d/%m/%Y %H:%M')
        if NOW - t >= datetime.timedelta(minutes=30): todo.append(x)
    u = NOW.strftime('%Y-%m-%dT%H:%M:%S')
    def fx(x):
        n = x['notifyNo']; id_, _, bf = x['lk'].split('|'); rows = []; at = None
        if bf == 'CGTTRG':
            d = api.post('online-reoffer/detail', {'id': id_}, cache=False) or {}
            at = d.get('reofferCloseDate'); best = {}
            for c in d.get('contractorsResultAll') or []:
                k = (c.get('lotName') or '', c.get('contractorName') or '')
                if k not in best or (c.get('times') or 0) > (best[k].get('times') or 0): best[k] = c
            for (ln, cn), c in best.items():
                rows.append([ln, cn.strip(), '', c.get('reofferPrice') or 0, 0, c.get('reofferPriceFinal') or c.get('reofferPrice') or 0, 0, 0, c.get('times') or 0])
        else:
            L = []
            for pt in (0, 1):
                d = api.post('expose/ldtkqmt/bid-notification-p/submission?token=', {'notifyNo': n, 'notifyId': id_, 'type': 'TBMT', 'packType': pt}, cache=False) or {}
                L = ((d.get('bidSubmissionByContractorViewResponse') or {}).get('bidSubmissionDTOList')) or []
                if L: break
            at = datetime.datetime.strptime(x['closeFull'], '%d/%m/%Y %H:%M').strftime('%Y-%m-%dT%H:%M:%S')
            for s in L:
                cn = (s.get('contractorName') or '').strip(); vn = (s.get('ventureName') or '').strip()
                val = s.get('bidValidityNum') or 0; gu = s.get('bidGuarantee') or 0; got = False
                for lv in s.get('lotNoValueDTOList') or []:
                    for b in lv.get('bidOpenView') or []:
                        got = True
                        rows.append([b.get('lotName') or '', cn, (b.get('ventureName') or vn or '').strip(), b.get('lotPrice') or 0, b.get('discountPercent') or 0, b.get('lotFinalPrice') or b.get('lotPrice') or 0, val, gu, 0])
                if not got:
                    p = s.get('bidPrice') or 0
                    rows.append(['', cn, vn, p, s.get('saleNumber') or 0, s.get('bidFinalPrice') or p, val, gu, 0])
        return x, rows, at
    n_new = 0
    with cf.ThreadPoolExecutor(6) as ex:
        for x, rows, at in ex.map(fx, todo):
            if not rows: continue
            agg = {}
            for r in rows:
                nm = r[2] or r[1]; a = agg.setdefault(nm, [nm, 0.0, 0]); a[1] += float(r[5] or 0); a[2] += 1
            rec = {'n': len({r[1] for r in rows}), 'lo': len({r[0] for r in rows}), 'at': at, 'ds': sorted(agg.values(), key=lambda a: a[1])[:8]}
            mo[x['notifyNo']] = rec; n_new += 1
            ct = ld('ct/' + x['notifyNo'] + '.json', {'no': x['notifyNo']})
            ct['mt'] = {'at': at, 'lo': rec['lo'], 'n': rec['n'], 'u': u, 'ds': rows}
            sv('ct/' + x['notifyNo'] + '.json', ct)
    sv('mothau.json', mo); STATS['mothau_new'] = n_new; STATS['mothau_todo'] = len(todo)

# ---------------- 5. bảng tin theo dõi bệnh viện (data/hd) ----------------
def bk(code, nb=64): return sum(ord(c) for c in code) % nb
def hd(C, Y):
    ev = []
    for n, v in C.items():
        x = v['x']; code = x.get('investorCode') or ''; inv = first(x.get('investorName'))
        if not code or not has(inv, INVOK): continue
        if x.get('bidField') in ('XL', 'TV', 'PTV') or (x.get('investField') or [''])[0] in ('XL', 'TV'): continue
        name = first(x.get('bidName')); form = x.get('bidForm') or ''
        if has(name, ['xây lắp', 'xây dựng', 'cải tạo', 'thi công', 'tư vấn', 'giám sát', 'thiết kế', 'sửa chữa nhà', 'lắp đặt hệ thống điện']): continue
        bud = num(first(x.get('bidPrice')) if isinstance(x.get('bidPrice'), list) else x.get('bidPrice'))
        if d10(x.get('publicDate')) == T:
            ev.append(['tbmt', n, code, name, '', x['publicDate'], x.get('bidCloseDate') or '', form, x['id'], '', bud, '', 0, str(x.get('notifyVersion') or '')])
        if d10(x.get('publicDateKqlcnt')) == T:
            ev.append(['kq', n, code, name, '', x['publicDateKqlcnt'], x.get('bidCloseDate') or '', form, x['id'], x.get('inputResultId') or '',
                       bud, '; '.join(x.get('contractorName') or []) if isinstance(x.get('contractorName'), list) else (x.get('contractorName') or ''),
                       num(first(x.get('bidWinningPrice'))), ''])
        if d10(x.get('bidCloseDate')) == T and form in ('DTRR', 'CHCT', 'CGTTRG', 'DTHC'):
            ev.append(['open', n, code, name, '', x['bidCloseDate'], x['bidCloseDate'], form, x['id'], '', bud, '', 0, ''])
    for no, v in Y.items():
        q = v['q']; code = q.get('investorCode') or v['x'].get('investorCode') or ''
        if not code or not has(q.get('investorName') or '', INVOK): continue
        ev.append(['ycbg', no, code, q.get('bidName') or q.get('requestQuoteName') or '', q.get('requestQuoteName') or '', q.get('publicDate') or '',
                   q.get('receptionDateTo') or '', 'YCBG', q['id'], '', 0, '', 0, ''])
    lim = (NOW - datetime.timedelta(days=21)).strftime('%Y-%m-%d')
    buckets = {}
    for b in range(64):
        buckets[b] = [r for r in ld(f'hd/b/{b:02d}.json', []) if (r[5] or '')[:10] >= lim]
    for r in ev:
        b = bk(r[2]); key = (r[0], r[1], r[13])
        buckets[b] = [z for z in buckets[b] if (z[0], z[1], z[13]) != key] + [r]
    tot = 0
    for b, rs in buckets.items():
        rs.sort(key=lambda r: r[5], reverse=True); sv(f'hd/b/{b:02d}.json', rs); sv(f'hd/t/{b:02d}.json', []); tot += len(rs)
    dv = {r[0]: r for r in ld('hd/donvi.json', [])}
    if not dv and os.path.exists(OLD_HD):
        dv = {r[0]: r for r in json.load(open(OLD_HD))}
    cnt = {}
    lim14 = (NOW - datetime.timedelta(days=14)).strftime('%Y-%m-%d')
    for rs in buckets.values():
        for r in rs:
            if (r[5] or '')[:10] >= lim14: cnt[r[2]] = cnt.get(r[2], 0) + 1
    names = {}
    for n, v in C.items():
        x = v['x']
        if x.get('investorCode'): names[x['investorCode']] = (first(x.get('investorName')), (x.get('locations') or [{}])[0].get('provName', '') if isinstance(x.get('locations'), list) else '')
    for no, v in Y.items():
        q = v['q']; c = q.get('investorCode') or v['x'].get('investorCode')
        if c: names[c] = (q.get('investorName') or '', ((v['x'].get('locations') or [{}])[0] or {}).get('provName', ''))
    for c, (nm, pv) in names.items():
        if not has(nm, INVOK): continue
        old = dv.get(c)
        dv[c] = [c, nm.strip(), pv or (old[2] if old else ''), cnt.get(c, 0)]
    for c, r in dv.items(): r[3] = cnt.get(c, 0)
    out = sorted(dv.values(), key=lambda r: (-r[3], r[1]))
    sv('hd/donvi.json', out)
    sv('hd/meta.json', {'dv': len(out), 'n': tot, 'nb': 64, 'u': NOW.strftime('%Y-%m-%dT%H:%M:%S')})
    STATS['hd_events_today'] = len(ev)

def report():
    old = ld('report.json', [{}])
    prev = (old[0] if old else {}) or {}
    rep = {'date': T, 'asOf': f"khoảng {NOW:%H:%M} giờ Việt Nam ngày {NOW:%d/%m} (dữ liệu đến thời điểm này)",
           'portal': 'muasamcong.mof.gov.vn', 'u': NOW.strftime('%Y-%m-%dT%H:%M:%S'),
           'lastMail': prev.get('lastMail') or (NOW - datetime.timedelta(hours=6)).strftime('%Y-%m-%dT%H:%M:%S')}
    sv('report.json', [rep])
    json.dump(STATS, open('/tmp/roche_stats.json', 'w'), ensure_ascii=False)
    log('STATS', json.dumps(STATS, ensure_ascii=False))

if __name__ == '__main__':
    # kiểm tra kết nối trước
    t = api.post('smart/search?token=', [{"pageSize": 1, "pageNumber": 0, "query": [{"index": "es-contractor-selection", "keyWord": "xét nghiệm", "matchType": "all-1", "matchFields": ["bidName"], "filters": [{"fieldName": "type", "searchType": "in", "fieldValues": ["es-notify-contractor"]}]}]}], cache=False)
    if not t:
        print('LOI: khong goi duoc muasamcong'); sys.exit(2)
    main()
