# topic_csv_logger

![test](https://github.com/otamesi0000/topic_csv_logger/actions/workflows/test.yml/badge.svg)

ROS 2 の任意のトピックを受信して、CSV ファイルに記録するパッケージです。
メッセージの型は自動で判別するので、トピック名を指定するだけで記録できます。
記録したファイルは Excel や Python（pandas など）でそのまま開けます。

## 動作環境

- Ubuntu 24.04
- ROS 2 Jazzy

GitHub Actions で、上記の環境（`ros:jazzy` コンテナ）を使ってテストしています。

## インストール

```
$ cd ~/ros2_ws/src
$ git clone https://github.com/otamesi0000/topic_csv_logger.git
$ cd ~/ros2_ws
$ rosdep install -i --from-path src --rosdistro jazzy -y
$ colcon build
$ source install/setup.bash
```

## 使い方

記録したいトピック名をパラメータ `topic` で、保存先のファイルをパラメータ `output` で指定して起動します。

```
$ ros2 run topic_csv_logger csv_logger --ros-args -p topic:=/cmd_vel -p output:=cmd_vel.csv
```

launch ファイルからも起動できます。

```
$ ros2 launch topic_csv_logger csv_logger.launch.py topic:=/cmd_vel output:=cmd_vel.csv
```

Ctrl+C で止めるまで記録を続けます。
受信するたびにファイルへ書き込むので、途中で止めてもそれまでのデータは残ります。

### 使用例

`/cmd_vel` に `geometry_msgs/msg/Twist` を流し、それを記録する例です。
端末1で記録を始めます。

```
$ ros2 run topic_csv_logger csv_logger --ros-args -p topic:=/cmd_vel -p output:=cmd_vel.csv
```

端末2でメッセージを流し、数秒後に Ctrl+C で止めます。

```
$ ros2 topic pub -r 5 /cmd_vel geometry_msgs/msg/Twist "{linear: {x: 0.5}, angular: {z: 1.0}}"
```

端末1も Ctrl+C で止めると、次のようなファイルができています。

```
$ cat cmd_vel.csv
time,linear.x,linear.y,linear.z,angular.x,angular.y,angular.z
1796979766.497591,0.5,0.0,0.0,0.0,0.0,1.0
1796979766.706111,0.5,0.0,0.0,0.0,0.0,1.0
1796979766.890340,0.5,0.0,0.0,0.0,0.0,1.0
```

## ノード

### csv_logger

パラメータ `topic` で指定したトピックをサブスクライブし、受け取ったメッセージを CSV ファイルに書き込みます。
パブリッシュするトピックはありません。

| 種類 | 名前 | 型 |
|---|---|---|
| サブスクライブ | パラメータ `topic` で指定したトピック | 任意（自動で判別） |

#### パラメータ

| 名前 | 型 | 既定値 | 説明 |
|---|---|---|---|
| `topic` | string | なし（必須） | 記録するトピックの名前。`/` で始まらない場合は先頭に `/` を付けて扱う |
| `output` | string | `output.csv` | 書き出す CSV ファイルのパス。途中のディレクトリがなければ作る |

launch ファイル `csv_logger.launch.py` では、同じ名前の引数 `topic` と `output` で指定します。

## 出力形式

- 1行目は列名です。1列目の `time` は受信した時刻（ROS の時刻、単位は秒）です。
- 入れ子になったフィールドは、`linear.x` のように `.` でつないだ列名になります。
- 数値の配列は、空白区切りで1つの列にまとめます（例: `1 2 3`）。
- メッセージの配列は、要素ごとに JSON にして空白区切りでまとめます。
- カンマや改行を含む文字列は、CSV の規則にしたがって `"` で囲みます。
- 文字コードは UTF-8、改行は LF です。

## 注意

- 指定したトピックがまだ存在しない場合は、現れるまで待ちます。5秒たっても現れなければ、警告をログに出します。
- 記録を始める前に流れたメッセージは記録されません。
- 同じ名前のファイルがあると上書きします。
- QoS は Best Effort で受信します。Reliable と Best Effort のどちらで送られるトピックも記録できますが、受信が追いつかない場合はメッセージを取りこぼすことがあります。
- 1つのトピックに複数の型がある場合は、最初に見つかった型を使い、警告をログに出します。
- `float32` の値は、`0.30000001192092896` のように桁数の多い値で書き出されます。

## エラー

次の場合は、エラーをログに出して終了ステータス 1 で終了します。

- パラメータ `topic` を指定していない
- `output` に書き込めない（ディレクトリを指定した、権限がないなど）
- トピックの型を読み込めない（その型のパッケージがビルドされていない、`source` していないなど）

## テスト

`test/test.bash` で、ノードを起動して実際にトピックを記録し、CSV の内容を確認しています。
単純な型、入れ子の型、カンマを含む文字列、配列、`/` のないトピック名、トピックが現れないときの警告、エラーになる場合を確認します。

```
$ bash ~/ros2_ws/src/topic_csv_logger/test/test.bash
```

## ライセンス・著作権

- このソフトウェアパッケージは、3条項BSDライセンスの下、再頒布および使用が許可されます。
- © 2026 Haru Motoyama
