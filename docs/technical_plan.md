# 视频音频采集与智能分析系统技术方案

## 1. 目标与约束
- **目标**：构建一套可穿戴/手持的摄像与拾音系统，支持实时录制、同步追踪、视频目标检测与识别、语音识别与说话人确认、情绪分析，以及按时间点回看与语音指令检索。
- **约束**：优先使用成熟、基础的算法与开源框架，接口模块化，便于二次开发和后续替换；硬件成本低、易采购，支持外设扩展。

## 2. 功能拆解与模块设计
### 2.1 设备与采集模块
- **输入**：用户佩戴/手持的 camera（摄像+麦克风）、IMU/陀螺仪（获取头部/手持姿态）。
- **输出**：时间戳对齐的原始视频流、音频流、姿态角度数据、设备状态（开关、标记、暂停）。
- **关键点**：
  - 设备开关、标定按钮、回看控制由硬件控制板触发，上传状态事件。
  - 姿态数据用于 PTZ 或云台控制，使摄像头朝向与用户视线同步。

### 2.2 同步与存储模块
- **输入**：视频流、音频流、姿态数据、事件标记（按钮、语音指令、检测结果）。
- **输出**：
  - 同步后的容器文件（如 MP4 with AAC/H.264/H.265）。
  - 数据库记录（事件表、对象表、情绪表、语音摘要表、时间轴索引）。
- **关键点**：
  - 使用统一时间源（NTP 或本地 monotonic 时钟）。
  - 流媒体复用器（FFmpeg/ GStreamer）将音视频对齐并生成时间码。
  - 数据库（SQLite/PostgreSQL）保存索引与分析结果；视频大文件可存本地磁盘/NAS，并在 DB 中存路径与时间码。

### 2.3 视频分析模块
- **输入**：同步后的视频帧，时间戳。
- **输出**：
  - 人/物体检测框、类别、置信度。
  - 同一物体的跟踪 ID（Re-ID/多目标跟踪）。
  - 人脸区域及表情标签、情绪评分。
- **实现建议**：
  - 目标检测：YOLOv8/YOLOv5n（轻量），OpenCV DNN 或 ONNXRuntime 推理。
  - 多目标跟踪：DeepSORT/ByteTrack，通过检测结果生成稳定 ID。
  - 表情与情绪：轻量人脸检测 (RetinaFace/MTCNN) + 表情分类模型（FER+，或自训练的小模型）。
  - 模块化接口：`detect(frame) -> boxes, classes`, `track(detections) -> tracks`, `analyze_emotion(face_crop) -> emotion`。

### 2.4 音频分析模块
- **输入**：音频片段、时间戳。
- **输出**：
  - 说话人分离与识别（与视频中人物 ID 对齐）。
  - 语音转文字（ASR）。
  - 关键词/主题/摘要与潜在语义标签。
- **实现建议**：
  - VAD 分段 + 说话人嵌入 (x-vectors/ECAPA-TDNN) + 说话人聚类/比对；若声纹与当前视频帧中的人匹配，则绑定对象 ID，否则标记“画外”。
  - ASR：使用 Whisper small/base 或 Kaldi/WeNet 小模型；离线推理为主。
  - NLP：使用中文关键词提取（TF-IDF/ TextRank）、摘要（TextRank/bert-base-chinese extractive），意图/语义标签可用零样本分类或规则标签。
  - 接口：`diarize(audio) -> segments with speaker_id`, `asr(segment) -> text`, `nlp(text) -> keywords, summary, tags`。

### 2.5 多模态对齐与时间轴索引
- **输入**：视频轨迹（对象 ID、时间区间）、音频说话人片段、ASR 文本。
- **输出**：
  - 时间轴：给定时间点，返回画面、音频、当前说话人文字、对应对象 ID。
  - 事件索引：关键词->时间区间的倒排索引，情绪/对象->时间区间索引。
- **实现**：
  - 按时间戳对齐：`track_id -> [t_start, t_end]`，`speaker_id -> [t_start, t_end]`。
  - 将 ASR 文本与时间码存储，形成可检索的“片段级”记录。

### 2.6 语音指令与检索模块
- **输入**：语音指令或文本查询。
- **输出**：匹配的时间片段列表（含关键词、时间码、预览缩略图）。
- **实现**：
  - 指令 ASR -> 解析关键词/意图。
  - 查询引擎：对摘要、关键词、情绪、对象标签建立全文索引（SQLite FTS5 / Elasticsearch 可选）。
  - 返回片段元数据，前端触发回放。

### 2.7 设备控制与播放器 UI 模块
- **输入**：硬件按钮事件、语音指令、触控/按键。
- **输出**：设备状态（录制/暂停/回看）、回放控制（播放、快进、回到主界面、标记时间点）。
- **实现**：
  - 嵌入式控制板（如树莓派/Jetson Nano）运行控制服务，监听 GPIO 按键/语音指令。
  - 前端播放器（Qt/Flutter/React Native/简单 Web 前端）读取数据库索引，调用本地媒体文件按时间码播放，叠加字幕与标签。

## 3. 系统架构（建议）
- **硬件层**：摄像头+麦克风模组 + IMU + 控制板（树莓派/Jetson）+ 可选云台/伺服。
- **系统层**：Linux + GStreamer/FFmpeg 采集与复用；CUDA/ARM NEON 加速；本地存储与网络同步接口。
- **服务层**：
  - 采集服务：负责录制、时间同步、文件分段、事件写库。
  - 视频分析服务：检测+跟踪+表情/情绪。
  - 音频分析服务：VAD+声纹+ASR+NLP。
  - 索引与检索服务：构建时间轴索引、全文搜索。
  - 控制与回放服务：响应按键/语音，调度录制或回放，前端播放器渲染。
- **数据流**：
  1. 采集服务输出 mp4/flv 与元数据 -> 存储与数据库。
  2. 分析服务监听新片段/流式帧 -> 生成检测/ASR/摘要结果 -> 写数据库。
  3. 检索服务根据查询返回时间片段 -> 播放器按时间码播放并叠加字幕/标签。

## 4. 硬件选型（经济、门槛低）
### 4.1 摄像与音频
- **树莓派摄像头 + 官方麦克风阵列**：
  - 树莓派 Camera Module 3 (广角版) 或低成本 USB 摄像头。
  - ReSpeaker 2-Mics/4-Mics Pi HAT：集成麦克风阵列，支持 VAD/远场拾音。
  - 优点：成本低、社区资源丰富、易集成；缺点：算力有限，需轻量模型或离线分段处理。
- **低成本 PTZ/云台**：
  - 两自由度舵机云台（如基于 MG995/SG90 伺服）+ IMU 数据闭环控制，实现随头转动。
  - 或使用便携稳定器（小型手持云台），通过控制接口同步角度。

### 4.2 处理与加速
- **树莓派 4B (4GB/8GB)**：可跑轻量 YOLO/Whisper small，适合原型；需散热与大容量存储。
- **NVIDIA Jetson Nano/Orin Nano**：更强 GPU，支持 TensorRT，提升实时性；成本略高但仍入门级。
- **存储**：64GB+ microSD 或 SATA/USB SSD；网络同步可选 Wi-Fi/以太网。

### 4.3 控制与按键
- **GPIO 按键/拨码**：实现开关、打标、暂停、回主界面等；
- **状态指示**：LED 显示录制/暂停；小尺寸触控屏可选（3.5"-5"）。

### 4.4 开发板选型、配置与使用要点
- **树莓派 4B（4GB/8GB，型号：RPI4-MODBP-4GB/8GB）**
  - 核心规格：BCM2711 四核 A72 1.5GHz，千兆网口，双 USB3，CSI 摄像头接口，支持 H.264/H.265 硬件编码。
  - 配置流程：刷写 Raspberry Pi OS（64-bit），`raspi-config` 中启用 CSI 摄像头与 I2C（用于 IMU）；安装 `ffmpeg`/`gstreamer` 采集驱动；接入 ReSpeaker 2/4 麦克风 HAT 后通过 `arecord -l` 验证声卡。
  - 采集示例：`ffmpeg -f v4l2 -i /dev/video0 -f alsa -i hw:1,0 -c:v h264_omx -c:a aac out.mp4` 可直接得到带硬编的 MP4 供后续分析。
- **NVIDIA Jetson Nano 4GB B01（P3450-0000） / Jetson Orin Nano 8GB（P3767-0000）**
  - 核心规格：CUDA GPU（128/1024 CUDA 核心），支持 TensorRT；CSI/USB 摄像头接口，NVENC/NVDEC 硬件编解码；40pin GPIO 兼容树莓派。
  - 配置流程：刷写 JetPack 镜像（包含 CUDA、TensorRT、gstreamer），通过 `sudo /usr/sbin/nvpmodel -m 0 && sudo jetson_clocks` 解锁性能；用 `v4l2-ctl --list-devices` 确认摄像头；`arecord -l` 查看麦克风；GPIO 可用 `Jetson.GPIO` 库监听按键。
  - 采集示例：`gst-launch-1.0 nvarguscamerasrc ! nvv4l2h264enc bitrate=8000000 ! h264parse ! matroskamux ! filesink location=out.mkv` 获得时间戳齐全的视频文件。
- **Orange Pi 5（RK3588S，8GB 型号：OPi5-8G，可选 4/16GB）**
  - 核心规格：8 核 CPU + NPU（6TOPS），USB3/PCIe，可跑轻量 YOLO/Whisper；CSI/HDMI 输入可选。
  - 配置流程：刷写官方 Debian/Ubuntu 镜像，启用 NPU 驱动（`rknn-toolkit-lite`），使用 `v4l2` + `ffmpeg`/`gstreamer` 获取视频；I2C/SPI 接 IMU，GPIO 接按键。
- **通用使用说明**
  - 供电与散热：Jetson/Orange Pi 建议 5V 4A 以上电源与主动散热，长时间录制需散热片+风扇；Raspberry Pi 可用 5V 3A PD 头。
  - 存储：优先 USB3/SSD；microSD 仅作系统盘，录像目录挂载到 SSD，减少掉帧。
  - 同步：通过统一时间源（`chrony`/NTP 或本地单调时钟）为采集、事件、分析结果写入同一时间戳，便于数据库索引。
  - 二次开发：所有板卡均支持 Python，`wearable_system` 中的接口可直接在设备上运行；摄像头/麦克风驱动与 GPIO 监听只需替换采集部分，其余分析/存储接口保持不变。

## 5. 关键流程设计
1. **录制启动**：硬件开机 -> 采集服务启动 -> 按键/语音指令进入录制 -> 视频/音频/姿态流开始写入，并在 DB 中插入录制会话记录。
2. **云台追踪**：IMU 读取用户头部朝向 -> PID 控制伺服/云台角度 -> 摄像头指向同步；可叠加基于人脸/主体的视觉跟踪辅助。
3. **实时/离线分析**：
   - 实时模式：轻量 YOLO + ByteTrack；Whisper small ASR；声纹比对。
   - 离线模式：录制完成后批量处理，减轻设备负载。
4. **时间轴/索引写入**：检测/ASR 结果带时间码写 DB；关键词/情绪/对象 ID 建索引；按钮打点记录为“标记事件”。
5. **回看与检索**：
   - 按钮打点回看：根据标记时间码快速定位文件并跳转播放。
   - 语音检索：将指令转文本 -> 关键词匹配 -> 返回片段列表 -> 播放器按时间码播放，叠加字幕与标签。

## 6. 数据库与接口示例
- **表设计（示意）**：
  - `sessions(id, start_time, end_time, device_state, file_path)`
  - `objects(id, session_id, track_id, class, bbox, t_start, t_end, emotion)`
  - `speakers(id, session_id, speaker_tag, t_start, t_end, is_offscreen)`
  - `asr_segments(id, session_id, speaker_id, t_start, t_end, text, keywords, summary)`
  - `events(id, session_id, t, type, payload)`
- **接口（示意）**：
  - `/control/start`, `/control/stop`, `/control/mark`, `/control/replay?t=...`
  - `/query?keyword=...` 返回时间片段和预览信息。

## 7. 可扩展与二次开发接口
- 模型替换：检测/ASR/声纹/表情模型均通过 ONNXRuntime/TensorRT 统一推理接口，便于更换。
- 插件化：分析服务通过消息队列（MQTT/ZeroMQ/Redis Stream）订阅帧或片段，新增算法只需订阅主题并写回 DB。
- 云同步：可增加文件同步/云端重识别与训练接口，保留本地 API 不变。

## 8. 实施与验证建议
- **阶段 1（原型）**：树莓派 + USB 摄像头 + 2-Mic HAT；离线批处理；实现录制、打点回看、基础检测与 ASR。
- **阶段 2（增强）**: 上云台+IMU，实时轻量检测与声纹，关键词检索；播放器叠加字幕/标签。
- **阶段 3（优化）**: Jetson + TensorRT 加速，情绪识别、全文索引、远程管理与 OTA 更新。

## 9. 关键风险与缓解
- **算力不足**：采用轻量模型或分段离线处理；支持外接 GPU/迁移至 Jetson。
- **同步漂移**：统一时钟源、周期性对齐时间戳；在封装容器中写入 timecode。
- **环境噪声**：使用麦克风阵列与 VAD/降噪；必要时手动标记说话人。
- **隐私合规**：本地存储与加密，用户授权，访问控制与日志记录。
