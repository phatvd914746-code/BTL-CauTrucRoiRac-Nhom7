"""
tv4_prim.py - THÀNH VIÊN 4
1) Thuật toán Prim + Priority Queue (heapq)-> tv4_chay_prim
2) Tính tổng công suất từng trạm biến áp, báo quá tải-> tv4_kiem_tra_qua_tai

"""
import heapq
import math
import time
from collections import deque
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional

from models import Canh, DoThi


# ==============================================================================
# 1. PRIM
def tv4_chay_prim(do_thi: DoThi, bo_canh_ao: bool = False) -> List[Canh]:
    """
    Chạy Prim trên `do_thi`, trả về danh sách cạnh của cây khung nhỏ nhất.

    - Nếu đồ thị có đỉnh ảo (id=0) thì bắt đầu từ đỉnh 0; khi đó MST chứa các
      cạnh ảo (chi phí 0) nối 0 với từng TBA, và bỏ các cạnh ảo đi sẽ ra
      từng cây con gắn với mỗi TBA.
    - Nếu đồ thị không liên thông, chạy Prim cho từng thành phần liên thông
      (kết quả là rừng khung nhỏ nhất), không bị lỗi/treo.
    - bo_canh_ao=True: không đưa cạnh ảo vào kết quả (chỉ trả cạnh dây thật).

    Độ phức tạp: O(E log V).
    """
    adj = do_thi.lay_danh_sach_ke()  # {u: [(v, chi_phi, la_canh_ao), ...]}
    if not adj:
        return []

    # Ưu tiên đỉnh ảo (0) làm gốc đầu tiên, sau đó các đỉnh còn lại (đề phòng đồ thị rời rạc)
    thu_tu_goc = ([0] if 0 in adj else []) + sorted(d for d in adj if d != 0)

    da_tham = set()
    mst: List[Canh] = []

    for goc in thu_tu_goc:
        if goc in da_tham:
            continue
        da_tham.add(goc)
        # heap phần tử: (chi_phi, v, u, la_canh_ao)  -> luôn lấy cạnh rẻ nhất
        heap = [(cp, v, goc, ao) for v, cp, ao in adj[goc]]
        heapq.heapify(heap)

        while heap:
            cp, v, u, ao = heapq.heappop(heap)
            if v in da_tham:
                continue  # cạnh tạo chu trình -> bỏ
            da_tham.add(v)
            if not (bo_canh_ao and ao):
                mst.append(Canh(u, v, cp, ao))
            for w, cp_w, ao_w in adj[v]:
                if w not in da_tham:
                    heapq.heappush(heap, (cp_w, w, v, ao_w))

    return mst


def tong_chi_phi(ds_canh: List[Canh]) -> float:
    return sum(c.chi_phi for c in ds_canh)


# ==============================================================================
# 2. TÍNH TỔNG CÔNG SUẤT TỪNG TBA & BÁO QUÁ TẢI
# ==============================================================================
def tinh_tai_tung_tba(do_thi: DoThi, phan_cum: Dict[int, List[int]]) -> Dict[int, dict]:
    """
    phan_cum: {id_tba: [id_tram_sac, ...]}  (kết quả của tach_cay_con_theo_tba, TV1)
    Trả về {id_tba: {...}} để TV5 dùng lại khi cân bằng tải:
        tong_tai, cong_suat_toi_da, du_phong (kW còn trống, âm nếu quá tải),
        vuot (kW vượt, 0 nếu an toàn), ty_le (% tải), qua_tai (bool), so_tram
    """
    ket_qua: Dict[int, dict] = {}
    for id_tba, ds_tram in phan_cum.items():
        tba = do_thi.dinh[id_tba]
        # Chỉ cộng tải của trạm sạc (phòng trường hợp danh sách lẫn id TBA/đỉnh ảo)
        tram_sac = [i for i in ds_tram if i in do_thi.dinh and not do_thi.dinh[i].la_tram_bien_ap]
        tong_tai = sum(do_thi.dinh[i].cong_suat for i in tram_sac)
        ket_qua[id_tba] = {
            "tong_tai": tong_tai,
            "cong_suat_toi_da": tba.cong_suat,
            "du_phong": tba.cong_suat - tong_tai,
            "vuot": max(0, tong_tai - tba.cong_suat),
            "ty_le": (tong_tai / tba.cong_suat * 100) if tba.cong_suat > 0 else float("inf"),
            "qua_tai": tong_tai > tba.cong_suat,
            "so_tram": len(tram_sac),
        }
    return ket_qua


def tv4_kiem_tra_qua_tai(do_thi: DoThi, phan_cum: Dict[int, List[int]]) -> Dict[int, dict]:
    """In báo cáo tải từng TBA (giữ nguyên chữ ký hàm trong main.py) và trả về dict kết quả."""
    ket_qua = tinh_tai_tung_tba(do_thi, phan_cum)
    for id_tba, kq in ket_qua.items():
        ten = do_thi.dinh[id_tba].ten
        if kq["qua_tai"]:
            tt = f"QUA TAI! (vuot {kq['vuot']} kW)"
        else:
            tt = f"An toan (con du {kq['du_phong']} kW)"
        print(f"  - {ten}: {kq['so_tram']} tram sac | "
              f"Tai: {kq['tong_tai']}/{kq['cong_suat_toi_da']} kW ({kq['ty_le']:.1f}%) -> {tt}")

    ds_qua_tai = [i for i, kq in ket_qua.items() if kq["qua_tai"]]
    if ds_qua_tai:
        print("  >> CANH BAO: " + ", ".join(do_thi.dinh[i].ten for i in ds_qua_tai)
              + " dang qua tai -> can chay buoc 5 (can bang tai).")
    else:
        print("  >> Tat ca tram bien ap deu hoat dong an toan.")
    return ket_qua


# 3. LOẠI ĐỈNH ẢO, TÁCH 3 CÂY CON THEO TBA & TRUY VẾT NGUỒN CẤP ĐIỆN
@dataclass
class KetQuaTachCay:
    phan_cum: Dict[int, List[int]]          # {id_tba: [id_tram_sac]}  -> đưa thẳng vào tv4_kiem_tra_qua_tai
    truy_vet: Dict[int, int]                # {id_tram_sac: id_tba cấp điện}
    cha: Dict[int, Optional[int]]           # đỉnh cha trong cây con (TBA: None)
    canh_cay_con: Dict[int, List[Canh]]     # {id_tba: các cạnh dây thật của cây con}
    khong_cap_dien: List[int] = field(default_factory=list)  # trạm sạc không nối tới TBA nào


def tv4_tach_cay_con(do_thi: DoThi, mst: List[Canh]) -> KetQuaTachCay:
    """
    Bỏ đỉnh ảo (id=0) cùng mọi cạnh ảo / cạnh trọng số 0 nối với nó, rồi duyệt BFS
    từ từng TBA để tách MST thành các cây con (3 TBA -> 3 cây con) và ghi lại
    TBA nào thực sự cấp điện cho từng trạm sạc.
    """
    tbas = sorted(i for i, d in do_thi.dinh.items() if d.la_tram_bien_ap)
    ke: Dict[int, list] = {i: [] for i in do_thi.dinh if i != 0}
    for c in mst:
        if c.la_canh_ao or c.u == 0 or c.v == 0:
            continue  # loại đỉnh ảo & cạnh ảo
        if c.u not in ke or c.v not in ke:
            raise ValueError(f"Canh MST tham chieu dinh khong ton tai: {c}")
        ke[c.u].append((c.v, c))
        ke[c.v].append((c.u, c))

    phan_cum = {t: [] for t in tbas}
    truy_vet: Dict[int, int] = {}
    cha: Dict[int, Optional[int]] = {}
    canh_cay_con = {t: [] for t in tbas}
    nguon: Dict[int, int] = {}

    hang_doi = deque()
    for t in tbas:
        nguon[t] = t
        cha[t] = None
        hang_doi.append(t)
    while hang_doi:
        u = hang_doi.popleft()
        for v, c in ke[u]:
            if v in nguon:
                continue
            nguon[v] = nguon[u]
            cha[v] = u
            canh_cay_con[nguon[u]].append(c)
            if not do_thi.dinh[v].la_tram_bien_ap:
                phan_cum[nguon[u]].append(v)
                truy_vet[v] = nguon[u]
            hang_doi.append(v)

    for ds in phan_cum.values():
        ds.sort()
    khong_cap = sorted(i for i, d in do_thi.dinh.items()
                       if i != 0 and not d.la_tram_bien_ap and i not in truy_vet)
    return KetQuaTachCay(phan_cum, truy_vet, cha, canh_cay_con, khong_cap)


def duong_cap_dien(kq: KetQuaTachCay, id_tram: int) -> List[int]:
    """Đường đi từ trạm sạc ngược về TBA cấp điện: [tram, ..., tba]. Rỗng nếu không được cấp điện."""
    if id_tram not in kq.truy_vet:
        return []
    duong, hien_tai = [], id_tram
    while hien_tai is not None:
        duong.append(hien_tai)
        hien_tai = kq.cha[hien_tai]
    return duong

# 4. ĐỐI CHIẾU PRIM vs KRUSKAL (đúng/sai + thời gian)
def tv4_so_sanh_voi_kruskal(do_thi: DoThi,
                            ham_kruskal: Callable[[DoThi], List[Canh]],
                            so_lan: int = 200) -> dict:
    """
    Chạy mỗi thuật toán `so_lan` lần, lấy thời gian trung bình (ms) và đối chiếu:
    tổng chi phí MST phải bằng nhau (số cạnh cũng phải bằng nhau).
    Lưu ý: khi có nhiều cạnh cùng trọng số, hai MST có thể khác tập cạnh nhưng
    vẫn cùng tổng chi phí -> so sánh theo TỔNG CHI PHÍ, không so từng cạnh.
    """
    def chay(ham):
        kq = ham(do_thi)
        if not kq:
            return kq, None
        t0 = time.perf_counter()
        for _ in range(so_lan):
            ham(do_thi)
        return kq, (time.perf_counter() - t0) / so_lan * 1000

    mst_p, ms_p = chay(tv4_chay_prim)
    mst_k, ms_k = chay(ham_kruskal)

    kq = {
        "prim": {"tong_cp": tong_chi_phi(mst_p), "so_canh": len(mst_p), "ms": ms_p},
        "kruskal": None, "giong_nhau": None, "nhanh_hon": None,
    }
    print(f"-> Prim   : Tong chi phi = {kq['prim']['tong_cp']} | {len(mst_p)} canh | TB {ms_p:.4f} ms ({so_lan} lan)")
    if mst_k:
        kq["kruskal"] = {"tong_cp": tong_chi_phi(mst_k), "so_canh": len(mst_k), "ms": ms_k}
        kq["giong_nhau"] = (math.isclose(kq["prim"]["tong_cp"], kq["kruskal"]["tong_cp"])
                            and len(mst_p) == len(mst_k))
        kq["nhanh_hon"] = "Prim" if ms_p < ms_k else "Kruskal"
        print(f"-> Kruskal: Tong chi phi = {kq['kruskal']['tong_cp']} | {len(mst_k)} canh | TB {ms_k:.4f} ms ({so_lan} lan)")
        print("-> Doi chieu: " + ("KHOP (cung tong chi phi)" if kq["giong_nhau"]
                                   else "LECH! Kiem tra lai Prim/Kruskal") + f" | Nhanh hon: {kq['nhanh_hon']}")
    else:
        print("-> Kruskal chua duoc tich hop, chua doi chieu duoc.")
    return kq


# TỰ KIỂM TRA NHANH (chạy: python tv4_prim.py)
if __name__ == "__main__":
    from models import Dinh

    dt = DoThi()
    for d in [Dinh(0, "DINH AO", False, 0),
              Dinh(1, "TBA A", True, 500), Dinh(2, "TBA B", True, 300),
              Dinh(3, "Tram 3", False, 200), Dinh(4, "Tram 4", False, 250),
              Dinh(5, "Tram 5", False, 100)]:
        dt.them_dinh(d)
    for c in [Canh(1, 3, 10), Canh(3, 4, 20), Canh(4, 2, 15), Canh(3, 2, 40),
              Canh(4, 5, 5), Canh(0, 1, 0, True), Canh(0, 2, 0, True)]:
        dt.them_canh(c)

    mst = tv4_chay_prim(dt)
    print("MST:", [(c.u, c.v, c.chi_phi) for c in mst], "| Tong:", tong_chi_phi(mst))
    assert len(mst) == len(dt.dinh) - 1          # cây khung có V-1 cạnh
    assert tong_chi_phi(mst) == 10 + 15 + 5       # = 30 (cạnh ảo có chi phí 0)

    # Giả lập phân cụm: TBA A nuôi 3,4 ; TBA B nuôi 5 -> A: 450/500 an toàn
    tv4_kiem_tra_qua_tai(dt, {1: [3, 4], 2: [5]})
    # Ép quá tải: TBA B nuôi 3,4,5 -> 550/300
    tv4_kiem_tra_qua_tai(dt, {1: [], 2: [3, 4, 5]})

    # Tách cây con từ chính MST (có đỉnh ảo) & truy vết
    kq = tv4_tach_cay_con(dt, mst)
    print("Phan cum:", kq.phan_cum, "| Truy vet:", kq.truy_vet)
    assert kq.phan_cum == {1: [3], 2: [4, 5]} and not kq.khong_cap_dien
    assert duong_cap_dien(kq, 5) == [5, 4, 2]
    print("OK")
