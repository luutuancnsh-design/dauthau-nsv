// Worker cho site Roche: phục vụ file tĩnh + API đăng ký nhận email (lưu trong KV "SUBS").
// Web chung (dauthau-nsv) là trang tĩnh nên gọi nhờ API này qua CORS với site = 'chung'; danh sách lưu riêng (khóa subc:).
// Secret ADMIN_KEY dùng cho task cập nhật đọc danh sách người đăng ký.
const J = (o, s = 200) => new Response(JSON.stringify(o), { status: s, headers: { 'content-type': 'application/json; charset=utf-8', 'cache-control': 'no-store' } });
const CHUNG = 'https://dauthau-nsv.luutuan-cnsh.workers.dev';
const H = (title, msg, home = '/') => new Response(`<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>${title}</title><style>body{font:16px/1.5 system-ui,sans-serif;background:#f3f6fc;color:#0b1d3a;display:grid;place-items:center;min-height:100vh;margin:0;padding:16px}div{background:#fff;border-radius:14px;padding:28px;max-width:460px;box-shadow:0 4px 20px rgba(11,65,205,.1)}h1{font-size:1.2rem;color:#0b41cd;margin:0 0 8px}a{color:#0b41cd}</style></head><body><div><h1>${title}</h1><p>${msg}</p><p><a href="${home}">Về trang theo dõi</a></p></div></body></html>`, { headers: { 'content-type': 'text/html; charset=utf-8' } });
const EMAIL = /^[^\s@<>"']{1,64}@[^\s@<>"']{1,190}\.[a-z]{2,}$/i;
const tok = () => [...crypto.getRandomValues(new Uint8Array(18))].map((b) => b.toString(16).padStart(2, '0')).join('');
const esc = (s) => String(s).replace(/[<>&"']/g, (c) => ({ '<': '&lt;', '>': '&gt;', '&': '&amp;', '"': '&quot;', "'": '&#39;' }[c]));
const key = (e, chung) => (chung ? 'subc:' : 'sub:') + e.toLowerCase();
const ADMIN_HASH = '60e81e20e8db91bf65e66d2f59c7fd756c301d8db7519cfec7511f12cb20c15c';
const sha = async (t) => [...new Uint8Array(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(t)))].map((b) => b.toString(16).padStart(2, '0')).join('');
const isAdmin = async (req, env, url) => { const k = (req.headers.get('x-key') || url.searchParams.get('key') || '').trim(); if (!k) return false; if (env.ADMIN_KEY && k === String(env.ADMIN_KEY).trim()) return true; return (await sha(k)) === ADMIN_HASH; };
const clean = (follows) => (Array.isArray(follows) ? follows : []).slice(0, 200)
  .filter((f) => f && typeof f.code === 'string' && /^[a-z0-9]{4,20}$/i.test(f.code))
  .map((f) => ({ code: f.code, name: String(f.name || '').slice(0, 200) }));

async function api(req, env, url) {
  const KV = env.SUBS;
  if (!KV) return J({ ok: false, error: 'Chức năng email chưa được bật (thiếu KV).' }, 503);
  const p = url.pathname;

  if (p === '/api/subscribe' && req.method === 'POST') {
    let b; try { b = await req.json() } catch (e) { return J({ ok: false, error: 'Dữ liệu không hợp lệ' }, 400) }
    const email = String(b.email || '').trim().toLowerCase();
    if (!EMAIL.test(email)) return J({ ok: false, error: 'Email không hợp lệ' }, 400);
    const ip = req.headers.get('cf-connecting-ip') || 'x';
    const rk = 'rl:' + ip + ':' + new Date().toISOString().slice(0, 13);
    const n = parseInt(await KV.get(rk) || '0', 10);
    if (n >= 15) return J({ ok: false, error: 'Thao tác quá nhiều, thử lại sau.' }, 429);
    await KV.put(rk, String(n + 1), { expirationTtl: 3700 });
    const chung = b.site === 'chung', k = key(email, chung), all = !chung && !!b.all;
    const old = await KV.get(k, 'json');
    const now = new Date().toISOString();
    let rec;
    if (old && b.token && b.token === old.ctoken) {
      rec = { ...old, follows: clean(b.follows), all, updated: now };
    } else if (old) {
      // Thiết bị khác / không có token: cập nhật nhưng phải xác nhận lại qua email
      rec = { ...old, follows: clean(b.follows), all, updated: now, token: tok(), ctoken: tok(), confirmed: false, invited: '' };
    } else {
      const cnt = parseInt(await KV.get('meta:count') || '0', 10);
      if (cnt >= 1000) return J({ ok: false, error: 'Đã đủ số người đăng ký.' }, 403);
      await KV.put('meta:count', String(cnt + 1));
      rec = { email, site: chung ? 'chung' : 'roche', follows: clean(b.follows), all, token: tok(), ctoken: tok(), confirmed: false, invited: '', created: now, updated: now };
    }
    await KV.put(k, JSON.stringify(rec));
    return J({ ok: true, token: rec.ctoken, status: rec.confirmed ? 'active' : 'pending' });
  }

  if (p === '/api/status' && req.method === 'POST') {
    let b; try { b = await req.json() } catch (e) { return J({ ok: false }, 400) }
    const rec = await KV.get(key(String(b.email || ''), b.site === 'chung'), 'json');
    if (!rec || rec.ctoken !== b.token) return J({ ok: true, status: 'none' });
    return J({ ok: true, status: rec.confirmed ? 'active' : 'pending', follows: rec.follows.length, all: rec.all });
  }

  if (p === '/api/confirm') {
    const e = url.searchParams.get('e') || '', t = url.searchParams.get('t') || '', chung = url.searchParams.get('s') === 'chung', home = chung ? CHUNG + '/#theodoi' : '/';
    const rec = await KV.get(key(e, chung), 'json');
    if (!rec || rec.token !== t) return H('Liên kết không hợp lệ', 'Liên kết đã hết hạn hoặc không đúng. Hãy đăng ký lại trên trang.', home);
    rec.confirmed = true; rec.updated = new Date().toISOString();
    await KV.put(key(e, chung), JSON.stringify(rec));
    return H('Đã xác nhận', `Email <b>${esc(rec.email)}</b> sẽ nhận thông báo khi có báo giá, TBMT hoặc kết quả mới của ${rec.follows.length} đơn vị đang theo dõi${rec.all ? ' và mọi gói liên quan Roche' : ''}.<br><br>Mở trang theo dõi rồi đăng ký lại bằng email này nếu muốn đồng bộ danh sách trên thiết bị đó.`, home);
  }

  if (p === '/api/unsubscribe') {
    const e = url.searchParams.get('e') || '', t = url.searchParams.get('t') || '', chung = url.searchParams.get('s') === 'chung', home = chung ? CHUNG + '/#theodoi' : '/';
    const rec = await KV.get(key(e, chung), 'json');
    if (!rec || rec.token !== t) return H('Liên kết không hợp lệ', 'Không tìm thấy đăng ký tương ứng.', home);
    await KV.delete(key(e, chung));
    const cnt = parseInt(await KV.get('meta:count') || '1', 10); await KV.put('meta:count', String(Math.max(0, cnt - 1)));
    return H('Đã hủy đăng ký', `Email <b>${esc(rec.email)}</b> sẽ không nhận thông báo nữa.`, home);
  }

  // ----- dành cho task cập nhật -----
  if (p === '/api/admin/subs') {
    if (!(await isAdmin(req, env, url))) return J({ ok: false }, 403);
    const all = async (prefix) => {
      const out = []; let cursor;
      do {
        const l = await KV.list({ prefix, cursor });
        for (const k of l.keys) { const r = await KV.get(k.name, 'json'); if (r) out.push(r) }
        cursor = l.list_complete ? null : l.cursor;
      } while (cursor);
      return out;
    };
    return J({ ok: true, subs: await all('sub:'), chung: await all('subc:') });
  }
  if (p === '/api/admin/mark' && req.method === 'POST') {
    if (!(await isAdmin(req, env, url))) return J({ ok: false }, 403);
    const b = await req.json().catch(() => ({}));
    const rec = await KV.get(key(String(b.email || ''), b.site === 'chung'), 'json');
    if (!rec) return J({ ok: false, error: 'not found' }, 404);
    if (b.invited) rec.invited = String(b.invited);
    if (b.lastSent) rec.lastSent = String(b.lastSent);
    await KV.put(key(rec.email, b.site === 'chung'), JSON.stringify(rec));
    return J({ ok: true });
  }
  return J({ ok: false, error: 'not found' }, 404);
}

export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (url.pathname.startsWith('/api/')) {
      const cors = req.headers.get('origin') === CHUNG && ['/api/subscribe', '/api/status'].includes(url.pathname);
      const ch = { 'access-control-allow-origin': CHUNG, 'access-control-allow-methods': 'POST', 'access-control-allow-headers': 'content-type', 'access-control-max-age': '86400', vary: 'origin' };
      if (cors && req.method === 'OPTIONS') return new Response(null, { status: 204, headers: ch });
      let res; try { res = await api(req, env, url) } catch (e) { res = J({ ok: false, error: 'Lỗi máy chủ' }, 500) }
      if (cors) for (const h in ch) res.headers.set(h, ch[h]);
      return res;
    }
    return env.ASSETS.fetch(req);
  }
};
