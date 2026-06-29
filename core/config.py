"""
core/config.py — Agnes Video Generator v2.0 配置模块

包含 API Key 管理、工作目录、音频/字幕默认配置工厂函数。
"""

import json
import logging
import os

from models.task import AudioConfig, SubtitleConfig, SubtitleStyle

logger = logging.getLogger(__name__)

CONFIG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".agnes_config")
CONFIG_FILE = os.path.join(CONFIG_DIR, "config.json")

# 项目根目录
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def font_dir() -> str:
    """返回项目内置字体目录。"""
    return os.path.join(_PROJECT_ROOT, "resource", "fonts")


# 默认中文字体文件名（需位于 resource/fonts/ 下）
DEFAULT_CHINESE_FONT = "STHeitiMedium.ttc"

# 不支持 CJK 字符的常见字体名（用于向后兼容旧任务）
# 这些字体在 moviepy/pillow TextClip 中无法正确渲染中文，
# 检测到后自动回退到 DEFAULT_CHINESE_FONT。
_NON_CJK_FONTS = frozenset({
    "arial", "arial bold", "arial italic", "arial black",
    "helvetica", "times", "times new roman", "courier",
    "courier new", "verdana", "tahoma", "georgia", "trebuchet ms",
    "impact", "comic sans ms", "lucida console",
})


def resolve_font_path(font: str) -> str:
    """将字体名称解析为 moviepy TextClip 可用的路径。

    优先级：
    1. 绝对路径且文件存在 → 直接返回
    2. 文件名（含扩展名）→ 在 resource/fonts/ 目录下查找
    3. 已知的非 CJK 字体名 → 回退到 DEFAULT_CHINESE_FONT（兼容旧任务）
    4. 其他系统字体名 → 直接返回
    """
    # 已经是绝对路径，直接返回
    if os.path.isabs(font) and os.path.exists(font):
        return font

    # 看起来像文件名（含扩展名），尝试在项目字体目录查找
    if "." in font and "/" not in font and "\\" not in font:
        candidate = os.path.join(font_dir(), font)
        if os.path.exists(candidate):
            return candidate

    # 检查是否为已知的非 CJK 字体（向后兼容：旧任务的 font 可能仍为 "Arial"）
    if font.strip().lower() in _NON_CJK_FONTS:
        fallback = os.path.join(font_dir(), DEFAULT_CHINESE_FONT)
        if os.path.exists(fallback):
            logger.warning(
                f"Font '{font}' does not support CJK characters, "
                f"falling back to {DEFAULT_CHINESE_FONT}"
            )
            return fallback

    # 当作系统字体名称返回
    return font


# ═══════════════════════════════════════════════════
# API Key 管理（v3.0 支持多 Key，AGNES_API_KEY + AGNES_API_KEY_2~_N）
# ═══════════════════════════════════════════════════


def _ensure_config_dir():
    os.makedirs(CONFIG_DIR, exist_ok=True)
    try:
        os.chmod(CONFIG_DIR, 0o700)
    except OSError:
        pass


def load_config() -> dict:
    _ensure_config_dir()
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_config(config: dict):
    _ensure_config_dir()
    tmp_path = CONFIG_FILE + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    try:
        os.chmod(tmp_path, 0o600)
    except OSError:
        pass
    os.replace(tmp_path, CONFIG_FILE)


def _load_dotenv() -> dict[str, str]:
    """读取项目根目录下的 .env 文件（标准 KEY=VALUE 格式）。"""
    dotenv_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".env")
    if not os.path.exists(dotenv_path):
        return {}
    result = {}
    try:
        with open(dotenv_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, _, val = line.partition("=")
                key = key.strip()
                val = val.strip().strip("\"'")
                if key:
                    result[key] = val
    except OSError:
        pass
    return result


def get_api_keys() -> list[str]:
    """返回所有可用 API Key。

    优先级：
    0. .env 文件中 AGNES_API_KEY, AGNES_API_KEY_2 ... _N
    1. 环境变量 AGNES_API_KEY, AGNES_API_KEY_2 ... _N（覆盖 .env）
    2. 配置文件中的 api_keys 列表
    3. 旧 config api_key 字段（向后兼容）
    """
    keys = []
    # 0. 从 .env 文件读取
    dotenv = _load_dotenv()
    for i in range(1, 100):
        var = "AGNES_API_KEY" if i == 1 else f"AGNES_API_KEY_{i}"
        val = dotenv.get(var, "").strip()
        if val:
            keys.append(val)
        elif i > 1:
            break

    # 1. 环境变量覆盖 .env
    for i in range(1, 100):
        var = "AGNES_API_KEY" if i == 1 else f"AGNES_API_KEY_{i}"
        val = os.environ.get(var, "").strip()
        if val:
            if i <= len(keys):
                keys[i - 1] = val
            else:
                keys.append(val)
        elif i > 1:
            break

    if keys:
        return keys
    # 2. 配置文件
    config = load_config()
    keys = config.get("api_keys", [])
    if keys:
        return keys
    # 3. 向后兼容：旧 api_key 字段
    old = config.get("api_key", "")
    if old:
        keys = [old]
        save_config({**config, "api_keys": keys, "api_key": None})
        return keys
    return []


def set_api_keys(keys: list[str]):
    """保存 API Key 列表到配置文件。"""
    config = load_config()
    config["api_keys"] = keys
    config.pop("api_key", None)
    save_config(config)


def add_api_keys(new_keys: list[str]):
    """追加新的 API Key（去重）。"""
    existing = get_api_keys()
    seen = set(existing)
    for k in new_keys:
        k = k.strip()
        if k and k not in seen:
            existing.append(k)
            seen.add(k)
    set_api_keys(existing)


def delete_api_keys() -> bool:
    """清空配置文件中的所有 API Key。

    Returns:
        True if keys were removed, False if none existed.
    """
    config = load_config()
    had = "api_keys" in config or "api_key" in config
    config.pop("api_keys", None)
    config.pop("api_key", None)
    if had:
        save_config(config)
    return had


def get_api_key() -> str:
    """返回第一个可用的 API Key（向后兼容）。"""
    keys = get_api_keys()
    return keys[0] if keys else ""


def get_api_key_source() -> str:
    """Return the source of the current API key.

    Returns:
        'dotenv' if from .env file,
        'env' if from environment variable,
        'config' if from the config file,
        'none' if no key is configured.
    """
    dotenv = _load_dotenv()
    for i in range(1, 100):
        var = "AGNES_API_KEY" if i == 1 else f"AGNES_API_KEY_{i}"
        if os.environ.get(var, ""):
            return "env"
        elif dotenv.get(var, ""):
            return "dotenv"
        elif i > 1:
            break
    config = load_config()
    if config.get("api_keys") or config.get("api_key"):
        return "config"
    return "none"


def get_api_key_count() -> int:
    """返回已配置的 API Key 数量。"""
    return len(get_api_keys())


# ═══════════════════════════════════════════════════
# 工作目录管理（多工作目录，同时仅一个 active）
# ═══════════════════════════════════════════════════

# 回归测试专用工作目录环境变量名
REGRESSION_WORKING_DIR_ENV = "AGNES_REGRESSION_WORKING_DIR"

# 默认工作目录的固定名称标识
DEFAULT_WORKSPACE_NAME = "默认空间"


def _default_working_dir() -> str:
    """默认工作目录（项目根目录下的 .working_dir）。"""
    return os.path.join(_PROJECT_ROOT, ".working_dir")


def _default_workspace_entry() -> dict:
    """返回默认工作目录条目。"""
    return {"path": _default_working_dir(), "name": DEFAULT_WORKSPACE_NAME, "is_default": True}


def get_working_dir() -> str:
    """返回当前激活的工作目录。

    优先级：
    1. 环境变量 AGNES_REGRESSION_WORKING_DIR（回归测试专用空间，最高优先级）
    2. 配置文件中的 active_workspace
    3. 默认 .working_dir
    """
    env_dir = os.environ.get(REGRESSION_WORKING_DIR_ENV, "")
    if env_dir:
        return env_dir
    config = load_config()
    active = config.get("active_workspace", "")
    if active:
        return active
    return _default_working_dir()


def get_workspaces() -> list:
    """返回所有已配置的工作目录列表（含默认空间，始终排在首位）。

    Returns:
        [{"path": "...", "name": "...", "is_default": bool}, ...]
    """
    config = load_config()
    user_workspaces = config.get("workspaces", [])
    default_path = _default_working_dir()
    filtered = [ws for ws in user_workspaces if os.path.abspath(ws.get("path", "")) != default_path]
    return [_default_workspace_entry()] + filtered


def add_workspace(path: str, name: str = "") -> dict:
    """添加一个工作目录。若路径已存在则更新名称。

    Returns:
        添加后的工作目录条目
    """
    path = os.path.abspath(path)
    config = load_config()
    workspaces = config.get("workspaces", [])
    for ws in workspaces:
        if os.path.abspath(ws.get("path", "")) == path:
            if name:
                ws["name"] = name
            save_config(config)
            return ws
    entry = {"path": path, "name": name or os.path.basename(path) or path}
    workspaces.append(entry)
    config["workspaces"] = workspaces
    if not config.get("active_workspace"):
        config["active_workspace"] = path
    save_config(config)
    return entry


def remove_workspace(path: str) -> bool:
    """移除一个工作目录。默认空间不可移除。

    若移除的是当前激活项，则激活默认空间。

    Returns:
        True if removed, False if not found or is default
    """
    path = os.path.abspath(path)
    if path == _default_working_dir():
        return False
    config = load_config()
    workspaces = config.get("workspaces", [])
    new_list = [ws for ws in workspaces if os.path.abspath(ws.get("path", "")) != path]
    if len(new_list) == len(workspaces):
        return False
    config["workspaces"] = new_list
    if os.path.abspath(config.get("active_workspace", "")) == path:
        config.pop("active_workspace", None)
    save_config(config)
    return True


def get_active_workspace() -> str:
    """返回当前激活的工作目录路径。"""
    return get_working_dir()


def set_active_workspace(path: str) -> str:
    """设置当前激活的工作目录。路径必须已在列表中（含默认空间）。

    Returns:
        激活的工作目录路径

    Raises:
        ValueError: 路径不在已配置列表中
    """
    path = os.path.abspath(path)
    valid_paths = [os.path.abspath(ws.get("path", "")) for ws in get_workspaces()]
    if path not in valid_paths:
        raise ValueError(f"工作目录未配置: {path}")
    config = load_config()
    if path == _default_working_dir():
        config.pop("active_workspace", None)
    else:
        config["active_workspace"] = path
    save_config(config)
    return path


# ═══════════════════════════════════════════════════
# v2.0 新增：音频 / 字幕默认配置
# ═══════════════════════════════════════════════════

# D3：默认语音角色
DEFAULT_VOICE = "zh-CN-XiaoxiaoNeural"

# D3：可选中文语音角色列表
AVAILABLE_VOICES = [
    {"id": "zh-CN-XiaoxiaoNeural", "label": "Xiaoxiao（温柔女声）"},
    {"id": "zh-CN-YunyangNeural", "label": "Yunyang（沉稳男声）"},
    {"id": "zh-CN-XiaoyiNeural", "label": "Xiaoyi（活泼女声）"},
    {"id": "zh-CN-YunxiNeural", "label": "Yunxi（年轻男声）"},
]


def get_default_subtitle_style() -> SubtitleStyle:
    """返回默认字幕样式配置（D4）。"""
    return SubtitleStyle(
        font=DEFAULT_CHINESE_FONT,
        color="white",
        position=("center", "bottom-80"),
        fontsize=48,
        stroke_color="black",
        stroke_width=2,
        bg_color=(0, 0, 0, 128),
    )


def get_default_subtitle_config() -> SubtitleConfig:
    """返回默认字幕配置（v3.0 独立配置）。"""
    return SubtitleConfig(
        enabled=True,
        style=get_default_subtitle_style(),
    )


def get_default_audio_config() -> AudioConfig:
    """返回默认音频配置（D3）。"""
    return AudioConfig(
        enabled=True,
        voice=DEFAULT_VOICE,
        rate="+0%",
    )


# ═══════════════════════════════════════════════════
# 视频参数预设（D7）
# ═══════════════════════════════════════════════════

VIDEO_RESOLUTION_PRESETS = {
    "portrait": {"width": 768, "height": 1152, "label": "竖屏 9:16"},
    "landscape": {"width": 1152, "height": 768, "label": "横屏 16:9"},
    "square": {"width": 1024, "height": 1024, "label": "方形 1:1"},
}

# 时长 → (num_frames, frame_rate) 映射
DURATION_FRAME_MAP = {
    5: (121, 24),
    10: (241, 24),
    15: (361, 24),
    18: (441, 24),
    20: (441, 22),
}
