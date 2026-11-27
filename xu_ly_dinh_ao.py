import copy
from collections import deque
from typing import Dict, List
from models import Canh, Dinh, DoThi


def tao_do_thi_co_dinh_ao(do_thi_goc: DoThi) -> DoThi:
    """
    Thêm đỉnh ảo (id = 0) đại diện cho lưới điện quốc gia,
    nối với tất cả trạm biến áp bằng cạnh có chi phí = 0.
    """
    dt_moi = copy.deepcopy(do_thi_goc)

    # 1. Tạo đỉnh ảo id = 0
    dinh_ao = Dinh(id=0, ten="Luoi dien quoc gia (Dinh ao)", la_tram_bien_ap=False, cong_suat=0.0)
    dt_moi.them_dinh(dinh_ao)

    # 2. Nối đỉnh ảo tới mọi trạm biến áp hiện có với trọng số 0
    for id_dinh, thong_tin in do_thi_goc.dinh.items():
        if thong_tin.la_tram_bien_ap:
            dt_moi.them_canh(Canh(u=0, v=id_dinh, chi_phi=0.0, la_canh_ao=True))

    return dt_moi


def tach_cay_con_theo_tba(do_thi_goc: DoThi, mst_canh: List[Canh]) -> Dict[int, List[int]]:
    """
    Loại bỏ đỉnh ảo và các cạnh ảo khỏi MST để tách thành k cây con (k = số trạm biến áp).
    Trả về dict: {id_tram_bien_ap: [danh_sach_id_tram_sac_truc_thuoc]}
    """
    # Lọc bỏ các cạnh nối với đỉnh ảo
    canh_thuc_te = [c for c in mst_canh if not c.la_canh_ao and c.u != 0 and c.v != 0]

    # Dựng danh sách kề chỉ từ các cạnh thực tế trong MST
    adj: Dict[int, List[int]] = {id_dinh: [] for id_dinh in do_thi_goc.dinh}
    for c in canh_thuc_te:
        adj[c.u].append(c.v)
        adj[c.v].append(c.u)

    phan_cum: Dict[int, List[int]] = {}
    da_tham = set()

    # Duyệt BFS từ từng trạm biến áp để tìm các trạm sạc thuộc nhánh của nó
    for id_dinh, thong_tin in do_thi_goc.dinh.items():
        if thong_tin.la_tram_bien_ap:
            tram_sac_con = []
            queue = deque([id_dinh])
            da_tham.add(id_dinh)

            while queue:
                curr = queue.popleft()
                for ke in adj[curr]:
                    if ke not in da_tham:
                        da_tham.add(ke)
                        queue.append(ke)
                        if not do_thi_goc.dinh[ke].la_tram_bien_ap:
                            tram_sac_con.append(ke)

            phan_cum[id_dinh] = sorted(tram_sac_con)

    return phan_cum
def in_chi_tiet_nhanh_tba(do_thi_goc: DoThi, mst_canh: List[Canh]):
    """In chi tiết từng nhánh đường dây xuất phát từ mỗi trạm biến áp trong MST."""
    canh_thuc_te = [c for c in mst_canh if not c.la_canh_ao and c.u != 0 and c.v != 0]
    adj = {id_dinh: [] for id_dinh in do_thi_goc.dinh}
    for c in canh_thuc_te:
        adj[c.u].append((c.v, c.chi_phi))
        adj[c.v].append((c.u, c.chi_phi))

    for id_dinh, thong_tin in do_thi_goc.dinh.items():
        if thong_tin.la_tram_bien_ap:
            print(f"\n[Nhanh cap dien cua {thong_tin.ten}]")
            da_tham = {id_dinh}
            queue = deque([id_dinh])
            while queue:
                u = queue.popleft()
                for v, cp in adj[u]:
                    if v not in da_tham:
                        da_tham.add(v)
                        queue.append(v)
                        print(f"   {do_thi_goc.dinh[u].ten} ---> {do_thi_goc.dinh[v].ten} (Chi phi: {cp} trieu)")