# utils/i18n.py

class I18nManager:
    # 当前选中的语言代码
    current_lang = "zh_CN"

    # 语言名称映射
    AVAILABLE_LANGUAGES = {
        "简体中文": "zh_CN",
        "English": "en_US",
        "日本語": "ja_JP"
    }

    # 文本字典：key -> {lang_code: text}
    _TRANSLATIONS = {
        "window_title": {
            "zh_CN": "VRChairaSpeak V0.1 ",
            "en_US": "VRChairaSpeak V0.1",
            "ja_JP": "VRChairaSpeak V0.1"
        },
        "ui_lang_label": {
            "zh_CN": "界面语言:",
            "en_US": "UI Language:",
            "ja_JP": "表示言語:"
        },
        "api_key_label": {
            "zh_CN": "API Key:",
            "en_US": "API Key:",
            "ja_JP": "APIキー:"
        },
        "mic_label": {
            "zh_CN": "麦克风设备:",
            "en_US": "Microphone:",
            "ja_JP": "マイク:"
        },
        "source_lang_label": {
            "zh_CN": "源语言:",
            "en_US": "Source Lang:",
            "ja_JP": "元の言語:"
        },
        "target_lang_label": {
            "zh_CN": "目标语言:",
            "en_US": "Target Lang:",
            "ja_JP": "翻訳先言語:"
        },
        "btn_start": {
            "zh_CN": "开始",
            "en_US": "Start",
            "ja_JP": "開始"
        },
        "btn_stop": {
            "zh_CN": "停止",
            "en_US": "Stop",
            "ja_JP": "停止"
        },
        "status_stopped": {
            "zh_CN": "已停止",
            "en_US": "Stopped",
            "ja_JP": "停止しました"
        },
        "status_stopping": {
            "zh_CN": "正在停止...",
            "en_US": "Stopping...",
            "ja_JP": "停止中..."
        },
        "status_listening": {
            "zh_CN": "正在监听... ({})",
            "en_US": "Listening... ({})",
            "ja_JP": "聞いています... ({})"
        },
        "err_api_key": {
            "zh_CN": "请输入有效的灵积 API Key (sk-开头)",
            "en_US": "Please enter a valid API Key (starts with sk-)",
            "ja_JP": "有効なAPIキーを入力してください (sk-で始まる)"
        },
        "err_no_mic": {
            "zh_CN": "未找到可用的麦克风设备",
            "en_US": "No microphone found",
            "ja_JP": "マイクが見つかりません"
        },
        "err_title": {
            "zh_CN": "错误",
            "en_US": "Error",
            "ja_JP": "エラー"
        }
    }

    @classmethod
    def get(cls, key, *args):
        """获取翻译文本，支持格式化参数"""
        lang_dict = cls._TRANSLATIONS.get(key, {})
        text = lang_dict.get(cls.current_lang, lang_dict.get("zh_CN", key)) # 默认回退到中文或Key本身
        if args:
            return text.format(*args)
        return text

    @classmethod
    def set_language(cls, lang_code):
        if lang_code in cls.AVAILABLE_LANGUAGES.values():
            cls.current_lang = lang_code