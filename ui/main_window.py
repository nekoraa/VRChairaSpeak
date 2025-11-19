# ui/main_window.py

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QComboBox, QPushButton, QTextEdit, QMessageBox)
from PyQt6.QtCore import QThread, Qt
from PyQt6.QtGui import QPalette, QColor, QIcon

# 导入配置常量
from config import SUPPORTED_SOURCE_LANGUAGES, SUPPORTED_TARGET_LANGUAGES, SAMPLE_RATE
# 导入后台服务逻辑
from services.audio_service import Worker, AudioHelper
# 导入工具类：配置管理和国际化
from utils.settings_manager import SettingsManager
from utils.i18n import I18nManager  # <--- 导入 I18n 管理器


class MainWindow(QWidget):
    """
    主窗口类，继承自 QWidget。
    负责界面的显示、用户交互以及与后台工作线程（Worker）的通信。
    """

    def __init__(self):
        super().__init__()
        # 初始化线程和工作对象的变量
        self.worker_thread = None
        self.worker = None

        # 1. 先加载配置文件，确定界面显示的语言
        # 在界面初始化之前加载语言设置，防止界面先显示中文再闪烁变成英文
        self.saved_settings = SettingsManager.load_settings()
        saved_lang = self.saved_settings.get('ui_language', 'zh_CN')
        I18nManager.set_language(saved_lang)

        # 初始化界面布局和组件
        self.init_ui()
        # 将保存的设置（如API Key、上次选择的麦克风）填入界面控件
        self.load_settings_to_ui()

    def init_ui(self):
        """初始化用户界面布局和所有控件"""
        # 设置窗口位置和大小 (x, y, width, height)
        # 移除原先的 setWindowTitle，统一放到 retranslate_ui 中动态设置
        self.setGeometry(200, 200, 600, 500)  # 稍微加高一点，以容纳更多控件

        # 主布局，垂直排列
        main_layout = QVBoxLayout()
        # 设置区域的子布局
        settings_layout = QVBoxLayout()

        # --- 0. 界面语言选择区域 (新增功能) ---
        ui_lang_layout = QHBoxLayout()
        self.label_ui_lang = QLabel()  # 标签文本稍后在 retranslate_ui 中设置
        self.ui_lang_combo = QComboBox()

        # 遍历 I18nManager 中的可用语言列表并填充下拉框
        # name 是显示名称 (如 "English"), code 是语言代码 (如 "en_US")
        for name, code in I18nManager.AVAILABLE_LANGUAGES.items():
            self.ui_lang_combo.addItem(name, code)

        # 根据当前的语言代码，选中下拉框对应的项
        index = self.ui_lang_combo.findData(I18nManager.current_lang)
        if index >= 0:
            self.ui_lang_combo.setCurrentIndex(index)

        # 连接信号：当下拉框选项改变时触发 on_ui_language_changed
        self.ui_lang_combo.currentIndexChanged.connect(self.on_ui_language_changed)

        ui_lang_layout.addWidget(self.label_ui_lang)
        ui_lang_layout.addWidget(self.ui_lang_combo)
        settings_layout.addLayout(ui_lang_layout)

        # --- 1. API Key 输入区域 ---
        api_layout = QHBoxLayout()
        self.label_api = QLabel()
        self.api_key_input = QLineEdit()
        # 设置输入模式为 Password，隐藏真实的 Key 内容，保护隐私
        self.api_key_input.setEchoMode(QLineEdit.EchoMode.Password)
        api_layout.addWidget(self.label_api)
        api_layout.addWidget(self.api_key_input)
        settings_layout.addLayout(api_layout)

        # --- 2. 麦克风选择区域 ---
        mic_layout = QHBoxLayout()
        self.label_mic = QLabel()
        self.mic_combo = QComboBox()
        # 调用辅助函数刷新并填充麦克风列表
        self.refresh_mic_list()
        mic_layout.addWidget(self.label_mic)
        mic_layout.addWidget(self.mic_combo)
        settings_layout.addLayout(mic_layout)

        # --- 3. 翻译源语言/目标语言选择区域 ---
        lang_layout = QHBoxLayout()

        # 源语言
        self.label_src = QLabel()
        self.source_lang_combo = QComboBox()
        # 这里为了演示简单，翻译选项本身的文字（如“中文”）暂时保持 config.py 里的原样
        # 如果连这里也要翻译，需要把 config.py 的字典 key 也做成 I18n key
        self.source_lang_combo.addItems(SUPPORTED_SOURCE_LANGUAGES.keys())
        lang_layout.addWidget(self.label_src)
        lang_layout.addWidget(self.source_lang_combo)

        # 添加间距，使界面不那么拥挤
        lang_layout.addSpacing(20)

        # 目标语言
        self.label_tgt = QLabel()
        self.target_lang_combo = QComboBox()
        self.target_lang_combo.addItems(SUPPORTED_TARGET_LANGUAGES.keys())
        lang_layout.addWidget(self.label_tgt)
        lang_layout.addWidget(self.target_lang_combo)
        settings_layout.addLayout(lang_layout)

        # 将设置区域添加到主布局
        main_layout.addLayout(settings_layout)

        # --- 4. 控制按钮区域 (开始/停止) ---
        control_layout = QHBoxLayout()
        self.start_button = QPushButton()
        self.stop_button = QPushButton()
        # 初始状态下，“停止”按钮不可用
        self.stop_button.setEnabled(False)
        control_layout.addWidget(self.start_button)
        control_layout.addWidget(self.stop_button)
        main_layout.addLayout(control_layout)

        # --- 5. 结果显示区域 (文本框) ---
        self.result_display = QTextEdit()
        self.result_display.setReadOnly(True)  # 设置为只读，用户不可编辑

        # 设置暗色主题背景和浅色文字
        palette = self.result_display.palette()
        palette.setColor(QPalette.ColorRole.Base, QColor(20, 20, 20))
        palette.setColor(QPalette.ColorRole.Text, QColor(240, 240, 240))
        self.result_display.setPalette(palette)
        # 设置字体大小和内边距
        self.result_display.setStyleSheet("font-size: 30px; padding: 10px;")
        main_layout.addWidget(self.result_display)

        # --- 6. 状态栏 (底部右下角) ---
        self.status_label = QLabel()
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        main_layout.addWidget(self.status_label)

        #设置图标
        self.setWindowIcon(QIcon('img/logo/Untitled.png'))

        # 应用主布局
        self.setLayout(main_layout)

        # --- 初始化文本显示 ---
        # 调用此方法根据当前语言设置所有标签和按钮的文字
        self.retranslate_ui()

        # --- 连接信号与槽 (事件处理) ---
        self.start_button.clicked.connect(self.start_translation)
        self.stop_button.clicked.connect(self.stop_translation)

        # 设置变更自动保存功能
        # 当用户修改任何配置时，自动触发 save_settings_from_ui
        self.api_key_input.textChanged.connect(self.save_settings_from_ui)
        self.mic_combo.currentIndexChanged.connect(self.save_settings_from_ui)
        self.source_lang_combo.currentIndexChanged.connect(self.save_settings_from_ui)
        self.target_lang_combo.currentIndexChanged.connect(self.save_settings_from_ui)

    def retranslate_ui(self):
        """
        核心方法：刷新所有界面文本。
        当切换语言时，或者程序启动时调用此方法。
        它从 I18nManager 获取对应语言的字符串。
        """
        self.setWindowTitle(I18nManager.get("window_title"))
        self.label_ui_lang.setText(I18nManager.get("ui_lang_label"))
        self.label_api.setText(I18nManager.get("api_key_label"))
        self.label_mic.setText(I18nManager.get("mic_label"))
        self.label_src.setText(I18nManager.get("source_lang_label"))
        self.label_tgt.setText(I18nManager.get("target_lang_label"))
        self.start_button.setText(I18nManager.get("btn_start"))
        self.stop_button.setText(I18nManager.get("btn_stop"))

        # 状态栏稍微特殊：如果正在运行，状态栏显示的是动态内容（如"正在监听..."），
        # 我们不想用静态的 "已停止" 覆盖掉它。
        if not self.worker or not self.worker.is_running:
            self.status_label.setText(I18nManager.get("status_stopped"))

    def on_ui_language_changed(self, index):
        """
        槽函数：当用户在下拉框选择新语言时触发。
        """
        # 获取选中项绑定的语言代码 (如 "en_US")
        lang_code = self.ui_lang_combo.itemData(index)
        # 更新 I18n 管理器的当前语言
        I18nManager.set_language(lang_code)
        # 立即刷新界面文本
        self.retranslate_ui()
        # 立即保存设置，以便下次打开软件时记住选择
        self.save_settings_from_ui()

    def refresh_mic_list(self):
        """获取系统麦克风列表并填入下拉框"""
        self.mic_combo.clear()
        # AudioHelper.get_input_devices() 返回一个字典 {设备名: 索引}
        devices = AudioHelper.get_input_devices()
        for name, index in devices.items():
            self.mic_combo.addItem(name, index)

    def start_translation(self):
        """点击开始按钮的逻辑"""
        # 1. 获取并校验 API Key
        api_key = self.api_key_input.text()
        if not api_key or not api_key.startswith("sk-"):
            QMessageBox.warning(self, I18nManager.get("err_title"), I18nManager.get("err_api_key"))
            return

        # 2. 校验麦克风
        if self.mic_combo.count() == 0:
            QMessageBox.warning(self, I18nManager.get("err_title"), I18nManager.get("err_no_mic"))
            return

        # 3. 打包设置参数，准备传递给后台 Worker
        settings = {
            'api_key': api_key,
            'mic_index': self.mic_combo.currentData(),  # 获取选中的麦克风索引
            'mic_name': self.mic_combo.currentText(),  # 获取麦克风名称
            # 从 config 中映射中文名称到 API 代码 (如 "中文" -> "zh")
            'source_lang_code': SUPPORTED_SOURCE_LANGUAGES[self.source_lang_combo.currentText()],
            'target_lang_code': SUPPORTED_TARGET_LANGUAGES[self.target_lang_combo.currentText()],
            'sample_rate': SAMPLE_RATE
        }

        # 4. 创建线程和 Worker
        self.worker_thread = QThread()  # 创建一个新的 QThread
        self.worker = Worker(settings)  # 创建业务逻辑 Worker 对象
        self.worker.moveToThread(self.worker_thread)  # 将 Worker 移动到新线程中执行

        # 5. 连接线程信号
        # 线程启动时 -> 运行 worker.run
        self.worker_thread.started.connect(self.worker.run)
        # Worker 完成清理后 -> 运行 on_worker_finished
        self.worker.finished.connect(self.on_worker_finished)
        # 收到翻译文本 -> 更新 UI 文本框
        self.worker.translation_update.connect(self.update_result_text)
        # 收到状态更新 -> 更新状态栏
        self.worker.status_update.connect(self.update_status)
        # 发生错误 -> 弹窗提示
        self.worker.error_occurred.connect(self.show_error)

        # 6. 启动线程
        self.worker_thread.start()

        # 7. 更新 UI 状态
        self.start_button.setEnabled(False)  # 禁用开始按钮
        self.stop_button.setEnabled(True)  # 启用停止按钮
        self.set_settings_enabled(False)  # 锁定设置选项
        self.result_display.clear()  # 清空结果显示区

    def stop_translation(self):
        """点击停止按钮的逻辑"""
        if self.worker:
            self.status_label.setText(I18nManager.get("status_stopping"))
            self.stop_button.setEnabled(False)  # 防止重复点击
            self.worker.stop()  # 发送停止信号给 Worker，Worker 会结束循环并清理资源

    def on_worker_finished(self):
        """
        当后台线程完全结束并清理完资源后触发。
        负责恢复 UI 状态和清理线程对象。
        """
        # 清理线程对象
        if self.worker_thread:
            self.worker_thread.quit()  # 请求线程退出
            self.worker_thread.wait()  # 等待线程真正退出 (阻塞直到结束)
            self.worker_thread.deleteLater()  # 标记删除，释放内存
            self.worker_thread = None

        # 清理 Worker 对象
        if self.worker:
            self.worker.deleteLater()
            self.worker = None

        # 恢复按钮状态
        self.start_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        # 解锁设置选项
        self.set_settings_enabled(True)
        self.status_label.setText(I18nManager.get("status_stopped"))

    def set_settings_enabled(self, enabled):
        """辅助函数：批量启用或禁用设置控件"""
        self.api_key_input.setEnabled(enabled)
        self.mic_combo.setEnabled(enabled)
        self.source_lang_combo.setEnabled(enabled)
        self.target_lang_combo.setEnabled(enabled)
        self.ui_lang_combo.setEnabled(enabled)  # 运行时也可以禁用切换语言，防止逻辑混乱

    def update_result_text(self, text):
        """
        槽函数：接收 Worker 发来的翻译文本并显示。
        """
        self.result_display.setText(text)
        # 自动滚动到底部，确保看到最新内容
        self.result_display.moveCursor(self.result_display.textCursor().MoveOperation.End)

    def update_status(self, status_text):
        """
        槽函数：更新底部状态栏。
        这里包含了一个简单的逻辑来处理国际化。
        """
        # 如果是 Worker 传来的动态文本，我们直接显示（Worker里也可以改造成传key，这里简化处理）
        # 为了简单，我们在 Worker 里用到了 "正在监听... (mic_name)"
        # 下面的逻辑尝试提取括号里的麦克风名字，并使用 I18nManager 进行格式化
        if "监听" in status_text or "Listening" in status_text:
            # 提取麦克风名称 (简单的字符串切割)
            mic_name = status_text.split("(")[-1].replace(")", "")
            self.status_label.setText(I18nManager.get("status_listening", mic_name))
        else:
            # 其他状态直接显示
            self.status_label.setText(status_text)

    def show_error(self, message):
        """槽函数：显示错误信息"""
        # 过滤掉用户主动停止时可能产生的“错误”（有时停止流会被视为异常）
        if "停止" not in message and "Stop" not in message:
            QMessageBox.critical(self, I18nManager.get("err_title"), message)

        self.status_label.setText(f"{I18nManager.get('err_title')}: {message}")

        # 如果出错时 Worker 还在运行，尝试停止它
        if self.worker and self.worker.is_running:
            self.stop_translation()
        else:
            # 如果 Worker 没跑起来（比如初始化失败），手动复位 UI
            self.on_worker_finished()

    def save_settings_from_ui(self):
        """将当前 UI 上的所有设置保存到配置文件"""
        data = {
            'api_key': self.api_key_input.text(),
            'mic_index': str(self.mic_combo.currentIndex()),
            'source_lang_index': str(self.source_lang_combo.currentIndex()),
            'target_lang_index': str(self.target_lang_combo.currentIndex()),
            'ui_language': self.ui_lang_combo.currentData()  # 保存语言代码 (en_US/zh_CN)
        }
        SettingsManager.save_settings(data)

    def load_settings_to_ui(self):
        """从配置文件读取设置并填入 UI"""
        # 注意：语言已经在 __init__ 开头加载并应用过了，这里主要处理其他控件
        settings = self.saved_settings  # 复用 __init__ 里读到的数据

        self.api_key_input.setText(settings.get('api_key', ''))

        # 恢复麦克风选择
        if 'mic_index' in settings:
            idx = int(settings['mic_index'])
            # 只有当索引有效时才设置，防止设备变动导致越界
            if idx < self.mic_combo.count(): self.mic_combo.setCurrentIndex(idx)

        # 恢复源语言选择
        if 'source_lang_index' in settings:
            idx = int(settings['source_lang_index'])
            if idx < self.source_lang_combo.count(): self.source_lang_combo.setCurrentIndex(idx)

        # 恢复目标语言选择
        if 'target_lang_index' in settings:
            idx = int(settings['target_lang_index'])
            if idx < self.target_lang_combo.count(): self.target_lang_combo.setCurrentIndex(idx)