# Theo dõi đấu thầu Roche

Công cụ theo dõi nội bộ (không phải website chính thức của Roche). Lọc gói thầu trên muasamcong liên quan miễn dịch, sinh học phân tử, giải phẫu bệnh, sản phẩm Roche (cobas, Elecsys, Ventana, Combur, ECLIA…) và thuốc ung thư / thuốc đích / thuốc sinh học (Herceptin, Avastin, MabThera, Tecentriq…).

- Website: Cloudflare Worker `dauthau-roche`, thư mục gốc `roche/` (worker.js + file tĩnh).
- Dữ liệu: `roche/data/`, cập nhật bởi `python3 roche/tools/run.py` (chạy từ gốc repo).
- Theo dõi bệnh viện: `roche/tools/hd.py` thu hoạt động của mọi đơn vị y tế cho cả web chung (`data/hd`) và web Roche (`roche/data/hd`), tự thu bù ngày sót; `run.py` gọi sẵn.
- Email: người xem đăng ký trên tab Theo dõi; lưu trong KV `SUBS`; task cập nhật gửi email tóm tắt bằng `roche/tools/digest.py`.
