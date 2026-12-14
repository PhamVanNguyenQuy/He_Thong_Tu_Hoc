# Hệ Thống Tự Học 2.190 Ngày — Bộ File Tải Lên GitHub Pages (v15.1)

Phiên bản v15.1 tích hợp: Chuyển đổi tức thì Giản thể ↔ Phồn thể trên dữ liệu bài học gốc, giao diện 3 ngôn ngữ (Tiếng Việt / English / 中文), Học Ngược (Trung → Việt), Flashcard FSRS, Từ Điển, Tập Viết Chữ Hán, Pinyin/Chú Âm, Shadowing, Thi Thử TOCFL/HSK và Chế độ Sáng/Tối.

## 5 Bước Cài Đặt Cho Tài Khoản Mới
1. Triển khai `Code.gs` (v15.1) dạng Web App trên tài khoản Google mới → dán URL vào dòng `APPS_SCRIPT_URL` trong `index.html`.
2. Điền Channel ID YouTube mới vào `data/channel_config.json`.
3. Tải toàn bộ thư mục này (gồm cả `.github/` và `.nojekyll`) lên kho GitHub mới (Public).
4. Bật **Settings → Pages → Branch: `main` / `(root)` → Save**.
5. Dán link GitHub Pages vào ô `WEBAPP_URL` trong sheet `Thong_Tin_Co_Dinh` → chạy nút **Áp Dụng Tên & Màu Chủ Đạo (v15.1)** & bật tab **Actions** trên GitHub.
