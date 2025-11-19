# utils/settings_manager.py
import configparser
import os
from config import CONFIG_FILE


class SettingsManager:
    @staticmethod
    def save_settings(data: dict):
        config = configparser.ConfigParser()
        config['SETTINGS'] = data
        with open(CONFIG_FILE, 'w', encoding='utf-8') as configfile:
            config.write(configfile)

    @staticmethod
    def load_settings():
        if not os.path.exists(CONFIG_FILE):
            return {}

        config = configparser.ConfigParser()
        try:
            config.read(CONFIG_FILE, encoding='utf-8')
            if 'SETTINGS' in config:
                return dict(config['SETTINGS'])
        except Exception as e:
            print(f"读取配置失败: {e}")
        return {}