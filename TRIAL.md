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
  curl -fsS https://raw.githubusercontent.com/VnRobo/vnrobo-agent/14c9f96e696dad5d7a6155868b9568fda2b9296c/examples/local_trial.py -o local_trial.py
  printf '%s  %s\n' 9bdf92599e810b7d0ac78c95900a23a174dd499fc2702756b56acb00be6cecec local_trial.py | sha256sum -c -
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

## ROS 2 Humble

Use Ubuntu 22.04 with ROS 2 Humble, Python 3.10, venv, curl and unzip. Run this in an isolated ROS environment away from real robot topics. The test publishes synthetic battery and GPS data.

Dùng Ubuntu 22.04 với ROS 2 Humble, Python 3.10, venv, curl và unzip. Bài thử phát dữ liệu pin và GPS giả lập. Chạy trong môi trường ROS tách biệt với các topic của robot thật.

```bash
(
  set -e
  unset VNROBO_DEVICE_TOKEN VNROBO_ORG_ID VNROBO_ROBOT_ID
  curl -fsS https://app.vnrobo.com/downloads/vnrobo-ros2-humble-1.zip -o fleet.zip
  printf '%s  %s\n' d60edf871956a87cd3be935d542a630199c2ff3d5b258c681cad82c41319cf1c fleet.zip | sha256sum -c -
  unzip -q fleet.zip -d fleet-test
  cd fleet-test
  sha256sum -c SHA256SUMS
  source /opt/ros/humble/setup.bash
  python3 -m venv --system-site-packages .venv
  .venv/bin/python -m pip install ./vnrobo_agent-0.1.2-py3-none-any.whl
  ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=104 .venv/bin/python tests/ros2_loopback.py -v
)
```

Expect two tests and a final `OK`. The receiver deliberately leaves the first heartbeat unconfirmed. The initial warning is expected. To connect a test robot, open `fleet-test/README.en.md`.

Kết quả đúng là hai kiểm thử và dòng `OK` cuối cùng. Máy nhận chủ động không xác nhận heartbeat đầu tiên, nên bạn sẽ thấy cảnh báo lúc bắt đầu. Muốn kết nối robot thử nghiệm, hãy mở `fleet-test/README.md`.

[Set up a test robot](https://app.vnrobo.com/en/onboarding/robot) · [Thêm robot thử nghiệm](https://app.vnrobo.com/onboarding/robot)
