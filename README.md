# VideoForge Studio Hybrid

Ứng dụng web tĩnh (deploy miễn phí trên **GitHub Pages**) để dựng storyboard, căn thời lượng theo file thoại tiếng Việt có sẵn, kết hợp AI tạo ảnh/ảnh có sẵn, xuất `project.json` và render **MP4 H.264 + AAC** chuẩn bằng FFmpeg.

## 1. Đưa lên GitHub Pages
1. Tạo repository mới trên GitHub và đẩy toàn bộ thư mục này lên.
2. Vào **Settings → Pages**, chọn **Deploy from a branch** → nhánh `main`, thư mục `/ (root)`.

## 2. Render MP4 H.264 tại máy (khuyến nghị)
1. Đặt ảnh vào thư mục `assets/` (khớp `image_path` trong `project.json`), đặt file thoại tiếng Việt vào `assets/` nếu có.
2. Chạy:
   ```bash
   python render_mp4.py project.json output_h264.mp4
   ```

## 3. Render qua GitHub Actions (tùy chọn)
- Vào tab **Actions → Render MP4 H.264 → Run workflow**, nhập đường dẫn file JSON và tải artifact `output_h264.mp4`.
