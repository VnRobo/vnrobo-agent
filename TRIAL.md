# Try Fleet · Thử Fleet

**In your browser** · [Run the Python trial in Colab](https://colab.research.google.com/github/VnRobo/vnrobo-colab-labs/blob/main/fleet_trial.ipynb) using a CPU runtime. Google may require sign-in. No Fleet account needed. Never enter a Device Token in Colab.

**Trên trình duyệt** · [Chạy bài Python trong Colab](https://colab.research.google.com/github/VnRobo/vnrobo-colab-labs/blob/main/fleet_trial.ipynb) bằng CPU. Google có thể yêu cầu đăng nhập. Không cần tài khoản Fleet. Không nhập Device Token vào Colab.

## On Linux · Trên máy Linux

**Choose one exercise.** Both run a local HTTP receiver with simulated data. Downloads need internet access. No account, robot or Device Token is required. Use Bash in a new empty directory for each exercise. Stop if a SHA-256 check fails.

**Chọn một bài thử.** Cả hai dùng máy nhận HTTP ngay trên máy của bạn và dữ liệu giả lập. Cần internet để tải gói. Bạn không cần tài khoản, robot hay Device Token. Dùng Bash trong một thư mục trống mới cho mỗi bài. Nếu SHA-256 không khớp, hãy dừng lại.

## Python

On Linux with Python 3, venv, curl and sha256sum, run the block below. The [trial script](examples/local_trial.py) uses the verified wheel to send two readings to 127.0.0.1.

Trên Linux có Python 3, venv, curl và sha256sum, chạy khối lệnh sau. Gói Python gửi hai lần đo pin tới 127.0.0.1.

```bash
(
  set -e
  unset VNROBO_DEVICE_TOKEN VNROBO_ORG_ID VNROBO_ROBOT_ID
  file=vnrobo_agent-0.1.2-py3-none-any.whl
  curl --fail --silent --show-error "https://app.vnrobo.com/downloads/$file" -o "$file"
  printf '%s  %s\n' 9ece2286c500f144629ccb0f6949b297e2b3ae65d7c7bbe21af5a8177d459ca4 "$file" | sha256sum -c -
  python3 -m venv .venv-vnrobo
  .venv-vnrobo/bin/python -m pip install "./$file"
  curl -fsS https://raw.githubusercontent.com/VnRobo/vnrobo-agent/a6299cc982df098be27a38dac4be464bff09d272/examples/local_trial.py -o local_trial.py
  printf '%s  %s\n' c591d111c9a062aff92684c72ffa678e535437e42b795cb4852c48fbd72e9980 local_trial.py | sha256sum -c -
  .venv-vnrobo/bin/python -I local_trial.py
)
```

Expected output · Kết quả mong đợi

```text
Local robot 42 | reading 1 | battery 75% | confirmed
Local robot 42 | reading 2 | battery 74% | confirmed
Local check passed. No Fleet record was created.
```

The receiver checks both samples. This verifies the installed agent locally. Keep this directory and virtual environment. To send your first reading to a test robot, go straight to [Confirm one heartbeat](README.md#2-confirm-one-heartbeat).

Máy nhận kiểm tra cả hai mẫu. Để thử tiếp với workspace và token của bạn, giữ nguyên thư mục vừa dùng và làm theo [hướng dẫn gửi heartbeat đầu tiên](BAT-DAU.md).

## Battery CSV

**Which readings would raise an alert?** After the Python trial above, try these four battery percentages in the same directory. Predict what happens at 10% before you run the command.

**Số đo nào sẽ tạo cảnh báo?** Sau bài Python ở trên, thử bốn mức pin sau trong cùng thư mục. Hãy dự đoán điều gì xảy ra đúng ở mức 10% trước khi chạy.

```bash
(
  set -e
  sample=$(mktemp)
  trap 'rm -f "$sample"' EXIT
  printf '%s\n' batteryLevel 20 10 9 45 > "$sample"
  .venv-vnrobo/bin/python -I local_trial.py --csv "$sample"
)
```

| Battery · Pin | 20% | 10% | 9% | 45% |
| --- | --- | --- | --- | --- |
| Fresh reading · Số đo mới | normal | warning | critical | normal |

**Try your data.** Save a UTF-8 CSV with just the header `batteryLevel` and one whole percentage per line (0–100, no % sign). Use 1–200 rows and at most 8192 bytes. The trial checks the entire file first. It sends each value to the local receiver in order, prints the readings in your terminal and counts rows by severity. It treats every reading as fresh and online. It does not model connection loss or count distinct incidents. No upload or Fleet token is needed.

**Thử dữ liệu của bạn.** Lưu tệp CSV UTF-8 chỉ có tiêu đề `batteryLevel` và mỗi dòng một phần trăm pin nguyên từ 0 đến 100, bỏ dấu %. Dùng 1–200 dòng dữ liệu, tối đa 8192 byte. Chương trình kiểm tra cả tệp trước khi gửi từng số đo theo thứ tự đến máy nhận cục bộ. Terminal hiện từng giá trị và tổng số dòng ở mỗi mức. Mỗi dòng được coi là tín hiệu mới của robot trực tuyến. Bài này không mô phỏng mất kết nối hay đếm số sự cố riêng biệt. Không cần tải tệp lên hoặc dùng token Fleet.

```bash
.venv-vnrobo/bin/python -I local_trial.py --csv battery.csv
```

[Compare a stale reading in Fleet](https://app.vnrobo.com/en#fleet-sample) · [Thử đổi tuổi số đo trong Fleet](https://app.vnrobo.com/#fleet-sample)

## ROS 2 Humble

Use Ubuntu 22.04 with ROS 2 Humble, Python 3.10, venv, curl and unzip. Run this in an isolated ROS environment away from real robot topics. The test publishes synthetic battery and GPS data.

Dùng Ubuntu 22.04 với ROS 2 Humble, Python 3.10, venv, curl và unzip. Bài thử phát dữ liệu pin và GPS giả lập. Chạy trong môi trường ROS tách biệt với các topic của robot thật.

```bash
(
  set -e
  unset VNROBO_DEVICE_TOKEN VNROBO_ORG_ID VNROBO_ROBOT_ID
  curl -fsS https://app.vnrobo.com/downloads/vnrobo-ros2-humble-2.zip -o fleet.zip
  printf '%s  %s\n' e3c34c3400a5feadc2b70e0c689ce7a4dfdd4c2eb33913138c8e35d2f475a99c fleet.zip | sha256sum -c -
  mkdir fleet-test
  unzip -q fleet.zip -d fleet-test
  cd fleet-test
  sha256sum -c SHA256SUMS
  source /opt/ros/humble/setup.bash
  python3 -m venv --system-site-packages .venv
  .venv/bin/python -m pip install ./vnrobo_agent-0.1.2-py3-none-any.whl
  ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=104 .venv/bin/python tests/ros2_loopback.py -v
)
```

Expect three tests and a final `OK`. The receiver deliberately leaves the first heartbeat unconfirmed. The battery test checks that an old reading disappears and a fresh reading restores it.

Kết quả đúng là ba kiểm thử và dòng `OK` cuối cùng. Máy nhận chủ động bỏ qua xác nhận đầu tiên nên có cảnh báo. Bài thử pin kiểm tra số đo cũ biến mất và số đo mới xuất hiện trở lại.

## Connect a test robot · Kết nối robot thử nghiệm

**This step writes to Fleet.** [Set up a test robot](https://app.vnrobo.com/en/onboarding/robot) and stop other senders for that ID. The first heartbeat marks it online and replaces its latest telemetry. Run the block below from the same directory where you started the trial. It loads ROS again, since the trial used a subshell. Enter the numeric ID or full robot page URL, then the Device Token at the hidden prompt.

**Bước này ghi dữ liệu lên Fleet.** [Thêm robot thử nghiệm](https://app.vnrobo.com/onboarding/robot) và dừng các tiến trình khác đang gửi cho ID đó. Heartbeat đầu tiên chuyển robot sang trực tuyến và thay thế số đo gần nhất. Chạy khối lệnh dưới đây trong thư mục ban đầu, nơi có `fleet-test`. Lệnh nạp lại ROS vì bài thử chạy trong shell con. Nhập ID hoặc URL đầy đủ của trang robot, sau đó nhập Device Token tại lời nhắc ẩn.

```bash
(
  set +x
  set +a
  unset VNROBO_DEVICE_TOKEN VNROBO_ORG_ID VNROBO_ROBOT_ID
  cd fleet-test || exit 1
  sha256sum -c SHA256SUMS || exit 1
  source /opt/ros/humble/setup.bash || exit 1
  read -rp 'Robot ID or URL: ' robot_id || exit 1
  if [[ $robot_id =~ ^https://app[.]vnrobo[.]com/(en/)?(onboarding/robot[?]robot=|dashboard/robots/)([0-9]+)$ ]]; then
    robot_id=${BASH_REMATCH[3]}
  fi
  if ! [[ $robot_id =~ ^[1-9][0-9]{0,9}$ ]] || (( robot_id > 2147483647 )); then
    echo 'Invalid robot ID / ID robot không hợp lệ' >&2
    exit 2
  fi
  read -rsp 'Device token: ' VNROBO_DEVICE_TOKEN || exit 1
  printf '\n'
  [[ -n $VNROBO_DEVICE_TOKEN ]] || { echo 'Device token required / Thiếu token' >&2; exit 1; }
  export VNROBO_ROBOT_ID="$robot_id" VNROBO_DEVICE_TOKEN
  exec .venv/bin/python examples/ros2_heartbeat.py
)
```

After `Fleet confirmed the first heartbeat`, check the [robot list](https://app.vnrobo.com/en/dashboard/robots). The node reports every 30 seconds. Press Ctrl+C to stop. If confirmation is missing, check Fleet before trying again.

Khi thấy `Fleet confirmed the first heartbeat`, kiểm tra [danh sách robot](https://app.vnrobo.com/dashboard/robots). Node gửi mỗi 30 giây. Nhấn Ctrl+C để dừng. Nếu chưa thấy xác nhận, kiểm tra Fleet trước khi thử lại.
