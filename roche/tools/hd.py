#!/usr/bin/env python3
"""Bảng tin THEO DÕI BỆNH VIỆN cho cả hai web (data/hd của web chung và roche/data/hd).
Tìm mọi hoạt động theo tên đơn vị y tế: báo giá, TBMT, mở thầu, kết quả. Tự thu bù từ lần chạy thành công trước.
Chạy riêng: python3 roche/tools/hd.py [số ngày thu lại]   (run.py cũng gọi sẵn)
t/ = hôm nay + hôm qua, b/ = các ngày trước đó (giữ 21 ngày); web đọc cả hai."""
import os, sys, json, datetime, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import api
from lib import has, num
ROCHE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHUNG = os.path.join(os.path.dirname(ROCHE), 'data', 'hd')
RIENG = os.path.join(ROCHE, 'data', 'hd')
NB, KEEP = 64, 21
KW = ['bệnh viện', 'viện', 'y tế', 'kiểm soát bệnh tật', 'phòng khám', 'pasteur', 'truyền máu', 'chẩn đoán', 'huyết học', 'kiểm nghiệm', 'quân y', 'bệnh xá']
OK = KW + ['sốt rét', 'dinh dưỡng', 'da liễu', 'nội tiết']
YT = [k for k in OK if k != 'viện'] + ['đại học y']
KHONG = ['viện kiểm sát', 'học viện', 'thư viện', 'viện nghiên cứu', 'viện khoa học', 'viện hàn lâm', 'viện quy hoạch', 'thú y']
OPEN = ('DTRR', 'CHCT', 'CGTTRG', 'DTHC', 'CGTT')
XD = ['xây lắp', 'xây dựng', 'cải tạo', 'thi công', 'tư vấn', 'giám sát', 'thiết kế', 'sửa chữa nhà']

def first(v): return (v[0] if v else '') if isinstance(v, list) else (v or '')
def yte(nm): return has(nm, OK) and (has(nm, YT) or not has(nm, KHONG))
def bk(code): return sum(ord(c) for c in code) % NB
def ld(p, d):
    try: return json.load(open(p, encoding='utf8'))
    except Exception: return d
def sv(p, v):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf8') as f: json.dump(v, f, ensure_ascii=False, separators=(',', ':'))

def thu(days):
    """Trả về (sự kiện [(dòng, có phải hàng hóa)], {mã: (tên, tỉnh)}, các (ngày, loại) không có kết quả)"""
    jobs = [(d, kind, df, typ, k) for d in days for kind, df, typ in
            (('tbmt', 'publicDate', 'es-notify-contractor'), ('open', 'bidCloseDate', 'es-notify-contractor'),
             ('kq', 'publicDateKqlcnt', 'es-notify-contractor'), ('ycbg', 'publicDate', 'es-ycbg')) for k in KW]
    def run(j):
        d, kind, df, typ, k = j
        return j, api.search(k, df, d + 'T00:00:00', d + 'T23:59:59', fields=('investorName',), typ=typ)
    ev, names, got = {}, {}, set()
    with cf.ThreadPoolExecutor(6) as ex:
        for (d, kind, df, _, _), res in ex.map(run, jobs):
            for x in res:
                code = x.get('investorCode') or ''; nm = first(x.get('investorName')).strip(); at = x.get(df) or ''
                if not code or at[:10] != d or not yte(nm): continue
                got.add((d, kind))
                loc = x.get('locations'); names[code] = (nm, (loc[0] or {}).get('provName', '') if isinstance(loc, list) and loc else '')
                form = x.get('bidForm') or ''; ten = first(x.get('bidName')); no = x['notifyNo']; ver = str(x.get('notifyVersion') or '')
                hh = 'HH' in (x.get('investField') or []); bud = num(first(x.get('bidPrice'))); close = x.get('bidCloseDate') or ''
                if kind == 'tbmt': r = ['tbmt', no, code, ten, '', at, close, form, x['id'], '', bud, '', 0, ver]
                elif kind == 'open':
                    if form not in OPEN: continue
                    r = ['open', no, code, ten, '', at, at, form, x['id'], '', bud, '', 0, '']
                elif kind == 'kq':
                    w = x.get('contractorName'); w = '; '.join(z for z in w if z) if isinstance(w, list) else (w or '')
                    r = ['kq', no, code, ten, '', at, close, form, x['id'], x.get('inputResultId') or '', bud, w, num(first(x.get('bidWinningPrice'))), '']
                else:
                    r = ['ycbg', no, code, ten, first(x.get('name')), at, close, 'YCBG', x['id'], '', 0, '', 0, '']; hh = True
                k = (kind, no); cu = ev.get(k)
                if cu is None or ver >= cu[2]: ev[k] = (r, hh, ver)
    thieu = [f'{d} {k}' for d in days for k in ('tbmt', 'open', 'kq', 'ycbg') if (d, k) not in got and datetime.date.fromisoformat(d).weekday() < 5]
    return [(r, hh) for r, hh, _ in ev.values()], names, thieu

def ghi(goc, ev, names, now):
    ngay = lambda n: (now - datetime.timedelta(days=n)).strftime('%Y-%m-%d')
    m = {}
    for s in 'bt':
        for b in range(NB):
            for r in ld(f'{goc}/{s}/{b:02d}.json', []):
                if (r[5] or '')[:10] >= ngay(KEEP): m[(r[0], r[1])] = r
    for r in ev: m[(r[0], r[1])] = r
    T, B, cnt = [[] for _ in range(NB)], [[] for _ in range(NB)], {}
    for r in sorted(m.values(), key=lambda r: (r[5], r[1], r[0]), reverse=True):
        (T if r[5][:10] >= ngay(1) else B)[bk(r[2])].append(r)
        if r[5][:10] >= ngay(14): cnt[r[2]] = cnt.get(r[2], 0) + 1
    for b in range(NB): sv(f'{goc}/t/{b:02d}.json', T[b]); sv(f'{goc}/b/{b:02d}.json', B[b])
    dv = {r[0]: r for r in ld(f'{goc}/donvi.json', [])}
    for c, (nm, pv) in names.items(): dv[c] = [c, nm, pv or (dv[c][2] if c in dv else ''), 0]
    for c, r in dv.items(): r[3] = cnt.get(c, 0)
    out = sorted(dv.values(), key=lambda r: (-r[3], r[1], r[0])); sv(f'{goc}/donvi.json', out)
    sv(f'{goc}/meta.json', {'dv': len(out), 'n': len(m), 'nb': NB, 'u': now.strftime('%Y-%m-%dT%H:%M:%S')})
    return len(m)

def main(so_ngay=None):
    now = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=7)).replace(tzinfo=None)
    if so_ngay is None:   # thu lại từ 1 ngày trước lần chạy trước, ít nhất 3 ngày gần nhất
        u = min((ld(f'{g}/meta.json', {}).get('u') or '')[:10] or '2000-01-01' for g in (CHUNG, RIENG))
        so_ngay = (now.date() - datetime.date.fromisoformat(u)).days + 2
    so_ngay = max(3, min(int(so_ngay), KEEP + 1))
    days = [(now - datetime.timedelta(days=i)).strftime('%Y-%m-%d') for i in range(so_ngay)]
    ev, names, thieu = thu(days)
    if not ev: raise RuntimeError('khong lay duoc hoat dong benh vien nao')
    a = ghi(CHUNG, [r for r, _ in ev], names, now)
    b = ghi(RIENG, [r for r, hh in ev if hh and not (r[0] != 'ycbg' and has(r[3], XD))], names, now)
    st = {'hd_ngay_thu': so_ngay, 'hd_su_kien': len(ev), 'hd_hom_nay': sum(1 for r, _ in ev if r[5][:10] == days[0]), 'hd_web_chung': a, 'hd_web_roche': b}
    if thieu: st['hd_thieu'] = thieu
    return st
if __name__ == '__main__':
    print('HD', json.dumps(main(sys.argv[1] if len(sys.argv) > 1 else None), ensure_ascii=False))
