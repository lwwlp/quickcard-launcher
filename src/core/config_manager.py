import json
import os
import sys
from typing import Dict, Any, List

APP_VERSION = "1.77.0"

class ConfigManager:
    """管理应用程序配置和卡片的加载/保存。"""
    
    def __init__(self, config_path: str = None):
        if config_path is None:
            app_dir = os.path.dirname(os.path.abspath(sys.executable if getattr(sys, "frozen", False) else sys.argv[0]))
            config_path = os.path.join(app_dir, "config", "settings.json")
        self.config_path = config_path
        self.config_data = self._load_default_config()
        self.load_config()

    def _load_default_config(self) -> Dict[str, Any]:
        return {
            "app_version": APP_VERSION,
            "theme": "标准经典",
            "find_mouse_enabled": True,
            "cards": []
        }

    def load_config(self):
        """从文件加载配置。如果文件不存在，则使用默认值。"""
        if not os.path.exists(self.config_path):
            self.config_data = self._load_default_config()
            template_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "config.default.json")
            if getattr(sys, "frozen", False):
                template_path = os.path.join(os.path.dirname(sys.executable), "config.default.json")
            if os.path.isfile(template_path):
                try:
                    with open(template_path, "r", encoding="utf-8") as template_file:
                        template = json.load(template_file)
                    if isinstance(template, dict) and isinstance(template.get("cards"), list):
                        self.config_data.update(template)
                        self.config_data["app_version"] = APP_VERSION
                except (OSError, json.JSONDecodeError):
                    pass
            self.save_config()
            return
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                self.config_data = json.load(f)
            self.config_data["app_version"] = APP_VERSION
        except Exception as e:
            print(f"Error loading config: {e}")
            self.config_data = self._load_default_config()

    def save_config(self):
        """将当前配置保存到文件。"""
        os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                json.dump(self.config_data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"Error saving config: {e}")

    def get_cards(self) -> List[Dict[str, Any]]:
        return self.config_data.get("cards", [])

    def get_theme(self) -> str:
        return self.config_data.get("theme", "Standard Dark")

    def set_theme(self, theme_name: str):
        self.config_data["theme"] = theme_name
        self.save_config()

    def add_card(self, card_data: Dict[str, Any]):
        self.config_data["cards"].append(card_data)
        self.save_config()

    def update_card(self, card_id: str, new_data: Dict[str, Any]):
        cards = self.config_data.get("cards", [])
        for i, card in enumerate(cards):
            if card.get("id") == card_id:
                cards[i] = new_data
                break
        self.save_config()

    def delete_card(self, card_id: str):
        self.config_data["cards"] = [c for c in self.config_data.get("cards", []) if c.get("id") != card_id]
        self.save_config()

    def move_card(self, card_id: str, direction: int):
        """移动卡片位置。direction -1 为向前，1 为向后。"""
        cards = self.config_data.get("cards", [])
        index = next((i for i, c in enumerate(cards) if c.get("id") == card_id), -1)
        if index == -1:
            return
            
        new_index = index + direction
        if 0 <= new_index < len(cards):
            # 交换位置
            cards[index], cards[new_index] = cards[new_index], cards[index]
            self.save_config()

    def reorder_card(self, card_id: str, target_index: int):
        """将卡片移动到指定的目标索引位置。"""
        cards = self.config_data.get("cards", [])
        old_index = next((i for i, c in enumerate(cards) if c.get("id") == card_id), -1)
        if old_index == -1 or old_index == target_index:
            return
        target_index = max(0, min(target_index, len(cards) - 1))
        card = cards.pop(old_index)
        cards.insert(target_index, card)
        self.save_config()

    def get_find_mouse_enabled(self) -> bool:
        """获取是否开启找鼠标功能"""
        return self.config_data.get("find_mouse_enabled", True)

    def set_find_mouse_enabled(self, enabled: bool):
        """保存找鼠标功能的开启状态"""
        self.config_data["find_mouse_enabled"] = enabled
        self.save_config()
