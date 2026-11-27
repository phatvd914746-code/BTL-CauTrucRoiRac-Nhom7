from dataclasses import dataclass
from typing import Dict, List, Tuple


@dataclass
class Dinh:
    id: int                  # id = 0 quy ước là ĐỈNH ẢO; 1..N là các đỉnh thật
    ten: str                 # Tên trạm (VD: "TBA Ben Luc", "Tram sac Km15")
    la_tram_bien_ap: bool    # True = Trạm biến áp (nguồn), False = Trạm sạc
    cong_suat: float         # kW: Công suất tối đa (nếu là TBA) hoặc công suất tiêu thụ (nếu là trạm sạc)


@dataclass
class Canh:
    u: int                   # Đỉnh đầu
    v: int                   # Đỉnh cuối
    chi_phi: float           # Trọng số: Chi phí kéo dây (triệu đồng)
    la_canh_ao: bool = False # True nếu là cạnh nối với đỉnh ảo (chi phí = 0)


class DoThi:
    def __init__(self):
        self.dinh: Dict[int, Dinh] = {}
        self.canh: List[Canh] = []

    def them_dinh(self, dinh: Dinh):
        self.dinh[dinh.id] = dinh

    def them_canh(self, canh: Canh):
        self.canh.append(canh)

    def lay_danh_sach_ke(self) -> Dict[int, List[Tuple[int, float, bool]]]:
        """Chuyển đổi sang danh sách kề phục vụ thuật toán Prim (Thành viên 4) và duyệt BFS/DFS."""
        adj: Dict[int, List[Tuple[int, float, bool]]] = {id_dinh: [] for id_dinh in self.dinh}
        for c in self.canh:
            adj[c.u].append((c.v, c.chi_phi, c.la_canh_ao))
            adj[c.v].append((c.u, c.chi_phi, c.la_canh_ao))
        return adj