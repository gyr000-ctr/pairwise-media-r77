"""lightflicker 核心 API（初始未实现，仅标准库）。"""


class LightFlicker:
    def __init__(self, base, amp, seed):
        """构造"""
        raise NotImplementedError

    def intensity(self, t):
        """强度"""
        raise NotImplementedError

    def half_life(self, hl):
        """半衰期设置"""
        raise NotImplementedError
