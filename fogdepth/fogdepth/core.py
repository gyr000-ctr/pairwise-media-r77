"""fogdepth 核心 API（初始未实现，仅标准库）。"""


class FogDepth:
    def __init__(self, density, falloff):
        """构造"""
        raise NotImplementedError

    def transmittance(self, d, h):
        """透过率"""
        raise NotImplementedError

    def apply(self, rgb, d, h):
        """应用"""
        raise NotImplementedError
