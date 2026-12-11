#!/bin/bash
# SPDX-FileCopyrightText: 2026 Haru Motoyama
# SPDX-License-Identifier: BSD-3-Clause

dir=~
[ "$1" != "" ] && dir="$1"
cd "$dir/ros2_ws" || exit 1
source /opt/ros/jazzy/setup.bash
colcon build
source install/setup.bash

res=0
ng () {
    echo "NG: ${1}行目"
    res=1
}

out=/tmp/topic_csv_logger_test
rm -rf "$out"
mkdir -p "$out"

# 記録ノードを起動し、トピックにメッセージを流す
# 引数: トピック名 型 メッセージ 出力ファイル
record () {
    log="$out/$(basename "$4").log"
    timeout 15 ros2 launch topic_csv_logger csv_logger.launch.py \
        topic:="$1" output:="$4" > "$log" 2>&1 &
    sleep 3
    timeout 8 ros2 topic pub -r 5 "$1" "$2" "$3" > /dev/null
    wait
    cat "$log"
    cat "$4"
}

### 単純な型（std_msgs/Float64）
### 出力先のディレクトリがなくても作られる
f="$out/sub/dir/float.csv"
record /test_float std_msgs/msg/Float64 "{data: 1.5}" "$f"
[ "$(head -1 "$f")" = "time,data" ] || ng "$LINENO"
[ "$(tail -n +2 "$f" | wc -l)" -ge 5 ] || ng "$LINENO"
tail -1 "$f" | grep -q ',1.5$' || ng "$LINENO"

### 入れ子の型（geometry_msgs/Twist）
f="$out/twist.csv"
record /test_twist geometry_msgs/msg/Twist \
    "{linear: {x: 0.5}, angular: {z: 1.0}}" "$f"
[ "$(head -1 "$f")" = "time,linear.x,linear.y,linear.z,angular.x,angular.y,angular.z" ] || ng "$LINENO"
tail -1 "$f" | grep -q ',0.5,0.0,0.0,0.0,0.0,1.0$' || ng "$LINENO"

### カンマを含む文字列（std_msgs/String）
f="$out/string.csv"
record /test_string std_msgs/msg/String "{data: 'a,b'}" "$f"
tail -1 "$f" | grep -qF ',"a,b"' || ng "$LINENO"

### 配列（std_msgs/Int32MultiArray）
f="$out/array.csv"
record /test_array std_msgs/msg/Int32MultiArray "{data: [1, 2, 3]}" "$f"
tail -1 "$f" | grep -qF ',1 2 3' || ng "$LINENO"

### 異常系
# トピック名がない
timeout 10 ros2 run topic_csv_logger csv_logger
[ "$?" = 1 ] || ng "$LINENO"

# 出力先に書き込めない（ディレクトリを指定）
timeout 10 ros2 run topic_csv_logger csv_logger \
    --ros-args -p topic:=/test_float -p output:=/tmp
[ "$?" = 1 ] || ng "$LINENO"

### 先頭に / のないトピック名
f="$out/noslash.csv"
record test_noslash std_msgs/msg/Int32 "{data: 7}" "$f"
grep -q 'recording /test_noslash' "$out/noslash.csv.log" || ng "$LINENO"
tail -1 "$f" | grep -q ',7$' || ng "$LINENO"

### トピックが現れないときは警告を出す
timeout 10 ros2 run topic_csv_logger csv_logger \
    --ros-args -p topic:=/no_such_topic -p output:="$out/none.csv" \
    > "$out/none.log" 2>&1
cat "$out/none.log"
grep -q 'waiting for /no_such_topic' "$out/none.log" || ng "$LINENO"

### 同じ名前のファイルがあると上書きする
f="$out/overwrite.csv"
echo "old data" > "$f"
record /test_overwrite std_msgs/msg/Float64 "{data: 2.5}" "$f"
grep -q 'old data' "$f" && ng "$LINENO"
[ "$(head -1 "$f")" = "time,data" ] || ng "$LINENO"

### launch で topic を指定しないと起動しない
timeout 10 ros2 launch topic_csv_logger csv_logger.launch.py \
    > "$out/launch_noarg.log" 2>&1
s=$?
cat "$out/launch_noarg.log"
[ "$s" != 0 ] && [ "$s" != 124 ] || ng "$LINENO"

### launch で topic を指定しないと起動しない
timeout 10 ros2 launch topic_csv_logger csv_logger.launch.py \
    > "$out/launch_noarg.log" 2>&1
s=$?
cat "$out/launch_noarg.log"
[ "$s" != 0 ] && [ "$s" != 124 ] || ng "$LINENO"

[ "$res" = 0 ] && echo OK
exit $res
