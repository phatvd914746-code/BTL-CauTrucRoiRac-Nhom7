"""Cân bằng tải các trạm sạc trên cây kết nối tối ưu.

MST được xem là cây vô hướng. Mỗi trạm sạc được gán cho trạm biến áp mà nó
được nối tới trong cây. Khi một TBA quá tải, một nhánh lá có thể được cắt và
nối lại với một TBA khác thông qua một cạnh có sẵn trong đồ thị gốc.
"""

from dataclasses import dataclass, field
from html import escape
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from models import Canh, DoThi


@dataclass(frozen=True)
class DieuChuyen:
    """Một lần chuyển trạm sạc sang TBA khác."""

    tram_sac: int
    tba_cu: int
    tba_moi: int
    canh_cu: Canh
    canh_moi: Canh
    chi_phi_tang_them: float


@dataclass
class KetQuaCanBang:
    """Kết quả của :func:`tv5_can_bang_tai`."""

    mst_ban_dau: List[Canh]
    mst_sau_can_bang: List[Canh]
    phan_bo_ban_dau: Dict[int, List[int]]
    phan_bo_sau_can_bang: Dict[int, List[int]]
    tai_ban_dau: Dict[int, float]
    tai_sau_can_bang: Dict[int, float]
    dieu_chuyen: List[DieuChuyen] = field(default_factory=list)
    chi_phi_ban_dau: float = 0.0
    chi_phi_sau_can_bang: float = 0.0

    @property
    def chi_phi_tang_them(self) -> float:
        return self.chi_phi_sau_can_bang - self.chi_phi_ban_dau

    @property
    def con_qua_tai(self) -> bool:
        return any(
            self.tai_sau_can_bang.get(id_tba, 0.0)
            > 0 and self._cong_suat.get(id_tba, float("inf"))
            < self.tai_sau_can_bang[id_tba]
            for id_tba in self.tai_sau_can_bang
        )

    # Được gán nội bộ để thuộc tính con_qua_tai không làm thay đổi API kết quả.
    _cong_suat: Dict[int, float] = field(default_factory=dict, repr=False)

    def __getitem__(self, key: str):
        """Cho phép dùng kết quả như dict trong code tích hợp cũ."""
        return getattr(self, key)


def _phan_bo(
    do_thi: DoThi, canh_cay: List[Canh]
) -> Tuple[
    Dict[int, int],
    Dict[int, Optional[Canh]],
    Dict[int, List[int]],
    Dict[int, List[int]],
]:
    """Tìm TBA gốc, cạnh cha và danh sách con của từng đỉnh trong cây."""
    tbas = sorted(
        id_dinh for id_dinh, dinh in do_thi.dinh.items()
        if dinh.la_tram_bien_ap
    )
    ke: Dict[int, List[Tuple[int, Canh]]] = {id_dinh: [] for id_dinh in do_thi.dinh}
    for canh in canh_cay:
        if (
            (canh.u not in do_thi.dinh and canh.u != 0)
            or (canh.v not in do_thi.dinh and canh.v != 0)
        ):
            raise ValueError(f"Cạnh MST tham chiếu đỉnh không tồn tại: {canh}")
        if canh.u == 0 or canh.v == 0:
            continue
        ke[canh.u].append((canh.v, canh))
        ke[canh.v].append((canh.u, canh))

    goc: Dict[int, int] = {}
    canh_cha: Dict[int, Optional[Canh]] = {}
    con: Dict[int, List[int]] = {id_dinh: [] for id_dinh in do_thi.dinh}
    hang_doi = list(tbas)
    for id_tba in tbas:
        goc[id_tba] = id_tba
        canh_cha[id_tba] = None

    for hien_tai in hang_doi:
        for ke_tiep, canh in ke[hien_tai]:
            if ke_tiep in goc:
                continue
            goc[ke_tiep] = goc[hien_tai]
            canh_cha[ke_tiep] = canh
            con[hien_tai].append(ke_tiep)
            hang_doi.append(ke_tiep)

    phan_bo: Dict[int, List[int]] = {id_tba: [] for id_tba in tbas}
    for id_dinh, id_tba in goc.items():
        if id_dinh != id_tba and not do_thi.dinh[id_dinh].la_tram_bien_ap:
            phan_bo[id_tba].append(id_dinh)
    return goc, canh_cha, con, phan_bo


def _la_la(con: Dict[int, List[int]], id_dinh: int, do_thi: DoThi) -> bool:
    return (
        not do_thi.dinh[id_dinh].la_tram_bien_ap
        and not con.get(id_dinh)
    )


def tv5_can_bang_tai(do_thi: DoThi, mst_canh: List[Canh]) -> KetQuaCanBang:
    """Điều chuyển trạm sạc khỏi TBA quá tải.

    Chỉ các cạnh trong ``do_thi.canh`` được dùng để nối lại. Mỗi lần điều
    chuyển cắt cạnh cha của một trạm sạc lá trong MST và thay bằng cạnh rẻ
    nhất nối trạm đó tới một TBA còn đủ tải (trực tiếp hoặc qua đỉnh đã thuộc
    TBA đó). Nếu không còn phương án hợp lệ, trạm vẫn ở TBA cũ và kết quả
    phản ánh rõ TBA còn quá tải.

    ``ValueError`` được nêu cho MST rỗng, đồ thị không có đỉnh hoặc cạnh MST
    tham chiếu tới đỉnh không tồn tại. Đỉnh không liên thông được để chưa gán.
    """
    if not mst_canh:
        raise ValueError("MST không được rỗng")
    if not do_thi.dinh:
        raise ValueError("Đồ thị không có đỉnh")

    _, _, _, phan_bo_ban_dau_raw = _phan_bo(do_thi, mst_canh)
    if not any(dinh.la_tram_bien_ap for dinh in do_thi.dinh.values()):
        raise ValueError("Đồ thị không có trạm biến áp")

    phan_bo_dau = {
        id_tba: sorted(ds_tram)
        for id_tba, ds_tram in phan_bo_ban_dau_raw.items()
    }
    tai_dau = {
        id_tba: sum(do_thi.dinh[id_ts].cong_suat for id_ts in ds_tram)
        for id_tba, ds_tram in phan_bo_dau.items()
    }
    tai = dict(tai_dau)
    cay = list(mst_canh)
    dieu_chuyen: List[DieuChuyen] = []

    while True:
        goc, canh_cha, con, phan_bo_hien_tai = _phan_bo(do_thi, cay)
        tai = {
            id_tba: sum(
                do_thi.dinh[id_ts].cong_suat for id_ts in ds_tram
            )
            for id_tba, ds_tram in phan_bo_hien_tai.items()
        }
        ung_vien = sorted(
            (
                id_ts
                for id_ts, id_tba in goc.items()
                if canh_cha.get(id_ts) is not None
                and _la_la(con, id_ts, do_thi)
                and tai[id_tba] > do_thi.dinh[id_tba].cong_suat
            ),
            key=lambda id_ts: (goc[id_ts], id_ts),
        )
        da_dieu_chuyen = False

        for id_ts in ung_vien:
            tba_cu = goc[id_ts]
            canh_cu = canh_cha[id_ts]
            phuong_an: List[Tuple[float, int, Canh]] = []
            for canh_moi in do_thi.canh:
                if canh_moi.u != id_ts and canh_moi.v != id_ts:
                    continue
                dau_kia = canh_moi.v if canh_moi.u == id_ts else canh_moi.u
                tba_moi = goc.get(dau_kia)
                if tba_moi is None or tba_moi == tba_cu:
                    continue
                tai_con_lai = (
                    do_thi.dinh[tba_moi].cong_suat - tai[tba_moi]
                )
                if tai_con_lai < do_thi.dinh[id_ts].cong_suat:
                    continue
                tang = canh_moi.chi_phi - canh_cu.chi_phi
                phuong_an.append((tang, tba_moi, canh_moi))

            if not phuong_an:
                continue

            tang, tba_moi, canh_moi = min(
                phuong_an, key=lambda x: (x[0], x[1])
            )
            cay.remove(canh_cu)
            cay.append(canh_moi)
            dieu_chuyen.append(
                DieuChuyen(id_ts, tba_cu, tba_moi, canh_cu, canh_moi, tang)
            )
            da_dieu_chuyen = True
            break

        if not da_dieu_chuyen:
            break

    phan_bo_sau = {id_tba: [] for id_tba in tai}
    for id_ts, id_tba in goc.items():
        if not do_thi.dinh[id_ts].la_tram_bien_ap:
            phan_bo_sau.setdefault(id_tba, []).append(id_ts)
    for ds_tram in phan_bo_sau.values():
        ds_tram.sort()

    ket_qua = KetQuaCanBang(
        mst_ban_dau=list(mst_canh),
        mst_sau_can_bang=cay,
        phan_bo_ban_dau=phan_bo_dau,
        phan_bo_sau_can_bang=phan_bo_sau,
        tai_ban_dau=tai_dau,
        tai_sau_can_bang=tai,
        dieu_chuyen=dieu_chuyen,
        chi_phi_ban_dau=sum(c.chi_phi for c in mst_canh),
        chi_phi_sau_can_bang=sum(c.chi_phi for c in cay),
        _cong_suat={
            id_tba: dinh.cong_suat for id_tba, dinh in do_thi.dinh.items()
            if dinh.la_tram_bien_ap
        },
    )
    return ket_qua

def _toa_do_dinh(do_thi: DoThi, chieu_rong: float) -> Dict[int, Tuple[float, float]]:
    tba = sorted(id_dinh for id_dinh, dinh in do_thi.dinh.items()
                 if dinh.la_tram_bien_ap)
    tram_sac = sorted(id_dinh for id_dinh, dinh in do_thi.dinh.items()
                      if not dinh.la_tram_bien_ap)
    toa_do: Dict[int, Tuple[float, float]] = {}
    le_trai = 90.0
    vung_ve = max(chieu_rong - 2 * le_trai, 200.0)
    for hang, danh_sach in ((110.0, tba), (295.0, tram_sac)):
        buoc = vung_ve / max(len(danh_sach) - 1, 1)
        for vi_tri, id_dinh in enumerate(danh_sach):
            toa_do[id_dinh] = (le_trai + vi_tri * buoc, hang)
    return toa_do


def xuat_so_do(
    do_thi: DoThi,
    canh: List[Canh],
    duong_dan: str,
    tieu_de: str,
    tai: Optional[Dict[int, float]] = None,
) -> str:
    """Xuất một sơ đồ mạng lưới SVG, dùng được ngay trong trình duyệt."""
    so_tram_sac = sum(1 for d in do_thi.dinh.values() if not d.la_tram_bien_ap)
    chieu_rong = max(1450, so_tram_sac * 105 + 180)
    chieu_cao = 440

    toa_do = _toa_do_dinh(do_thi, chieu_rong)
    canh_svg: List[str] = []
    for canh_mang in canh:
        if canh_mang.u not in toa_do or canh_mang.v not in toa_do:
            continue
        x1, y1 = toa_do[canh_mang.u]
        x2, y2 = toa_do[canh_mang.v]
        canh_svg.append(
            f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" '
            f'stroke="#64748b" stroke-width="2.5"/>'
        )

    dinh_svg: List[str] = []
    for id_dinh, dinh in sorted(do_thi.dinh.items()):
        x, y = toa_do[id_dinh]
        qua_tai = (
            dinh.la_tram_bien_ap
            and tai is not None
            and tai.get(id_dinh, 0) > dinh.cong_suat
        )
        mau = "#dc2626" if qua_tai else ("#f59e0b" if dinh.la_tram_bien_ap else "#2563eb")
        ban_kinh = 34 if dinh.la_tram_bien_ap else 24

        # Rút gọn và tách tên trạm thành 2 dòng để không bao giờ dính chữ
        ten_sach = dinh.ten.replace("Tram sac ", "TS ")
        if "(" in ten_sach and ten_sach.endswith(")"):
            idx_ngoac = ten_sach.index("(")
            dong_1 = f"{id_dinh}: {ten_sach[:idx_ngoac].strip()}"
            dong_2 = ten_sach[idx_ngoac:].strip()
        else:
            dong_1 = f"{id_dinh}: {ten_sach}"
            dong_2 = ""

        thong_tin = (
            f"{dinh.cong_suat:g} kW"
            if not dinh.la_tram_bien_ap
            else f"{tai.get(id_dinh, 0):g}/{dinh.cong_suat:g} kW"
            if tai is not None
            else f"{dinh.cong_suat:g} kW"
        )

        # Đặt nhãn TBA ở phía trên nút, nhãn Trạm sạc ở phía dưới nút
        if dinh.la_tram_bien_ap:
            nhan_svg = (
                f'<text x="{x:g}" y="{y - ban_kinh - 24:g}" text-anchor="middle" '
                f'font-size="13" font-weight="bold" fill="#0f172a">{escape(dong_1)}</text>'
                f'<text x="{x:g}" y="{y - ban_kinh - 8:g}" text-anchor="middle" '
                f'font-size="12" fill="#475569">{escape(dong_2)}</text>'
            )
        else:
            nhan_svg = (
                f'<text x="{x:g}" y="{y + ban_kinh + 18:g}" text-anchor="middle" '
                f'font-size="12" font-weight="bold" fill="#0f172a">{escape(dong_1)}</text>'
                f'<text x="{x:g}" y="{y + ban_kinh + 33:g}" text-anchor="middle" '
                f'font-size="11" fill="#475569">{escape(dong_2)}</text>'
            )

        dinh_svg.append(
            f'<circle cx="{x:g}" cy="{y:g}" r="{ban_kinh}" fill="{mau}" '
            f'stroke="#0f172a" stroke-width="2"/>'
            f'{nhan_svg}'
            f'<text x="{x:g}" y="{y + 4:g}" text-anchor="middle" '
            f'font-size="11" font-weight="bold" fill="white">{escape(thong_tin)}</text>'
        )

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{chieu_rong}" height="{chieu_cao}" '
        f'viewBox="0 0 {chieu_rong} {chieu_cao}"><rect width="100%" height="100%" fill="white"/>'
        f'<text x="{chieu_rong / 2:g}" y="34" text-anchor="middle" font-size="22" '
        f'font-weight="bold" fill="#0f172a">{escape(tieu_de)}</text>'
        f'<text x="30" y="{chieu_cao - 16}" font-size="13" fill="#334155">'
        'Cam: TBA an toan | Do: TBA qua tai | Xanh: Tram sac</text>'
        + ''.join(canh_svg) + ''.join(dinh_svg) + '</svg>'
    )
    noi_dung = Path(duong_dan)
    noi_dung.parent.mkdir(parents=True, exist_ok=True)
    noi_dung.write_text(svg, encoding="utf-8")
    return str(noi_dung)


def xuat_so_do_truoc_sau(
    do_thi: DoThi,
    ket_qua: KetQuaCanBang,
    thu_muc: str = ".",
) -> Tuple[str, str]:
    """Xuất hai sơ đồ trước và sau cân bằng, trả về hai đường dẫn."""
    thu_muc_path = Path(thu_muc)
    truoc = xuat_so_do(
        do_thi, ket_qua.mst_ban_dau,
        str(thu_muc_path / "tv5_truoc_can_bang.svg"),
        "Mạng lưới trước khi cân bằng tải",
        ket_qua.tai_ban_dau,
    )
    sau = xuat_so_do(
        do_thi, ket_qua.mst_sau_can_bang,
        str(thu_muc_path / "tv5_sau_can_bang.svg"),
        "Mạng lưới sau khi cân bằng tải",
        ket_qua.tai_sau_can_bang,
    )
    return truoc, sau


__all__ = [
    "DieuChuyen", "KetQuaCanBang", "tv5_can_bang_tai",
    "xuat_so_do", "xuat_so_do_truoc_sau",
]
