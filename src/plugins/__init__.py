from .card_implementations import FolderCardAction, FileCardAction, URLCardAction, CombinationCardAction

# 插件注册字典，主程序通过此字典动态获取插件实例
PLUGINS = {
    "folder": FolderCardAction(),
    "file": FileCardAction(),
    "url": URLCardAction(),
    "combination": CombinationCardAction()
}

# UI labels are localized while these stable identifiers remain in saved card data.
PLUGIN_LABELS = {
    "folder": "文件夹",
    "file": "文件",
    "url": "网址",
    "combination": "组合卡片",
}
