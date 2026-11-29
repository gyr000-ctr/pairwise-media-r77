"""shadowjitter 核心 API（初始未实现，仅标准库）。"""


class ShadowJitter:
    def __init__(self, base):
        """构造"""
        raise NotImplementedError

    def offset(self, px, py, frame):
        """抖动偏移"""
        raise NotImplementedError

    def sequence(self, n):
        """序列"""
        raise NotImplementedError
