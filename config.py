# config.py

# --- VRChat OSC 设置 ---
VRC_IP = "127.0.0.1"
VRC_PORT = 9000
CHATBOX_ADDRESS = "/chatbox/input"

# --- 配置文件路径 ---
CONFIG_FILE = 'config.ini'

# --- 语言支持 ---
SUPPORTED_SOURCE_LANGUAGES = {
    "自动检测": "auto", "中文": "zh", "英文": "en", "日语": "ja", "韩语": "ko",
    "粤语": "yue", "德语": "de", "法语": "fr", "俄语": "ru", "西班牙语": "es",
    "意大利语": "it", "葡萄牙语": "pt", "印尼语": "id", "阿拉伯语": "ar", "泰语": "th"
}

SUPPORTED_TARGET_LANGUAGES = {
    "中文": "zh", "英文": "en", "日语": "ja", "韩语": "ko", "粤语": "yue",
    "德语": "de", "法语": "fr", "俄语": "ru", "西班牙语": "es", "意大利语": "it",
    "葡萄牙语": "pt", "印尼语": "id", "阿拉伯语": "ar", "泰语": "th", "印地语": "hi",
    "丹麦语": "da", "乌尔都语": "ur", "土耳其语": "tr", "荷兰语": "nl", "马来语": "ms", "越南语": "vi"
}

# --- 音频设置 ---
SAMPLE_RATE = 16000