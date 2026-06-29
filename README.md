# Agnes Video Generator

基于 [@lcy362/agnes-video-generator](https://github.com/lcy362/agnes-video-generator) 的增强版。

### 改进

- **多 API Key 轮询** — 支持 `AGNES_API_KEY`、`AGNES_API_KEY_2` ... `_N` 多个 Key 自动轮换，突破单 Key 限速限制。所有 API 调用共享全局令牌桶限速器，遇到 429 自动指数退避重试。
- **参考图归一化** — 上传的参考图自动缩放+填充到视频尺寸，输出 JPEG quality 90，体积减小 5-10 倍，减少 API 传输开销。

## 快速开始

```bash
git clone https://github.com/revolution-7/agnes-video-generator.git
cd agnes-video-generator

# macOS / Linux
./start.sh

# Windows
start.bat
```

从 [Agnes AI](https://platform.agnes-ai.com) 获取免费 API Key：

```bash
export AGNES_API_KEY="your-api-key"
# 可选：多 Key 轮询
export AGNES_API_KEY_2="your-second-key"
```

## License

MIT — 详见 [LICENSE](./LICENSE)。

*Forked from [lcy362/agnes-video-generator](https://github.com/lcy362/agnes-video-generator) by [@lcy362](https://github.com/lcy362).*
