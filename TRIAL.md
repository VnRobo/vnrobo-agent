# Try Fleet · Thử Fleet

**In your browser** · [Run the Python trial in Colab](https://colab.research.google.com/github/VnRobo/vnrobo-colab-labs/blob/main/fleet_trial.ipynb) using a CPU runtime. Google may require sign-in. No Fleet account needed. Never enter a Device Token in Colab.

**Trên trình duyệt** · [Chạy bài Python trong Colab](https://colab.research.google.com/github/VnRobo/vnrobo-colab-labs/blob/main/fleet_trial.ipynb) bằng CPU. Google có thể yêu cầu đăng nhập. Không cần tài khoản Fleet. Không nhập Device Token vào Colab.

## Offline CSV

**Which readings need attention?** With Python 3.8+ you can check a battery log without installing packages, signing in or starting a server. Save [local_trial.py](https://raw.githubusercontent.com/VnRobo/vnrobo-agent/9b1097cdd0a54fd4205bf0d0c6f5eae1a8e5c6d9/examples/local_trial.py) once. Verify its SHA-256 below before running it. The analysis works offline.

**Lần đo nào cần chú ý?** Với Python 3.8+, bạn có thể kiểm tra nhật ký pin mà không cần cài thư viện, đăng nhập hay mở máy chủ. Tải [local_trial.py](https://raw.githubusercontent.com/VnRobo/vnrobo-agent/9b1097cdd0a54fd4205bf0d0c6f5eae1a8e5c6d9/examples/local_trial.py) một lần. Đối chiếu SHA-256 bên dưới trước khi chạy. Sau đó bạn có thể phân tích ngoại tuyến.

SHA-256 `dc16947186f16c48a3a9a4c1f26812475b0c13d22dd74930a5af9f01bac4a7e6`

Save this example as `battery.csv` next to the script. Use a new folder to keep your own logs safe.
Lưu ví dụ này thành `battery.csv` cạnh tệp Python trong một thư mục mới để tránh ghi đè dữ liệu.

```csv
batteryLevel
20
10
9
45
0
```

Linux / macOS

```sh
python3 -I -S local_trial.py --analyze battery.csv
```

Windows PowerShell

```powershell
py -3 -I -S local_trial.py --analyze battery.csv
```

Readings 2 and 3 form one low-battery episode. Reading 4 reaches at least 20% and ends it. Reading 5 starts a second episode with no recovery in the file. Each row is treated as fresh. The file has no timestamps, so the report cannot measure duration. To test heartbeat delivery locally, continue with [Python](#python).

Lần đo 2 và 3 thuộc cùng một đợt pin yếu. Lần 4 đạt từ 20% trở lên nên kết thúc đợt này. Lần 5 mở đợt mới, chưa thấy phục hồi trong tệp. Mỗi dòng được xem như một số đo mới. Tệp không có mốc thời gian nên không tính được thời lượng. Để thử gửi heartbeat trên máy, xem [Python](#python).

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
  curl -fsS https://raw.githubusercontent.com/VnRobo/vnrobo-agent/9b1097cdd0a54fd4205bf0d0c6f5eae1a8e5c6d9/examples/local_trial.py -o local_trial.py
  printf '%s  %s\n' dc16947186f16c48a3a9a4c1f26812475b0c13d22dd74930a5af9f01bac4a7e6 local_trial.py | sha256sum -c -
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

**Which readings would raise an alert?** After the Python trial above, try these five battery percentages in the same directory. Predict what happens at 10% before you run the command.

**Số đo nào sẽ tạo cảnh báo?** Sau bài Python ở trên, thử năm mức pin sau trong cùng thư mục. Hãy dự đoán điều gì xảy ra đúng ở mức 10% trước khi chạy.

```bash
(
  set -e
  sample=$(mktemp)
  trap 'rm -f "$sample"' EXIT
  printf '%s\n' batteryLevel 20 10 9 45 19 > "$sample"
  .venv-vnrobo/bin/python -I local_trial.py --csv "$sample"
)
```

| Battery · Pin | 20% | 10% | 9% | 45% | 19% |
| --- | --- | --- | --- | --- | --- |
| Fresh reading · Số đo mới | normal | warning | critical | normal | warning |

**Three alerts, two episodes.** Readings 2–3 stay below 20%, reaching a minimum of 9%. Reading 4 returns to 20% or higher. Reading 5 starts a new episode and the file ends before a recovery. Change 45 to 19 and run again. Four alerts now form one episode. Compare with the [offline CSV viewer](https://github.com/VnRobo/vnrobo-colab-labs/releases/tag/fleet-battery-v3). If the summary is missing, repeat the Python setup above to refresh the script.

**Ba cảnh báo, hai đợt pin yếu.** Lần đo 2–3 đều dưới 20%, thấp nhất 9%. Lần đo 4 trở lại mức 20% trở lên. Lần đo 5 bắt đầu đợt mới và tệp kết thúc trước khi ghi nhận phục hồi. Thay 45 bằng 19 rồi chạy lại. Bốn cảnh báo lúc này chỉ tạo thành một đợt. Đối chiếu với [trình đọc CSV ngoại tuyến](https://github.com/VnRobo/vnrobo-colab-labs/releases/tag/fleet-battery-v3). Nếu thiếu phần tổng hợp, chạy lại bước cài đặt Python ở trên để cập nhật mã.

**Replay the same file.** The shell example removes its temporary file on exit. For a file you can keep, [download the five simulated readings from Colab](https://colab.research.google.com/github/VnRobo/vnrobo-colab-labs/blob/main/fleet_trial.ipynb#scrollTo=fleet-runs). Run the alert cell first, then the five-reading cell. Save `battery.csv` in your trial directory. Open it in viewer v3, select reading 3 (9%) and compare **5:00** with **5:01**. At 301 seconds, check the connection before relying on the last charge. The time is simulated. Keep real logs on your own machine.

**Dùng lại cùng một tệp.** Ví dụ Bash tự xóa tệp tạm khi kết thúc. Để giữ tệp, [tải năm số đo giả lập từ Colab](https://colab.research.google.com/github/VnRobo/vnrobo-colab-labs/blob/main/fleet_trial.ipynb#scrollTo=fleet-runs). Chạy ô cảnh báo rồi chạy ô năm số đo. Lưu `battery.csv` vào thư mục thử nghiệm. Mở tệp trong trình đọc v3, chọn lần đo 3 (9%) và so sánh **5:00** với **5:01**. Ở giây 301, hãy kiểm tra kết nối trước khi dựa vào mức pin cuối. Thời gian là giả lập. Giữ nhật ký thật trên máy của bạn.

**Try your data.** Save a UTF-8 CSV with just the header `batteryLevel` and one whole percentage per line (0–100, no % sign). Use 1–200 rows and at most 8192 bytes. The trial checks the entire file first. It sends each value to the local receiver in order, prints the readings in your terminal and counts rows by severity. It treats every reading as fresh and online. It groups consecutive low readings into episodes. The CSV does not establish how long an episode lasted or whether the connection dropped. No upload or Fleet token is needed.

**Thử dữ liệu của bạn.** Lưu tệp CSV UTF-8 chỉ có tiêu đề `batteryLevel` và mỗi dòng một phần trăm pin nguyên từ 0 đến 100, bỏ dấu %. Dùng 1–200 dòng dữ liệu, tối đa 8192 byte. Chương trình kiểm tra cả tệp trước khi gửi từng số đo theo thứ tự đến máy nhận cục bộ. Terminal hiện từng giá trị và tổng số dòng ở mỗi mức. Mỗi dòng được coi là tín hiệu mới của robot trực tuyến. Chương trình nhóm các lần đo pin yếu liên tiếp thành từng đợt. Tệp không cho biết mỗi đợt kéo dài bao lâu hay kết nối có bị gián đoạn hay không. Không cần tải tệp lên hoặc dùng token Fleet.

```bash
.venv-vnrobo/bin/python -I local_trial.py --csv battery.csv
```

[Compare a stale reading in Fleet](https://app.vnrobo.com/en#fleet-sample) · [Thử đổi tuổi số đo trong Fleet](https://app.vnrobo.com/#fleet-sample)

## ROS 2 to CSV

**Have a ROS 2 battery topic?** Open a terminal with ROS 2 Humble and `sensor_msgs` on Linux. Use the same ROS domain as your publisher. Run the following in a new directory with system Python. No Fleet account, token or agent installation is required. The recorder subscribes to one topic and saves only whole percentages on this computer.

**Đã có topic pin ROS 2?** Trên Linux, mở terminal có ROS 2 Humble và `sensor_msgs`. Dùng cùng ROS domain với nguồn phát. Chạy lệnh sau trong thư mục mới bằng Python hệ thống. Không cần tài khoản, token hay cài agent Fleet. Công cụ đọc một topic và chỉ lưu phần trăm pin nguyên trên máy.

```bash
(
  set -e
  for path in battery.csv ros2_battery_csv.py local_trial.py; do
    if [[ -e "$path" || -L "$path" ]]; then
      echo "Use a new folder / Hãy dùng thư mục mới" >&2
      exit 1
    fi
  done
  curl -fsS https://raw.githubusercontent.com/VnRobo/vnrobo-agent/f558dd5842c1377d15eebaf315807d8dc1f60092/examples/ros2_battery_csv.py -o ros2_battery_csv.py
  printf '%s  %s\n' 2542b54ac594adbf90ec3e0f7ea1772fe5a2f4508363743449c11de5269061df ros2_battery_csv.py | sha256sum -c -
  curl -fsS https://raw.githubusercontent.com/VnRobo/vnrobo-agent/9b1097cdd0a54fd4205bf0d0c6f5eae1a8e5c6d9/examples/local_trial.py -o local_trial.py
  printf '%s  %s\n' dc16947186f16c48a3a9a4c1f26812475b0c13d22dd74930a5af9f01bac4a7e6 local_trial.py | sha256sum -c -
  python3 ros2_battery_csv.py battery.csv --topic /battery --count 10 --timeout 60
  python3 -I -S local_trial.py --analyze battery.csv
)
```

After ten accepted readings, the terminal shows low-battery episodes and recovery by reading number. A message with `present=false` counts as skipped. It cannot set or clear the battery labels. A change of publisher or a different label on the next present battery still stops the capture. The two scripts can be reused offline in a new folder.

Sau mười số đo hợp lệ, terminal hiển thị các đợt pin yếu và lần đo ghi nhận phục hồi. Bản tin `present=false` được tính vào số mẫu bỏ qua và không thay đổi nhãn pin đã ghi nhận. Nếu nguồn phát đổi hoặc pin xuất hiện lại với nhãn khác, công cụ vẫn dừng ghi. Bạn có thể dùng lại hai tệp Python trong thư mục mới khi không có internet.

**Open the chart.** Download [fleet-battery.html](https://github.com/VnRobo/vnrobo-colab-labs/releases/tag/fleet-battery-v3), open it in a browser, switch to English and choose `battery.csv`. Or use the [Python trial](#battery-csv). Each row is a reading in arrival order. The chart cannot show time gaps or prove that the robot stayed connected.

**Xem biểu đồ.** Tải [fleet-battery.html](https://github.com/VnRobo/vnrobo-colab-labs/releases/tag/fleet-battery-v3), mở bằng trình duyệt, nhấn **Chọn tệp CSV** và chọn `battery.csv`. Bạn cũng có thể dùng [bài thử Python](#battery-csv). Mỗi dòng là một số đo theo thứ tự nhận. Biểu đồ không cho biết thời gian giữa hai lần đo hay robot có duy trì kết nối hay không.

| [BatteryState](https://github.com/ros2/common_interfaces/blob/humble/sensor_msgs/msg/BatteryState.msg) | CSV | Fleet |
| --- | --- | --- |
| 0.09 | 9 | Critical · Khẩn cấp |
| 0.10 | 10 | Warning · Cảnh báo |
| 0.20 | 20 | Normal · Bình thường |

**Cannot verify a single battery?** Check `ros2 topic info /battery` for exactly one publisher. If robots share a topic, use a dedicated one such as `--topic /amr_02/battery`. Restart the capture if the publisher restarts or the serial number, location or frame changes. The recorder checks visible publishers and labels in memory. It cannot distinguish two batteries relayed by one publisher with identical labels. Use a separate topic per battery.

**Không xác định được một nguồn pin?** Chạy `ros2 topic info /battery` và kiểm tra chỉ có một nguồn phát. Nếu nhiều robot dùng chung topic, chọn topic riêng như `--topic /amr_02/battery`. Thu lại từ đầu nếu nguồn phát khởi động lại hoặc số sê-ri, vị trí hay hệ tọa độ thay đổi. Công cụ chỉ kiểm tra nguồn phát ROS nhìn thấy và đối chiếu nhãn trong bộ nhớ. Nếu một nguồn phát chuyển tiếp hai pin có cùng nhãn, hãy tách topic vì công cụ không phân biệt được hai pin đó.

**No file?** Check `ros2 topic info /battery`. Choose a topic for a single battery with type `sensor_msgs/msg/BatteryState`. Set `--count` to 1–200 and allow enough seconds for a slow publisher. If the timeout expires before the requested count, nothing is written. Use a new output name each time.

**Chưa thấy tệp?** Kiểm tra `ros2 topic info /battery`. Chọn topic riêng cho một pin có kiểu `sensor_msgs/msg/BatteryState`. Đặt `--count` từ 1 đến 200 và tăng `--timeout` nếu nguồn phát chậm. Khi hết thời gian mà chưa đủ mẫu, chương trình không ghi tệp. Chọn tên tệp mới mỗi lần chạy.

The recorder requires `present=true` and `percentage` in 0–1. It multiplies by 100 and rounds to the nearest integer, with ties rounded up. A zero timestamp uses arrival order. Other timestamps must increase, match the system clock and be at most 30 seconds old by default. Adjust `--max-age` in seconds if needed.

Cần `present=true` và `percentage` từ 0 đến 1. Công cụ nhân với 100 rồi làm tròn về số nguyên gần nhất, đúng nửa thì làm tròn lên. Nếu dấu thời gian bằng 0, công cụ dùng thứ tự nhận. Các dấu thời gian khác phải tăng dần, không vượt quá thời gian hệ thống và mặc định không cũ quá 30 giây. Có thể chỉnh `--max-age` theo giây.

**Why did the recorder skip a reading?** Each skipped message counts once, under the first matching row below. A timeout with `No messages received` means no messages arrived. Check the ROS domain, publisher and topic first.

**Vì sao có mẫu bị bỏ qua?** Mỗi mẫu chỉ tính một lần, ở dòng đầu tiên phù hợp trong bảng. Nếu hết giờ và thấy `No messages received`, công cụ chưa nhận được bản tin nào. Hãy kiểm tra ROS domain, nguồn phát và tên topic trước.

| Reason · Lý do | Check | Cách kiểm tra |
| --- | --- | --- |
| `not_present` | Check the pack connection and the publisher’s present flag. | Kiểm tra kết nối pin và cờ present của nguồn phát. |
| `unmeasured` | NaN means charge is unknown. Keep it distinct from 0%. | NaN nghĩa là chưa đo được. Đừng thay bằng 0%. |
| `outside_0_to_1` | Check the unit. A 75% charge should arrive as 0.75. | Kiểm tra đơn vị. Mức pin 75% cần gửi dưới dạng 0.75. |
| `non_increasing_stamp` | Check for duplicate or out-of-order timestamps. | Kiểm tra dấu thời gian trùng hoặc đi lùi. |
| `future_stamp` | Compare the publisher clock with the recorder clock. | Đối chiếu đồng hồ máy phát và máy ghi. |
| `too_old` | Check the message delay and the maximum age in seconds. | Kiểm tra độ trễ và tuổi tối đa của bản tin theo giây. |

[ROS 2 Humble BatteryState](https://github.com/ros2/common_interfaces/blob/humble/sensor_msgs/msg/BatteryState.msg)

## ROS 2 Humble

Use Ubuntu 22.04 with ROS 2 Humble, Python 3.10, python3-venv, curl, sensor_msgs and rcl_interfaces. Start in a fresh directory in Bash. Run this in an isolated ROS environment away from real robot topics. The test publishes synthetic battery and GPS data.

Dùng Ubuntu 22.04 với ROS 2 Humble, Python 3.10, python3-venv, curl, sensor_msgs và rcl_interfaces. Mở Bash trong thư mục mới. Bài thử phát dữ liệu pin và GPS giả lập. Chạy trong môi trường ROS tách biệt với các topic của robot thật.

```bash
(
  set -e
  unset VNROBO_DEVICE_TOKEN VNROBO_ORG_ID VNROBO_ROBOT_ID
  mkdir fleet-test
  cd fleet-test
  file=vnrobo_agent-0.1.2-py3-none-any.whl
  curl -fsS "https://app.vnrobo.com/downloads/$file" -o "$file"
  mkdir -p checked/examples checked/tests
  base=https://raw.githubusercontent.com/VnRobo/vnrobo-agent/73bf601c90cf4c46e07986c0aa4c46efa1fec0ad
  curl -fsS "$base/examples/ros2_heartbeat.py" -o checked/examples/ros2_heartbeat.py
  curl -fsS "$base/tests/ros2_loopback.py" -o checked/tests/ros2_loopback.py
  cat > SHA256SUMS <<'HASHES'
9ece2286c500f144629ccb0f6949b297e2b3ae65d7c7bbe21af5a8177d459ca4  vnrobo_agent-0.1.2-py3-none-any.whl
4adad31f5f2a21841f16ca61f8143fe47f02a8904bfbe3d769c18a648b0e8fb4  checked/examples/ros2_heartbeat.py
e5994e0e3393ca046bfbc7c5535ce4ebbadcc62665ece99abeeebd2a47b209c7  checked/tests/ros2_loopback.py
HASHES
  sha256sum -c SHA256SUMS
  source /opt/ros/humble/setup.bash
  python3 -m venv --system-site-packages .venv
  .venv/bin/python -m pip install ./vnrobo_agent-0.1.2-py3-none-any.whl
  ROS_LOCALHOST_ONLY=1 ROS_DOMAIN_ID=104 .venv/bin/python checked/tests/ros2_loopback.py -v
)
```

Check for three successful file checks, then `Ran 8 tests` and `OK` before connecting. The receiver deliberately leaves the first heartbeat unconfirmed. The battery test checks that an old reading disappears and a fresh reading restores it.

Chỉ kết nối khi cả ba tệp đều khớp SHA-256 và bạn thấy `Ran 8 tests` rồi `OK`. Máy nhận chủ động bỏ qua xác nhận đầu tiên nên có cảnh báo. Bài thử pin kiểm tra số đo cũ biến mất và số đo mới xuất hiện trở lại.

**Check the order of battery readings.** If 9% arrives first and an older 75% reading arrives next, Fleet should receive 9%. The sender ignores repeated or decreasing positive timestamps, even across heartbeats. A zero timestamp uses arrival order. If the sensor clock jumps backwards, check clock synchronization and restart the sender once the clock is correct.

**Kiểm tra thứ tự số đo pin.** Nếu robot vừa báo 9% rồi gói 75% cũ hơn mới tới, Fleet phải nhận 9%. Bộ gửi bỏ qua dấu thời gian dương trùng hoặc lùi, kể cả sau khi gửi heartbeat. Dấu thời gian bằng 0 dùng thứ tự nhận. Nếu đồng hồ cảm biến chạy lùi, hãy kiểm tra đồng bộ giờ rồi khởi động lại bộ gửi khi giờ đã đúng.

## Connect a test robot · Kết nối robot thử nghiệm

**This step writes to Fleet.** [Set up a test robot](https://app.vnrobo.com/en/onboarding/robot) and stop other senders for that ID. The first heartbeat marks it online and replaces its latest telemetry. Run the block below from the same directory where you started the trial. It loads ROS again, since the trial used a subshell. Enter the numeric ID or full robot page URL, then the Device Token at the hidden prompt.

**Bước này ghi dữ liệu lên Fleet.** [Thêm robot thử nghiệm](https://app.vnrobo.com/onboarding/robot) và dừng các tiến trình khác đang gửi cho ID đó. Heartbeat đầu tiên chuyển robot sang trực tuyến và thay thế số đo gần nhất. Chạy khối lệnh dưới đây trong thư mục ban đầu, nơi có `fleet-test`. Lệnh nạp lại ROS vì bài thử chạy trong shell con. Nhập ID hoặc URL đầy đủ của trang robot, sau đó nhập Device Token tại lời nhắc ẩn.

**Updating an existing installation?** Run the trial above in a new directory first. The connection command uses the verified sender in `checked/`.

**Đã cài trước đây?** Chạy lại bài thử trên trong thư mục mới. Lệnh kết nối dùng chương trình đã xác minh trong `checked/`.

**Which battery?** The CSV recorder's `--topic` setting does not carry over. Check `ros2 topic info /battery` in your ROS shell. Use a dedicated `sensor_msgs/msg/BatteryState` topic with one publisher for this robot. If you recorded `--topic /amr_02/battery`, change the line below to `battery_topic=/amr_02/battery` before running. Keep the default only if `/battery` belongs to this robot.

**Pin của robot nào?** Lệnh kết nối không lưu lựa chọn `--topic` từ bước CSV. Trong terminal đã nạp ROS, kiểm tra `ros2 topic info /battery`. Chọn topic `sensor_msgs/msg/BatteryState` riêng, chỉ có một nguồn phát của robot này. Nếu đã dùng `--topic /amr_02/battery`, sửa dòng bên dưới thành `battery_topic=/amr_02/battery` trước khi chạy. Chỉ giữ mặc định nếu `/battery` thuộc robot này.

```bash
(
  set +x
  set +a
  unset VNROBO_DEVICE_TOKEN VNROBO_ORG_ID VNROBO_ROBOT_ID
  cd fleet-test || exit 1
  sha256sum -c SHA256SUMS || exit 1
  printf '%s  %s\n' 4adad31f5f2a21841f16ca61f8143fe47f02a8904bfbe3d769c18a648b0e8fb4 checked/examples/ros2_heartbeat.py | sha256sum -c - || exit 1
  source /opt/ros/humble/setup.bash || exit 1
  battery_topic=/battery
  if ! [[ $battery_topic =~ ^(/[a-zA-Z_][a-zA-Z0-9_]*)+$ ]]; then
    echo 'Use an absolute topic name / Cần tên topic tuyệt đối' >&2
    exit 2
  fi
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
  exec .venv/bin/python checked/examples/ros2_heartbeat.py --ros-args -r "/battery:=$battery_topic"
)
```

After `Fleet confirmed the first heartbeat`, check the [robot list](https://app.vnrobo.com/en/dashboard/robots). The node reports every 30 seconds. Press Ctrl+C to stop. If confirmation is missing, check Fleet before trying again.

Khi thấy `Fleet confirmed the first heartbeat`, kiểm tra [danh sách robot](https://app.vnrobo.com/dashboard/robots). Node gửi mỗi 30 giây. Nhấn Ctrl+C để dừng. Nếu chưa thấy xác nhận, kiểm tra Fleet trước khi thử lại.

The first send happens before the node reads the battery. Wait for `Fleet confirmed a heartbeat with battery`, then refresh the robot page. If you see `Confirmed heartbeat without fresh battery`, the sender previously had a reading but this confirmed packet omitted it. Check the topic and timestamps. The node reports these changes once, including a valid 0% reading.

Node gửi lần đầu trước khi đọc pin. Chờ `Fleet confirmed a heartbeat with battery` rồi tải lại trang robot. Nếu thấy `Confirmed heartbeat without fresh battery`, gói trước từng có mức pin nhưng gói vừa xác nhận thiếu số đo mới. Kiểm tra topic và thời điểm đo. Node báo khi trạng thái thay đổi và vẫn tính 0% là số đo hợp lệ.

`Fleet confirmations resumed` means Fleet acknowledged a new heartbeat after a gap. Earlier attempts remain unconfirmed.

`Fleet confirmations resumed` nghĩa là Fleet vừa xác nhận một heartbeat mới sau gián đoạn. Các lần gửi bị mất phản hồi vẫn chưa được xác nhận.

**Battery source unclear or changed** means the sender continues reporting online without a battery value. Stop it, check for a single publisher with consistent battery labels and restart. Only readings with `present=true` are used. Two batteries relayed with identical labels by one publisher still need separate topics.

**Battery source unclear or changed** nghĩa là robot vẫn gửi trạng thái trực tuyến nhưng bỏ mức pin. Dừng lệnh, kiểm tra chỉ có một nguồn phát với nhãn pin nhất quán rồi chạy lại. Chỉ dùng số đo có `present=true`. Nếu một nguồn chuyển tiếp hai pin có cùng nhãn, cần tách topic riêng.
