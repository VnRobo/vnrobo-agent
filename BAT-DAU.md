# Gửi heartbeat đầu tiên tới Fleet Monitor

[Xem các đợt pin yếu từ CSV chỉ với Python, không cần cài SDK](TRIAL.md#offline-csv)

Heartbeat là tín hiệu cho biết robot đang hoạt động. Bạn có thể gửi một tín hiệu từ máy tính trước khi cài agent lên robot.

**Chưa có máy Linux?** [Thử gửi hai tín hiệu trong Colab](https://colab.research.google.com/github/VnRobo/vnrobo-colab-labs/blob/main/fleet_trial.ipynb) bằng CPU, không cần robot. Không nhập token vào notebook. Khi muốn kết nối Fleet, thử gửi một lần bằng Python trên máy của bạn.

- **Dùng ROS 2 Humble?** [Chạy sáu kiểm thử trên máy và kết nối robot thử nghiệm](TRIAL.md#ros-2-humble).
- **Vừa hoàn thành [bài thử Python](TRIAL.md#python)?** Ở lại thư mục vừa dùng. Chạy `.venv-vnrobo/bin/vnrobo-agent --version`. Nếu thấy `vnrobo-agent 0.1.2`, chuyển tới bước 2.
- **Chưa có tài khoản?** [Thử trên máy](TRIAL.md#python) với hai số đo pin giả lập. Bài thử này không ghi dữ liệu lên Fleet.
- **Bắt đầu từ đầu?** Làm lần lượt ba bước dưới đây.

## Gửi một lần bằng Python trên Windows, macOS hoặc Linux

Dùng Python 3.8 trở lên để xem thử trên máy. Không cần cài agent, đăng ký hay có robot.

[Tải first_ping.py](https://app.vnrobo.com/downloads/first_ping-1.py) từ Fleet vào thư mục trống. Mở terminal tại đó. Kiểm tra tên tệp là `first_ping.py`, kể cả phần mở rộng. Bản tải có thêm giấy phép MIT ở cuối nên mã SHA-256 khác tệp nguồn trong kho này.

**1. Kiểm tra tệp trước khi chạy.** Chọn lệnh theo hệ điều hành. Lệnh chỉ đọc tệp để đối chiếu SHA-256. Chỉ tiếp tục khi thấy `OK`. Nếu thấy `STOP` hoặc lỗi, kiểm tra lại thư mục và tải lại từ liên kết trên.

Windows PowerShell

```powershell
py -3 -I -S -c "import hashlib,sys; h=hashlib.sha256(open('first_ping.py','rb').read(65537)).hexdigest(); sys.exit('STOP') if h!='594c62c1520bb63d4b771a233391b1603133d395af8e652bd81aa6e02fa8ceff' else print('OK')"
```

macOS / Linux

```sh
python3 -I -S -c "import hashlib,sys; h=hashlib.sha256(open('first_ping.py','rb').read(65537)).hexdigest(); sys.exit('STOP') if h!='594c62c1520bb63d4b771a233391b1603133d395af8e652bd81aa6e02fa8ceff' else print('OK')"
```

**2. Xem thử ngoại tuyến.**

| Terminal | Lệnh |
| --- | --- |
| Windows PowerShell | `py -3 -I first_ping.py --vi --preview 10` |
| macOS / Linux | `python3 -I first_ping.py --vi --preview 10` |

**Mức 10% có khẩn cấp không?** Lệnh trên chỉ in dữ liệu mẫu và mức cảnh báo nếu Fleet vừa nhận tín hiệu. Bạn sẽ thấy **cảnh báo** ở 10%. Thử thay `10` bằng `9` (khẩn cấp) rồi `20` (bình thường). Máy không hỏi token hay gửi dữ liệu. Nếu phiên bản cũ chưa có `--preview` hoặc `--age-minutes`, tải lại tệp từ liên kết trên và kiểm tra SHA-256.

**Xem cùng mức pin trên Fleet.** Khi có mạng, mở liên kết **Xem mô phỏng** mà lệnh vừa in. Ở mức 10% và 0 phút, thử giảm pin xuống 9%. Bản mẫu không yêu cầu tài khoản và không thay đổi robot nào. Chỉ chọn **Thiết lập robot thử** khi bạn muốn đăng nhập để kết nối thiết bị.

**Nếu robot ngừng gửi tín hiệu thì sao?** Giữ pin ở 9%. Chạy `python3 -I first_ping.py --vi --preview 9 --age-minutes 5` rồi đổi số cuối thành `6`. Trên Windows, thay `python3` bằng `py -3`. So sánh [phút thứ 5](https://app.vnrobo.com/#fleet-sample/9/5) với [phút thứ 6](https://app.vnrobo.com/#fleet-sample/9/6). Cảnh báo pin khẩn cấp chuyển thành cảnh báo mất tín hiệu. Lúc này 9% là số đo cuối cùng. Chỉ dùng số phút nguyên từ 0 đến 10 với `--preview`. Lệnh chạy ngoại tuyến. Mở liên kết nếu muốn xem cùng tình huống trên web.

**Gửi một lần tới Fleet.** [Tạo robot thử riêng](https://app.vnrobo.com/onboarding/robot) trong đúng workspace. Chép URL trang thiết lập hoặc ID robot. Quản trị viên tạo **Device Token** trong phần quyền truy cập thiết bị. Lưu token khi nó hiện lần đầu. Chạy `py -3 -I first_ping.py --vi` trên Windows hoặc `python3 -I first_ping.py --vi` trên macOS và Linux. Lệnh này thay thế dữ liệu hiện tại, kể cả mức pin và tọa độ.

**Muốn xem mức pin trên Fleet?** Thêm `--battery` vào lệnh gửi ở trên. Chạy `py -3 -I first_ping.py --vi --battery` trên Windows hoặc `python3 -I first_ping.py --vi --battery` trên macOS và Linux. Sau ID robot, nhập một số nguyên từ 0 đến 100, chẳng hạn `73`. Trước khi gõ `YES`, kiểm tra mức dự kiến khi Fleet vừa nhận tín hiệu. Ví dụ, 9% là khẩn cấp, 10% là cảnh báo và 20% là bình thường. Gửi thử sẽ xóa vị trí hiện tại và thay thế mức pin. Nhập nội dung khác để hủy trước khi nhập token. Mở liên kết chương trình in ra và tìm mức pin 73% trên robot thử. Lệnh mặc định sẽ xóa mức pin hiện tại.

Fleet lưu nhãn `{"source":"first_ping.py"}` cùng mỗi heartbeat từ bài thử này để báo cáo có thể tách riêng các lượt thử.

Nhập ID hoặc URL robot, kiểm tra số rồi gõ `YES`. Tín hiệu sẽ ghi đè dữ liệu hiện tại của robot, vì vậy chỉ dùng robot thử. Dán token khi chương trình hỏi trong terminal riêng của bạn. Ký tự sẽ không hiện. Không nhập token vào lệnh, Colab hay tin nhắn. Mở liên kết chương trình in ra để kiểm tra thời gian heartbeat. Nếu mất phản hồi hoặc bạn nhấn Ctrl+C khi chờ, lệnh sẽ in ID robot và giờ UTC trên máy của bạn. Tải lại lịch sử heartbeat của robot, xem các dòng gần thời điểm đó và đối chiếu số đo thử trước khi gửi lại. Chỉ trùng giờ chưa đủ để xác nhận. Lệnh không tự gửi lại. Muốn gửi định kỳ trên Linux, tiếp tục với bước 1.

## 1. Cài agent trên máy Linux

Dùng Bash trong một thư mục trống bên ngoài kho mã nguồn. Máy cần Python 3, venv, curl và sha256sum. Dùng gói từ Fleet bên dưới vì bản 0.1.0 trên PyPI dùng cơ chế xác thực cũ.

```bash
(
  set -e
  file=vnrobo_agent-0.1.2-py3-none-any.whl
  curl --fail --silent --show-error "https://app.vnrobo.com/downloads/$file" -o "$file"
  printf '%s  %s\n' 9ece2286c500f144629ccb0f6949b297e2b3ae65d7c7bbe21af5a8177d459ca4 "$file" | sha256sum -c -
  python3 -m venv .venv-vnrobo
  .venv-vnrobo/bin/python -m pip install "./$file"
  .venv-vnrobo/bin/vnrobo-agent --version
)
```

Chỉ tiếp tục khi mã SHA-256 khớp và dòng cuối là `vnrobo-agent 0.1.2`. Nếu sai, dừng lại và đối chiếu với gói trên [trang thiết lập robot](https://app.vnrobo.com/onboarding/robot).

## 2. Tạo robot thử nghiệm và lấy token

1. Đăng nhập để [thêm robot thử nghiệm](https://app.vnrobo.com/onboarding/robot). Kiểm tra tên workspace. Nếu cần, chọn **Chọn workspace khác** trước khi nhấn **Tiếp tục**. Dùng robot riêng vì lệnh thử ghi trạng thái online và có thể thay thế số đo hiện tại.
2. Sau khi tạo, giữ trang **Tích hợp API** mở. Địa chỉ sẽ kết thúc bằng `/onboarding/robot?robot=42` nếu ID là 42. Nếu đã đóng trang, mở đúng robot từ [danh sách robot](https://app.vnrobo.com/dashboard/robots). Địa chỉ chi tiết kết thúc bằng `/dashboard/robots/42`. Dùng ID thật của bạn.
3. Tại **Quyền truy cập thiết bị**, quản trị viên workspace chọn **Tạo token thiết bị**. Lưu token an toàn ngay khi nó xuất hiện vì chỉ xem được một lần. Nếu đã có token, dùng bản đã lưu. Thay token sẽ vô hiệu hóa token cũ ngay.

## 3. Gửi một tín hiệu và kiểm tra

Trong thư mục đã cài agent, chạy cả khối lệnh. Ở lời nhắc đầu tiên, nhập ID dạng số hoặc dán toàn bộ URL trang thiết lập hay chi tiết robot từ thanh địa chỉ. Lệnh chỉ lấy ID trên máy. Khi thấy lời nhắc thứ hai, dán token rồi nhấn Enter. Màn hình sẽ không hiện token. Không đưa token vào URL, dòng lệnh hoặc nội dung hỗ trợ. Khi Fleet xác nhận, nhấn Enter để kết thúc, gõ `sample` để ghi mức pin giả lập hoặc `start` để tiếp tục gửi mỗi phút.

```bash
(
  set +x
  set +a
  unset VNROBO_DEVICE_TOKEN VNROBO_ORG_ID VNROBO_ROBOT_ID
  agent=.venv-vnrobo/bin/vnrobo-agent
  [[ $("$agent" --version) == 'vnrobo-agent 0.1.2' ]] || { echo 'Kiểm tra lại bước 1.' >&2; exit 1; }
  read -rp 'ID robot hoặc URL: ' robot_id || exit 1
  if [[ $robot_id =~ ^https://app[.]vnrobo[.]com/(en/)?(onboarding/robot[?]robot=|dashboard/robots/)([0-9]+)$ ]]; then
    robot_id=${BASH_REMATCH[3]}
  fi
  if ! [[ $robot_id =~ ^[1-9][0-9]{0,9}$ ]] || (( robot_id > 2147483647 )); then
    echo 'Kiểm tra lại ID ở bước 2.' >&2
    exit 2
  fi
  read -rsp 'Token thiết bị: ' VNROBO_DEVICE_TOKEN || exit 1
  printf '\n'
  [[ -n $VNROBO_DEVICE_TOKEN ]] || { echo 'Chưa nhập token.' >&2; exit 1; }
  VNROBO_DEVICE_TOKEN="$VNROBO_DEVICE_TOKEN" "$agent" ping --robot-id="$robot_id" || exit 1
  printf 'Mở robot · https://app.vnrobo.com/dashboard/robots/%s\n' "$robot_id" >&2
  [[ -t 0 && -t 2 ]] || exit 0
  IFS= read -r -t 30 -p 'Trong 30 giây: Enter để dừng, sample để ghi pin giả lập 75% lên Fleet, start để gửi mỗi phút: ' choice || { printf '\n' >&2; exit 0; }
  if [[ $choice == sample ]]; then
    export VNROBO_DEVICE_TOKEN VNROBO_ROBOT_ID="$robot_id"
    exec .venv-vnrobo/bin/python -I -c '
from vnrobo_agent import VnRoboAgent
agent = VnRoboAgent()
if not agent.send_heartbeat(battery=75):
    raise SystemExit("Chưa xác nhận mức pin. Kiểm tra Fleet trước khi thử lại.")
print("Fleet đã xác nhận mức pin giả lập 75% cho robot", agent.robot_id)
'
  fi
  [ "$choice" = start ] || exit 0
  printf '%s\n' 'Tín hiệu tiếp theo sau 60 giây. Nhấn Ctrl+C để dừng.' >&2
  sleep 60 || exit 1
  export VNROBO_DEVICE_TOKEN
  exec "$agent" start --robot-id="$robot_id" --interval=60
)
```

Với ID 42, kết quả thành công là `Heartbeat confirmed for robot 42.` Mở liên kết ngay dưới dòng xác nhận để kiểm tra thời điểm nhận heartbeat mới nhất của robot đó. Nếu vẫn ở trang thiết lập, nhấn **Kiểm tra heartbeat**.

| Nếu gặp | Cách xử lý |
| --- | --- |
| HTTP 401 hoặc 403 | Kiểm tra workspace, ID, token của đúng robot và ngày hết hạn. |
| HTTP 429 | Chờ trước khi gửi lại. |
| Hết thời gian chờ hoặc `Heartbeat not confirmed` | Kiểm tra thời điểm nhận trên Fleet trước khi thử lại. Máy chủ có thể đã lưu tín hiệu nhưng phản hồi không về tới máy bạn. |

## 4. Tiếp tục theo dõi

Sau khi Fleet xác nhận, bạn có 30 giây để chọn trong terminal. Nếu nhấn Enter, hết thời gian hoặc dùng dữ liệu đầu vào qua đường ống, lệnh kết thúc sau một tín hiệu.

**Thử hiển thị pin trên Fleet.** Chỉ dùng robot thử nghiệm. Gõ `sample` rồi nhấn Enter để gửi thêm một heartbeat với mức pin giả lập 75% và kết thúc. Mở liên kết trong terminal hoặc tìm robot trong [danh sách robot](https://app.vnrobo.com/dashboard/robots). Nếu đã mở trang chi tiết, hãy tải lại. Bạn sẽ thấy 75% nếu chưa có tín hiệu mới hơn. Heartbeat tiếp theo không kèm số đo pin sẽ xóa mức pin hiện tại.

Để tiếp tục với chính robot thử nghiệm này, gõ `start` rồi nhấn Enter khi được hỏi. Giữ terminal mở. Tín hiệu tiếp theo được gửi sau 60 giây, sau đó mỗi phút một lần. Tải lại trang chi tiết robot để kiểm tra thời điểm nhận có thay đổi. Nhấn Ctrl+C để dừng. Chỉ chạy một tiến trình gửi cho mỗi robot.
