from abc import ABC, abstractmethod
from typing import Dict, Any, Optional
from PyQt6.QtWidgets import QWidget

class BaseCardAction(ABC):
    """卡片动作抽象基类。所有新功能（如打开网页、运行脚本）都必须实现此接口。"""
    
    @abstractmethod
    def get_type_name(self) -> str:
        """返回插件类型的唯一标识符，例如 'folder', 'file', 'url'。"""
        pass
    
    @abstractmethod
    def execute(self, payload: Dict[str, Any], parent: Optional[QWidget] = None) -> bool:
        """
        执行具体的动作逻辑。
        :param payload: 从配置文件中读取的数据负载。
        :param parent: 父窗口，用于弹窗定位和置顶。
        :return: 执行是否成功。
        """
        pass

    @abstractmethod
    def get_config_widget(self, current_payload: Optional[Dict[str, Any]] = None) -> QWidget:
        """
        返回用于添加/编辑该类型卡片时的特定配置 UI 界面。
        :param current_payload: 如果是编辑模式，传入当前的数据用于填充 UI。
        :return: 一个 QWidget 或其子类。
        """
        pass

    @abstractmethod
    def get_payload_from_widget(self, widget: QWidget) -> Dict[str, Any]:
        """从配置 UI 中提取数据，用于保存到配置文件。"""
        pass
