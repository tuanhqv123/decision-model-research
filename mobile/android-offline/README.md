# DMA-2B chạy offline trên Android

DMA-2B chạy **bên trong máy Android** bằng llama.cpp (CPU), đã tắt mạng, không dùng LLM nào khác.

## Input giữ nguyên như lúc train
- Ảnh màn hình 720 px (bicubic, JPEG q90), toàn bộ element mà contract v4 giữ lại, toàn bộ app, lịch sử, mọi câu hỏi.
- Khác duy nhất: llama.cpp không hỗ trợ câu hỏi dạng `text`. "Gõ chữ gì" được hỏi thành chọn 1 trong các đoạn nằm trong
  dấu ngoặc kép của mục tiêu; nếu chỉ có 1 đoạn thì dùng luôn. Vì vậy **chữ cần gõ phải để trong ngoặc kép**.
- Mục tiêu được đưa vào cả ô `Goal` và ô `Step instruction`. Thiếu ô thứ hai, model hay không biết lúc nào đã xong.
- llama.cpp giới hạn 255 lựa chọn mỗi câu hỏi, nên tối đa 255 app.

## Chạy
File model (1,2 GB) không nằm trong git vì quá lớn: tạo lại theo mục "Tạo lại file model" rồi đặt vào `models/`.

Cần: máy tính có `adb`, Python 3.12; điện thoại arm64 bật USB debugging, trống khoảng 2 GB bộ nhớ và **khoảng 3 GB RAM**
(đo được: llama-server chiếm 2,9–3,2 GB). Máy 4 GB RAM như Tab A9 nhiều khả năng không đủ với cấu hình này.

```bash
adb devices                                   # lấy SERIAL
./setup_phone.sh SERIAL                       # chép engine + model vào máy (1 lần)
./phone_server.sh SERIAL 4                    # bật model trong máy, 4 luồng CPU
PY=../../integrations/mobile-use/.venv/bin/python
(cd ../../integrations/mobile-use && .venv/bin/python -m mobile_use.agents.dma.make_app_list --serial SERIAL --out ../../mobile/android-offline/apps.json)
$PY record.py --serial SERIAL alarm           # chạy + quay màn hình -> runs/phone/alarm
$PY make_video.py runs/phone/alarm videos/alarm.mp4 --speed 8
```
**Cẩn thận:** `tasks.py` có bước chuẩn bị **xóa danh bạ, tin nhắn, dữ liệu Đồng hồ** của máy. Chỉ chạy các task đó trên máy ảo/máy test.

Gọi model trong code của bạn (thay cho API server cũ):
```python
from dma_local import LocalDMA
from mobile_use.agents.dma.executor import Executor
dma = LocalDMA("http://127.0.0.1:9971", app_names)
executor = Executor("http://127.0.0.1:9971", post=dma)   # cùng định dạng trả về với serving/d1_api.py
```

## Tạo lại file model
```bash
python convert_hf_to_gguf.py DMA-2B --outtype bf16 --outfile dma-bf16.gguf
python convert_hf_to_gguf.py DMA-2B --mmproj --outtype q8_0 --outfile mmproj-dma-q8_0.gguf
llama-quantize dma-bf16.gguf dma-q4_0.gguf Q4_0
```
Engine trên máy: llama.cpp `b13665`. Khi chạy: `-c 8192 -b 8192 -ub 6144` (cả input phải nằm trong một `-ub`).

## File
`dma_local.py` input/giải mã · `record.py` chạy + quay · `tasks.py` task + cách kiểm tra · `make_video.py` dựng video ·
`run_solo.py`, `run_agent.py` bản thử nghiệm (run_agent dùng LFM3-1.7B lập kế hoạch: **chưa chạy được**, model nhỏ trả lời sai định dạng).

## Kết quả
Video: `videos/` (gộp: `videos/DMA-2B_offline_all_tasks.mp4`). Số liệu từng bước: `runs/phone/*/trace.json`.

(mỗi task quay 1 lượt cuối, máy ảo Android 13, chip Mac M2)
| Mục tiêu | Kết quả | Bước | Thời gian thật | TB mỗi bước |
|---|---|---|---|---|
| In the Clock app, set an alarm for 6:30 AM. | Đạt | 8 | 3:45 | 26 s |
| Add a new contact with first name "Mom" and phone number "0912345678", then save it. | Đạt | 9 | 6:58 | 43 s |
| In Messages, start a chat with "0912345678", type the message "I will be home at 8 pm", then tap the send button. | Đạt | 6 | 3:46 | 34 s |
| Turn off location in Settings. | Đạt | 6 | 3:42 | 34 s |
| Turn on Battery Saver in Settings. | Đạt | 5 | 3:34 | 40 s |
| Make the font size larger in Settings. | Đạt | 6 | 4:07 | 38 s |

40 quyết định: trung vị 33 s, từ 20 đến 72 s. Đây KHÔNG phải tốc độ trên điện thoại thật; Mac lúc đo đang thiếu RAM.

Cần biết khi đọc bảng này:
- 6 task, mỗi task 1 lượt: chứng minh chạy được, chưa phải tỉ lệ thành công.
- Danh bạ và tin nhắn: với câu lệnh đầu tiên, model điền xong rồi báo "xong" mà quên bấm Save/Send. Câu lệnh sau đó được
  viết rõ hơn ("then save it", "then tap the send button") thì đạt.
- Tiết kiệm pin: các lượt trước trượt do cách giả lập pin/reset trạng thái sai (log Android: "already MANUAL_ON"), đã sửa ở setup.
- Model chạy trong máy Android. Máy tính chỉ chuyển ảnh màn hình/element sang model và gửi thao tác chạm qua adb; chưa phải app độc lập.
- Tin nhắn "gửi" qua SIM giả lập của máy ảo.
