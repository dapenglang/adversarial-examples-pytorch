# 视频音频采集设备参考代码与使用说明

本说明展示了如何在当前仓库中使用 `wearable_system` 目录下的示例代码，快速验证“穿戴式/手持式摄像与语音分析”方案的模块接口与数据流。代码仅为雏形，便于后续替换为真实硬件驱动和模型。

## 目录结构
- `wearable_system/models.py`：数据模型，涵盖录制会话、检测目标、语音片段、ASR 结果及用户事件。
- `wearable_system/storage.py`：SQLite 存储层，提供建表和批量写入接口。
- `wearable_system/pipeline.py`：管线编排示例，串联检测、跟踪、情绪分析、VAD、声纹、ASR、关键词和摘要模块。
- `wearable_system/demo.py`：使用伪造数据跑通全流程的演示脚本。

## 快速体验
1. 运行演示脚本，生成 SQLite 数据库并打印结构化结果（仅依赖 Python 标准库）：
   ```bash
   python -m wearable_system.demo
   ```
2. 查看 `/tmp/pipeline_demo.sqlite` 数据库，可以在 DB 浏览器中验证表结构与样例数据。

## 硬件接入与编码示例
- **树莓派 4B**：
  - 刷写 Raspberry Pi OS 后，在 `raspi-config` 中启用 Camera 与 I2C；用 CSI 摄像头接至摄像头接口，ReSpeaker 2/4-Mic HAT 插在 40pin；
  - 录制命令示例（硬件 H.264 编码）：
    ```bash
    ffmpeg -f v4l2 -i /dev/video0 -f alsa -i hw:1,0 -c:v h264_omx -c:a aac /media/ssd/capture.mp4
    ```
- **Jetson Nano / Orin Nano**：
  - 刷写 JetPack，运行 `sudo /usr/sbin/nvpmodel -m 0 && sudo jetson_clocks` 以性能模式；`v4l2-ctl --list-devices` 确认摄像头；
  - 录制命令示例（gstreamer + NVENC）：
    ```bash
    gst-launch-1.0 nvarguscamerasrc ! nvv4l2h264enc bitrate=8000000 ! h264parse ! matroskamux ! filesink location=/media/ssd/capture.mkv
    ```
- **Orange Pi 5**：
  - 刷写官方 Debian/Ubuntu，安装 `ffmpeg` 或 `gstreamer`，`v4l2-ctl --list-devices` 确认摄像头；
  - 录制命令示例：
    ```bash
    ffmpeg -f v4l2 -i /dev/video0 -f alsa -i hw:1,0 -c:v h264_rkmpp -c:a aac /media/ssd/capture.mp4
    ```
- **接入管线**：录制生成的文件路径与时间码可直接传入 `CapturePipeline.run_offline(video_path, audio_path, ...)`（替换示例里的伪造数据），其余检测/ASR/NLP 模块按需实现后即可在真实硬件上验证全链路。

## 接口替换指南
- **检测/跟踪/情绪**：在初始化 `CapturePipeline` 时传入自定义的 `detector`、`tracker`、`emotion_analyzer` 函数，即可替换成 YOLO、ByteTrack、FER 等实际模型。
- **语音分析**：更换 `vad`、`speaker_recognizer`、`asr`、`keyword_extractor`、`summarizer`，即可接入 VAD、声纹、ASR 与 NLP 组件。
- **存储层**：`SQLiteStore` 以 dataclass 为输入，便于未来扩展字段或迁移到 PostgreSQL/Elastic 索引；当前实现为了简洁，将 bounding box 等复杂字段序列化为文本，可按需改写为 JSON 或二进制格式。

## 与技术方案的衔接
- 表结构与字段对应《技术方案》中的 `sessions`、`objects`、`speakers`、`asr_segments`、`events` 五类数据，便于后续 UI 播放器按时间码检索与回看。
- 演示脚本生成的字典输出可直接用于前端原型（如 Web/Qt 播放器）叠加字幕、情绪与关键词。
- 代码未引入异常处理与日志框架，方便在实际设备上按需添加（例如使用 `logging`、`structlog`）。
