# Gửi heartbeat đầu tiên tới Fleet Monitor

Heartbeat là tín hiệu cho biết robot đang hoạt động. Bạn có thể gửi một tín hiệu từ máy tính Linux trước khi cài agent lên robot.

**Chưa có máy Linux?** [Thử gửi hai tín hiệu trong Colab](https://colab.research.google.com/github/VnRobo/vnrobo-colab-labs/blob/main/fleet_trial.ipynb) bằng CPU, không cần robot. Không nhập token vào notebook. Khi muốn kết nối Fleet, hãy bắt đầu từ bước 1 trên máy Linux của bạn.

- **Vừa hoàn thành [bài thử Python](TRIAL.md#python)?** Ở lại thư mục vừa dùng. Chạy `.venv-vnrobo/bin/vnrobo-agent --version`. Nếu thấy `vnrobo-agent 0.1.2`, chuyển tới bước 2.
- **Chưa có tài khoản?** [Thử trên máy](TRIAL.md#python) với hai số đo pin giả lập. Bài thử này không ghi dữ liệu lên Fleet.
- **Bắt đầu từ đầu?** Làm lần lượt ba bước dưới đây.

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

1. Đăng nhập, kiểm tra workspace rồi [thêm robot thử nghiệm](https://app.vnrobo.com/onboarding/robot). **Dùng robot riêng cho bài thử.** Lệnh ở bước 3 ghi trạng thái online và có thể thay thế dữ liệu pin, vị trí của robot đang chạy.
2. Mở trang chi tiết của robot từ [danh sách robot](https://app.vnrobo.com/dashboard/robots). Ghi lại ID dạng số trong địa chỉ trang. Ví dụ với `/dashboard/robots/42`, chỉ nhập `42`.
3. Trong **Quyền truy cập thiết bị**, quản trị viên workspace chọn **Tạo token thiết bị**. Sao chép và lưu token an toàn ngay vì bạn chỉ xem được một lần. Nếu đã có token, dùng bản đã lưu. Thay token sẽ vô hiệu hóa token cũ ngay.

## 3. Gửi một tín hiệu và kiểm tra

Trong cùng thư mục, chạy cả khối lệnh. Nhập ID, rồi dán token khi thấy lời nhắc thứ hai và nhấn Enter. Khi dán, màn hình sẽ không hiện ký tự. Không ghi token vào dòng lệnh, tệp mã nguồn hay nội dung hỗ trợ.

```bash
(
  set +x
  unset VNROBO_DEVICE_TOKEN VNROBO_ORG_ID VNROBO_ROBOT_ID
  agent=.venv-vnrobo/bin/vnrobo-agent
  [[ $("$agent" --version) == 'vnrobo-agent 0.1.2' ]] || { echo 'Kiểm tra lại bước 1.' >&2; exit 1; }
  read -rp 'ID robot dạng số: ' robot_id || exit 1
  if ! [[ $robot_id =~ ^[1-9][0-9]{0,9}$ ]] || (( robot_id > 2147483647 )); then
    echo 'Kiểm tra lại ID ở bước 2.' >&2
    exit 2
  fi
  read -rsp 'Token thiết bị: ' VNROBO_DEVICE_TOKEN || exit 1
  printf '\n'
  [[ -n $VNROBO_DEVICE_TOKEN ]] || { echo 'Chưa nhập token.' >&2; exit 1; }
  export VNROBO_DEVICE_TOKEN
  "$agent" ping --robot-id="$robot_id"
)
```

Với ID 42, kết quả thành công là `Heartbeat confirmed for robot 42.` Mở lại [Fleet Monitor](https://app.vnrobo.com/dashboard/robots), chọn đúng robot và kiểm tra thời điểm nhận heartbeat mới nhất.

| Nếu gặp | Cách xử lý |
| --- | --- |
| HTTP 401 hoặc 403 | Kiểm tra workspace, ID, token của đúng robot và ngày hết hạn. |
| HTTP 429 | Chờ trước khi gửi lại. |
| Hết thời gian chờ hoặc `Heartbeat not confirmed` | Kiểm tra thời điểm nhận trên Fleet trước khi thử lại. Máy chủ có thể đã lưu tín hiệu nhưng phản hồi không về tới máy bạn. |

Lệnh trên gửi một lần rồi kết thúc. Để tiếp tục báo trạng thái mỗi phút, chạy lại khối lệnh sau khi thay dòng `"$agent" ping --robot-id="$robot_id"` bằng `"$agent" start --robot-id="$robot_id" --interval=60`. Chỉ chạy một tiến trình gửi cho mỗi robot. Nhấn Ctrl+C để dừng.
