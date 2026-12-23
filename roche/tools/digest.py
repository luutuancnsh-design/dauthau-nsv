#!/usr/bin/env python3
"""Soạn email cho người đăng ký site Roche.
Dùng: python3 roche/tools/digest.py subs.json out.json
 - subs.json: kết quả GET /api/admin/subs (dạng {"ok":true,"subs":[...]})
 - out.json : danh sách email cần gửi [{to, subject, html, text, kind, email}]
Sau khi chạy, report.json được đặt lastMail = thời điểm dữ liệu hiện tại (u)."""
import os, sys, json, html
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.path.dirname(HERE), 'data')
SITE = os.environ.get('ROCHE_SITE', 'https://dauthau-roche.luutuan-cnsh.workers.dev')
KIND = {'ycbg': 'Yêu cầu báo giá', 'tbmt': 'Đăng TBMT/HSMT', 'open': 'Đóng/mở thầu', 'kq': 'Kết quả LCNT'}
def ld(f, d):
    try: return json.load(open(os.path.join(DATA, f)))
    except Exception: return d
def fmt(v):
    try: v = float(v)
    except Exception: return ''
    if not v: return ''
    return f"{v/1e9:.2f} tỷ".replace('.', ',') if v >= 1e9 else f"{v/1e6:.1f} tr".replace('.', ',')
def msc(no, ev_id='', form=''):
    if no.startswith('RQ'): return f"https://muasamcong.mof.gov.vn/web/guest/contractor-selection?p_p_id=egpportalcontractorselectionv2_WAR_egpportalcontractorselectionv2&p_p_lifecycle=0&p_p_state=normal&p_p_mode=view&_egpportalcontractorselectionv2_WAR_egpportalcontractorselectionv2_render=detail-request-quote&id={ev_id}"
    return 'https://muasamcong.mof.gov.vn/web/guest/contractor-selection?render=index'
def main():
    subs = json.load(open(sys.argv[1])); subs = subs.get('subs', subs) if isinstance(subs, dict) else subs
    rep = ld('report.json', [{}]); rep0 = rep[0] if rep else {}
    last = rep0.get('lastMail') or ''; now = rep0.get('u') or ''
    # sự kiện theo đơn vị
    ev = {}
    for b in range(64):
        for r in ld(f'hd/t/{b:02d}.json', []) + ld(f'hd/b/{b:02d}.json', []):
            if last < (r[5] or '')[:19] <= (now or '9999'):
                ev.setdefault(r[2], []).append(r)
    # gói Roche mới (cho người chọn "mọi gói liên quan Roche")
    T = rep0.get('date', '')
    roche = []
    for f, lab in (('start', 'Mời thầu/báo giá mới'), ('results', 'Kết quả mới')):
        for x in ld(f + '.json', []):
            if x.get('day') != T: continue
            ts = x.get('publicAt') if f == 'start' else x.get('kqAt')
            roche.append((lab, x))
    out = []
    for s in subs:
        em = s.get('email'); tok = s.get('token')
        if not em or not tok: continue
        unsub = f"{SITE}/api/unsubscribe?e={html.escape(em)}&t={tok}"
        if not s.get('confirmed'):
            if s.get('invited'): continue
            link = f"{SITE}/api/confirm?e={em}&t={tok}"
            body = (f"<p>Xin chào,</p><p>Email <b>{html.escape(em)}</b> vừa được đăng ký nhận thông báo đấu thầu trên trang "
                    f"<a href='{SITE}'>Theo dõi đấu thầu Roche</a> (công cụ nội bộ, không phải website chính thức của Roche).</p>"
                    f"<p><a href='{link}' style='background:#0b41cd;color:#fff;padding:10px 18px;border-radius:8px;text-decoration:none;font-weight:600'>Xác nhận nhận email</a></p>"
                    f"<p style='color:#666;font-size:13px'>Nếu không phải anh/chị đăng ký, hãy bỏ qua email này.</p>")
            out.append({'kind': 'confirm', 'email': em, 'to': em, 'subject': 'Xác nhận nhận thông báo đấu thầu (Roche)', 'html': body,
                        'text': f"Bấm để xác nhận: {link}"})
            continue
        codes = {f['code']: f.get('name', '') for f in s.get('follows') or []}
        items = []
        for c, nm in codes.items():
            for r in sorted(ev.get(c, []), key=lambda r: r[5]):
                items.append((KIND.get(r[0], r[0]), nm or c, r))
        rows = []
        for k, nm, r in items[:60]:
            extra = []
            if r[0] in ('ycbg', 'tbmt') and r[6]: extra.append(('Hạn: ' if r[0] == 'ycbg' else 'Đóng thầu: ') + r[6][11:16] + ' ' + r[6][8:10] + '/' + r[6][5:7])
            if r[10] and r[0] != 'kq': extra.append('Giá gói ' + fmt(r[10]))
            if r[0] == 'kq' and r[11]: extra.append('Trúng: ' + r[11][:120] + ((' · ' + fmt(r[12])) if r[12] else ''))
            title = r[4] if r[0] == 'ycbg' and r[4] else r[3]
            rows.append(f"<tr><td style='padding:6px 8px;border-bottom:1px solid #eee;white-space:nowrap;color:#0b41cd;font-weight:600'>{html.escape(k)}</td>"
                        f"<td style='padding:6px 8px;border-bottom:1px solid #eee'><b>{html.escape(nm)}</b><br>{html.escape(title)}<br>"
                        f"<span style='color:#666;font-size:12px'>{html.escape(r[1])} · {html.escape(' · '.join(extra))}</span></td></tr>")
        rrows = []
        if s.get('all'):
            for lab, x in roche[:60]:
                tag = ' <b style="color:#0b41cd">[Roche]</b>' if x.get('roche') else ''
                info = [x['notifyNo'], x.get('sanpham', '')]
                if x.get('budget'): info.append('Giá gói ' + fmt(x['budget']))
                if x.get('winner'): info.append('Trúng: ' + x['winner'][:100])
                if x.get('closeAt'): info.append('Đóng: ' + x['closeAt'])
                rrows.append(f"<tr><td style='padding:6px 8px;border-bottom:1px solid #eee;white-space:nowrap;color:#0b41cd;font-weight:600'>{lab}</td>"
                             f"<td style='padding:6px 8px;border-bottom:1px solid #eee'><b>{html.escape(x.get('investor',''))}</b>{tag}<br>{html.escape(x['name'])}<br>"
                             f"<span style='color:#666;font-size:12px'>{html.escape(' · '.join(i for i in info if i))}</span></td></tr>")
        if not rows and not rrows: continue
        parts = [f"<p>Cập nhật {html.escape(rep0.get('asOf',''))}.</p>"]
        if rows: parts.append("<h3 style='color:#0b41cd;margin:16px 0 6px'>Đơn vị anh/chị theo dõi</h3><table style='border-collapse:collapse;width:100%;font-size:14px'>" + ''.join(rows) + "</table>")
        if rrows: parts.append("<h3 style='color:#0b41cd;margin:16px 0 6px'>Gói liên quan Roche hôm nay</h3><table style='border-collapse:collapse;width:100%;font-size:14px'>" + ''.join(rrows) + "</table>")
        parts.append(f"<p><a href='{SITE}'>Mở trang theo dõi</a></p><p style='color:#888;font-size:12px'>Công cụ theo dõi nội bộ, không phải website chính thức của Roche. "
                     f"<a href='{unsub}'>Hủy nhận email</a></p>")
        n = len(rows) + len(rrows)
        out.append({'kind': 'digest', 'email': em, 'to': em, 'subject': f"[Thầu Roche] {n} cập nhật mới – {now[11:16]} {now[8:10]}/{now[5:7]}",
                    'html': ''.join(parts), 'text': f"{n} cập nhật mới, xem {SITE}"})
    json.dump(out, open(sys.argv[2], 'w'), ensure_ascii=False)
    if now:
        rep0['lastMail'] = now; json.dump([rep0], open(os.path.join(DATA, 'report.json'), 'w'), ensure_ascii=False)
    print(json.dumps({'confirm': sum(1 for m in out if m['kind'] == 'confirm'), 'digest': sum(1 for m in out if m['kind'] == 'digest')}))
if __name__ == '__main__':
    main()
