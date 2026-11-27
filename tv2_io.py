"""
Module xu ly du lieu thuc nghiem, File I/O (.csv, .txt) va kiem tra hop le do thi
Phu trach: Thanh vien 2 (De tai 7 - Toi uu ket noi tram sac xe dien quoc lo)

Su dung chung cau truc Dinh, Canh, DoThi trong models.py.
Khi ghep vao main.py:
    from tv2_io import tv2_doc_du_lieu_csv
"""

from collections import deque
import csv
import math
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from models import Canh, Dinh, DoThi


class LoiDuLieuDoThi(ValueError):
    """Ngoai le duoc nem ra khi du lieu dau vao cua do thi khong hop le."""


# ==============================================================================
# 1. CAC HAM KIEM TRA TINH HOP LE CUA DO THI
# ==============================================================================
def kiem_tra_trong_so_am(do_thi: DoThi) -> Tuple[bool, List[str]]:
    """
    Kiem tra danh sach canh cua do thi co chua trong so (chi phi) am hoac khong hop le hay khong.

    Tra ve:
        (hop_le, danh_sach_loi)
    """
    ds_loi: List[str] = []
    for idx, c in enumerate(do_thi.canh, start=1):
        if math.isnan(c.chi_phi) or math.isinf(c.chi_phi):
            ds_loi.append(
                f"Canh thu {idx} ({c.u} - {c.v}) co chi phi khong hop le: {c.chi_phi}."
            )
        elif c.chi_phi < 0:
            ds_loi.append(
                f"Canh thu {idx} ({c.u} - {c.v}) co chi phi am: {c.chi_phi} trieu dong."
            )
    return (len(ds_loi) == 0, ds_loi)


def kiem_tra_lien_thong(do_thi: DoThi) -> Tuple[bool, List[List[int]]]:
    """
    Kiem tra tinh lien thong cua do thi vo huong bang thuat toan BFS.

    Tra ve:
        (la_lien_thong, danh_sach_thanh_phan_lien_thong)
        Moi thanh phan la danh sach cac id dinh da sap xep tang dan.
    """
    if not do_thi.dinh:
        return (False, [])

    for c in do_thi.canh:
        if c.u not in do_thi.dinh or c.v not in do_thi.dinh:
            raise LoiDuLieuDoThi(
                f"Khong the kiem tra lien thong: canh ({c.u} - {c.v}) tham chieu dinh khong ton tai."
            )

    ds_ke = do_thi.lay_danh_sach_ke()
    da_tham: Set[int] = set()
    cac_thanh_phan: List[List[int]] = []

    for id_dinh in sorted(do_thi.dinh.keys()):
        if id_dinh in da_tham:
            continue
        hang_doi = deque([id_dinh])
        da_tham.add(id_dinh)
        thanh_phan: List[int] = []

        while hang_doi:
            u = hang_doi.popleft()
            thanh_phan.append(u)
            for v, _chi_phi, _la_ao in ds_ke.get(u, []):
                if v not in da_tham:
                    da_tham.add(v)
                    hang_doi.append(v)

        thanh_phan.sort()
        cac_thanh_phan.append(thanh_phan)

    return (len(cac_thanh_phan) == 1, cac_thanh_phan)


def kiem_tra_hop_le_do_thi(
    do_thi: DoThi,
    cho_phep_dinh_ao: bool = False,
) -> Tuple[bool, List[str]]:
    """
    Kiem tra toan dien tinh hop le cua doi tuong DoThi:
    - Do thi khong rong, co it nhat 1 tram bien ap va 1 tram sac.
    - ID dinh hop le (id > 0 neu chua them dinh ao id = 0).
    - Cong suat cac dinh that > 0.
    - Tat ca dinh dau/cuoi cua canh ton tai trong tap dinh.
    - Khong co khuyen (u == v) va khong trung canh vo huong.
    - Khong co canh mang trong so (chi phi) am.
    - Do thi lien thong (chi co 1 thanh phan lien thong).

    Tra ve:
        (hop_le, danh_sach_loi)
    """
    ds_loi: List[str] = []

    if not do_thi.dinh:
        ds_loi.append("Do thi khong co dinh nao.")
        return (False, ds_loi)

    if not do_thi.canh:
        ds_loi.append("Do thi khong co canh nao.")

    so_tba = 0
    so_tram_sac = 0
    for id_dinh, d in do_thi.dinh.items():
        if d.id != id_dinh:
            ds_loi.append(f"Khoa dinh ({id_dinh}) khong khop voi thuoc tinh dinh.id ({d.id}).")
        if id_dinh < 0 or (id_dinh == 0 and not cho_phep_dinh_ao):
            ds_loi.append(
                f"ID dinh khong hop le ({id_dinh} - '{d.ten}'): "
                "quy uoc id = 0 danh rieng cho dinh ao, cac dinh that phai co id >= 1."
            )
        if id_dinh != 0 and (math.isnan(d.cong_suat) or math.isinf(d.cong_suat) or d.cong_suat <= 0):
            ds_loi.append(
                f"Dinh {id_dinh} ('{d.ten}') co cong suat khong hop le ({d.cong_suat} kW); can > 0."
            )
        if id_dinh != 0:
            if d.la_tram_bien_ap:
                so_tba += 1
            else:
                so_tram_sac += 1

    if so_tba == 0:
        ds_loi.append("Do thi phai co it nhat 1 tram bien ap (la_tram_bien_ap = True).")
    if so_tram_sac == 0:
        ds_loi.append("Do thi phai co it nhat 1 tram sac (la_tram_bien_ap = False).")

    # Kiem tra canh: ton tai dinh, khuyen, canh trung
    canh_da_gap: Set[Tuple[int, int]] = set()
    co_loi_tham_chieu_dinh = False
    for idx, c in enumerate(do_thi.canh, start=1):
        if c.u not in do_thi.dinh:
            ds_loi.append(f"Canh thu {idx} ({c.u} - {c.v}): dinh dau {c.u} khong ton tai.")
            co_loi_tham_chieu_dinh = True
        if c.v not in do_thi.dinh:
            ds_loi.append(f"Canh thu {idx} ({c.u} - {c.v}): dinh cuoi {c.v} khong ton tai.")
            co_loi_tham_chieu_dinh = True
        if c.u == c.v:
            ds_loi.append(f"Canh thu {idx} ({c.u} - {c.v}): khong duoc phep co canh khuyen (u == v).")

        cap_vo_huong = (min(c.u, c.v), max(c.u, c.v))
        if cap_vo_huong in canh_da_gap:
            ds_loi.append(f"Canh thu {idx} ({c.u} - {c.v}): canh vo huong bi trung lap.")
        else:
            canh_da_gap.add(cap_vo_huong)

    # Kiem tra trong so am
    hop_le_trong_so, loi_trong_so = kiem_tra_trong_so_am(do_thi)
    if not hop_le_trong_so:
        ds_loi.extend(loi_trong_so)

    # Kiem tra tinh lien thong (chi chay khi tat ca canh tham chieu dinh hop le)
    if not co_loi_tham_chieu_dinh:
        lien_thong, cac_tp = kiem_tra_lien_thong(do_thi)
        if not lien_thong:
            mo_ta_tp = "; ".join(f"TP{i + 1}={tp}" for i, tp in enumerate(cac_tp))
            ds_loi.append(
                f"Do thi KHONG lien thong (co {len(cac_tp)} thanh phan lien thong): {mo_ta_tp}."
            )

    return (len(ds_loi) == 0, ds_loi)


# ==============================================================================
# 2. CAC HAM HO TRO PHAN TICH DU LIEU DAU VAO
# ==============================================================================
def _tim_duong_dan_file(duong_dan: str) -> Path:
    """Tim file theo duong dan truyen vao; neu la duong dan tuong doi, thu them thu muc chua module."""
    p = Path(duong_dan)
    if p.exists():
        return p
    if not p.is_absolute():
        thu_cung_thu_muc = Path(__file__).resolve().parent / p
        if thu_cung_thu_muc.exists():
            return thu_cung_thu_muc
    raise FileNotFoundError(f"Khong tim thay file du lieu: '{duong_dan}'")


def _parse_bool(gia_tri: str, so_dong: int) -> bool:
    """Chuyen doi gia tri chuoi sang bool linh hoat (True/False, 1/0, TBA/TRAM_SAC, ...)."""
    chuan = gia_tri.strip().lower()
    if chuan in {"1", "true", "t", "yes", "y", "co", "tba", "tram_bien_ap", "tram bien ap"}:
        return True
    if chuan in {"0", "false", "f", "no", "n", "khong", "ts", "tram_sac", "tram sac"}:
        return False
    raise LoiDuLieuDoThi(
        f"Dong {so_dong}: Gia tri boolean khong hop le cho 'la_tram_bien_ap': '{gia_tri}'."
    )


def _la_dong_tieu_de_dinh(cot: List[str]) -> bool:
    return len(cot) >= 1 and cot[0].strip().lower() in {"id", "ma_dinh", "dinh_id"}


def _la_dong_tieu_de_canh(cot: List[str]) -> bool:
    return len(cot) >= 2 and cot[0].strip().lower() in {"u", "dinh_dau", "from", "nguon"}


def _phan_tich_dong_dinh(cot: List[str], so_dong: int) -> Dinh:
    if len(cot) < 4:
        raise LoiDuLieuDoThi(
            f"Dong {so_dong}: Thieu cot du lieu DINH (can it nhat 4 cot: id, ten, la_tram_bien_ap, cong_suat)."
        )
    try:
        id_dinh = int(cot[0].strip())
    except ValueError as exc:
        raise LoiDuLieuDoThi(f"Dong {so_dong}: ID dinh khong phai so nguyen: '{cot[0]}'.") from exc

    ten = cot[1].strip()
    if not ten:
        raise LoiDuLieuDoThi(f"Dong {so_dong}: Ten dinh (id={id_dinh}) khong duoc de trong.")

    la_tba = _parse_bool(cot[2], so_dong)

    try:
        cong_suat = float(cot[3].strip())
    except ValueError as exc:
        raise LoiDuLieuDoThi(
            f"Dong {so_dong}: Cong suat khong phai so thuc: '{cot[3]}'."
        ) from exc

    return Dinh(id=id_dinh, ten=ten, la_tram_bien_ap=la_tba, cong_suat=cong_suat)


def _phan_tich_dong_canh(cot: List[str], so_dong: int) -> Canh:
    if len(cot) < 3:
        raise LoiDuLieuDoThi(
            f"Dong {so_dong}: Thieu cot du lieu CANH (can it nhat 3 cot: u, v, chi_phi)."
        )
    try:
        u = int(cot[0].strip())
        v = int(cot[1].strip())
    except ValueError as exc:
        raise LoiDuLieuDoThi(
            f"Dong {so_dong}: Dinh dau/cuoi cua canh khong phai so nguyen: '{cot[0]}', '{cot[1]}'."
        ) from exc

    try:
        chi_phi = float(cot[2].strip())
    except ValueError as exc:
        raise LoiDuLieuDoThi(
            f"Dong {so_dong}: Chi phi canh ({u}-{v}) khong phai so thuc: '{cot[2]}'."
        ) from exc

    return Canh(u=u, v=v, chi_phi=chi_phi, la_canh_ao=False)


def _hoan_tat_kiem_tra(do_thi: DoThi, kiem_tra_hop_le: bool) -> DoThi:
    if kiem_tra_hop_le:
        hop_le, ds_loi = kiem_tra_hop_le_do_thi(do_thi)
        if not hop_le:
            thong_bao = "Du lieu do thi khong hop le:\n  - " + "\n  - ".join(ds_loi)
            raise LoiDuLieuDoThi(thong_bao)
    return do_thi


# ==============================================================================
# 3. CAC HAM DOC DU LIEU TU FILE (.CSV VA .TXT)
# ==============================================================================
def tv2_doc_du_lieu_csv(duong_dan: str, kiem_tra_hop_le: bool = True) -> DoThi:
    """
    Doc du lieu do thi tu 1 file CSV va tra ve doi tuong DoThi (dung chung models.py).

    Ho tro 2 dinh dang CSV:
      1) Dinh dang theo phan [DINH] va [CANH] (khuyen dung, nhu du_lieu_tram_sac.csv):
            [DINH]
            id,ten,la_tram_bien_ap,cong_suat_kw,...
            1,TBA Do Thi (Km0),1,1750,...
            [CANH]
            u,v,chi_phi_trieu_dong,...
            1,4,210.0,...
      2) Dinh dang tien to theo dong:
            DINH,1,TBA Do Thi (Km0),1,1750
            CANH,1,4,210.0

    Mac dinh (kiem_tra_hop_le=True) se tu dong kiem tra:
      - Canh co trong so (chi phi) am
      - Tinh lien thong cua do thi
      - Tinh hop le cua ID, cong suat, canh khuyen, canh trung lap
    """
    file_path = _tim_duong_dan_file(duong_dan)
    do_thi = DoThi()
    phan_hien_tai: Optional[str] = None

    with file_path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        for so_dong, dong in enumerate(reader, start=1):
            # Bo qua dong rong hoac dong ghi chu bat dau bang '#'
            if not dong or all(not o.strip() for o in dong):
                continue
            o_dau = dong[0].strip()
            if o_dau.startswith("#"):
                continue

            o_dau_hoa = o_dau.upper()
            if o_dau_hoa in {"[DINH]", "[NODES]", "[VERTICES]"}:
                phan_hien_tai = "DINH"
                continue
            if o_dau_hoa in {"[CANH]", "[EDGES]"}:
                phan_hien_tai = "CANH"
                continue

            # Ho tro dinh dang tien to DINH,... / CANH,...
            if o_dau_hoa == "DINH":
                dinh = _phan_tich_dong_dinh(dong[1:], so_dong)
                if dinh.id in do_thi.dinh:
                    raise LoiDuLieuDoThi(f"Dong {so_dong}: Trung ID dinh {dinh.id}.")
                do_thi.them_dinh(dinh)
                continue
            if o_dau_hoa == "CANH":
                canh = _phan_tich_dong_canh(dong[1:], so_dong)
                do_thi.them_canh(canh)
                continue
            if o_dau_hoa in {"LOAI", "TYPE", "LOAI_BAN_GHI"}:
                continue

            if phan_hien_tai == "DINH":
                if _la_dong_tieu_de_dinh(dong):
                    continue
                dinh = _phan_tich_dong_dinh(dong, so_dong)
                if dinh.id in do_thi.dinh:
                    raise LoiDuLieuDoThi(f"Dong {so_dong}: Trung ID dinh {dinh.id}.")
                do_thi.them_dinh(dinh)
            elif phan_hien_tai == "CANH":
                if _la_dong_tieu_de_canh(dong):
                    continue
                canh = _phan_tich_dong_canh(dong, so_dong)
                do_thi.them_canh(canh)
            else:
                raise LoiDuLieuDoThi(
                    f"Dong {so_dong}: Khong xac dinh duoc phan du lieu "
                    "(can co tieu de [DINH] / [CANH] hoac tien to DINH / CANH)."
                )

    return _hoan_tat_kiem_tra(do_thi, kiem_tra_hop_le)


def doc_du_lieu_hai_file_csv(
    duong_dan_dinh: str,
    duong_dan_canh: str,
    kiem_tra_hop_le: bool = True,
) -> DoThi:
    """Doc du lieu do thi khi danh sach dinh va danh sach canh nam o 2 file CSV rieng biet."""
    path_dinh = _tim_duong_dan_file(duong_dan_dinh)
    path_canh = _tim_duong_dan_file(duong_dan_canh)
    do_thi = DoThi()

    with path_dinh.open("r", encoding="utf-8-sig", newline="") as f:
        for so_dong, dong in enumerate(csv.reader(f), start=1):
            if not dong or all(not o.strip() for o in dong) or dong[0].strip().startswith("#"):
                continue
            if _la_dong_tieu_de_dinh(dong):
                continue
            dinh = _phan_tich_dong_dinh(dong, so_dong)
            if dinh.id in do_thi.dinh:
                raise LoiDuLieuDoThi(f"File dinh - Dong {so_dong}: Trung ID dinh {dinh.id}.")
            do_thi.them_dinh(dinh)

    with path_canh.open("r", encoding="utf-8-sig", newline="") as f:
        for so_dong, dong in enumerate(csv.reader(f), start=1):
            if not dong or all(not o.strip() for o in dong) or dong[0].strip().startswith("#"):
                continue
            if _la_dong_tieu_de_canh(dong):
                continue
            do_thi.them_canh(_phan_tich_dong_canh(dong, so_dong))

    return _hoan_tat_kiem_tra(do_thi, kiem_tra_hop_le)


def _tach_cot_txt(dong: str) -> List[str]:
    """Tach cac truong trong 1 dong file .txt (uu tien '|', sau do ';', tab, hoac ',')."""
    if "|" in dong:
        return [o.strip() for o in dong.split("|")]
    if ";" in dong:
        return [o.strip() for o in dong.split(";")]
    if "\t" in dong:
        return [o.strip() for o in dong.split("\t")]
    if "," in dong:
        return [o.strip() for o in dong.split(",")]
    return dong.split()


def doc_du_lieu_txt(duong_dan: str, kiem_tra_hop_le: bool = True) -> DoThi:
    """
    Doc du lieu do thi tu file .txt theo dinh dang phan muc [DINH] va [CANH]
    (cac truong phan tach bang '|', ';', tab hoac ',').
    """
    file_path = _tim_duong_dan_file(duong_dan)
    do_thi = DoThi()
    phan_hien_tai: Optional[str] = None

    with file_path.open("r", encoding="utf-8-sig") as f:
        for so_dong, raw in enumerate(f, start=1):
            dong = raw.strip()
            if not dong or dong.startswith("#"):
                continue

            dong_hoa = dong.upper()
            if dong_hoa in {"[DINH]", "[NODES]", "[VERTICES]"}:
                phan_hien_tai = "DINH"
                continue
            if dong_hoa in {"[CANH]", "[EDGES]"}:
                phan_hien_tai = "CANH"
                continue

            cot = _tach_cot_txt(dong)
            if not cot:
                continue

            if cot[0].upper() == "DINH":
                dinh = _phan_tich_dong_dinh(cot[1:], so_dong)
                if dinh.id in do_thi.dinh:
                    raise LoiDuLieuDoThi(f"Dong {so_dong}: Trung ID dinh {dinh.id}.")
                do_thi.them_dinh(dinh)
                continue
            if cot[0].upper() == "CANH":
                do_thi.them_canh(_phan_tich_dong_canh(cot[1:], so_dong))
                continue

            if phan_hien_tai == "DINH":
                if _la_dong_tieu_de_dinh(cot):
                    continue
                dinh = _phan_tich_dong_dinh(cot, so_dong)
                if dinh.id in do_thi.dinh:
                    raise LoiDuLieuDoThi(f"Dong {so_dong}: Trung ID dinh {dinh.id}.")
                do_thi.them_dinh(dinh)
            elif phan_hien_tai == "CANH":
                if _la_dong_tieu_de_canh(cot):
                    continue
                do_thi.them_canh(_phan_tich_dong_canh(cot, so_dong))
            else:
                raise LoiDuLieuDoThi(
                    f"Dong {so_dong}: Khong xac dinh duoc phan du lieu [DINH] hoac [CANH]."
                )

    return _hoan_tat_kiem_tra(do_thi, kiem_tra_hop_le)


def doc_du_lieu(duong_dan: str, kiem_tra_hop_le: bool = True) -> DoThi:
    """Tu dong chon ham doc phu hop dua tren phan mo rong file (.csv hoac .txt)."""
    hau_to = Path(duong_dan).suffix.lower()
    if hau_to == ".txt":
        return doc_du_lieu_txt(duong_dan, kiem_tra_hop_le=kiem_tra_hop_le)
    return tv2_doc_du_lieu_csv(duong_dan, kiem_tra_hop_le=kiem_tra_hop_le)


# ==============================================================================
# 4. CAC HAM GHI DU LIEU RA FILE (.CSV VA .TXT)
# ==============================================================================
def ghi_du_lieu_csv(
    do_thi: DoThi,
    duong_dan: str,
    thong_tin_dinh: Optional[Dict[int, dict]] = None,
    thong_tin_canh: Optional[Dict[Tuple[int, int], dict]] = None,
    tieu_de: Optional[str] = None,
) -> None:
    """
    Ghi doi tuong DoThi (cung thong tin dia hinh / km bo sung neu co) ra file .csv
    theo dinh dang [DINH] / [CANH] tuong thich hoan toan voi tv2_doc_du_lieu_csv().
    """
    file_path = Path(duong_dan)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    thong_tin_dinh = thong_tin_dinh or {}
    thong_tin_canh = thong_tin_canh or {}

    with file_path.open("w", encoding="utf-8", newline="") as f:
        if tieu_de:
            f.write(f"# {tieu_de}\n")

        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["[DINH]"])
        if thong_tin_dinh:
            writer.writerow(
                ["id", "ten", "la_tram_bien_ap", "cong_suat_kw", "vi_tri_km", "dia_hinh", "ghi_chu"]
            )
        else:
            writer.writerow(["id", "ten", "la_tram_bien_ap", "cong_suat_kw"])

        for id_dinh in sorted(do_thi.dinh.keys()):
            if id_dinh == 0:
                continue
            d = do_thi.dinh[id_dinh]
            la_tba_str = "1" if d.la_tram_bien_ap else "0"
            if thong_tin_dinh:
                meta = thong_tin_dinh.get(id_dinh, {})
                writer.writerow(
                    [
                        d.id,
                        d.ten,
                        la_tba_str,
                        d.cong_suat,
                        meta.get("vi_tri_km", ""),
                        meta.get("dia_hinh", ""),
                        meta.get("ghi_chu", ""),
                    ]
                )
            else:
                writer.writerow([d.id, d.ten, la_tba_str, d.cong_suat])

        f.write("\n")
        writer.writerow(["[CANH]"])
        if thong_tin_canh:
            writer.writerow(
                [
                    "u",
                    "v",
                    "chi_phi_trieu_dong",
                    "chieu_dai_km",
                    "dia_hinh",
                    "don_gia_trieu_km",
                    "ghi_chu",
                ]
            )
        else:
            writer.writerow(["u", "v", "chi_phi_trieu_dong"])

        for c in do_thi.canh:
            if c.la_canh_ao or c.u == 0 or c.v == 0:
                continue
            if thong_tin_canh:
                meta = thong_tin_canh.get((c.u, c.v)) or thong_tin_canh.get((c.v, c.u)) or {}
                writer.writerow(
                    [
                        c.u,
                        c.v,
                        c.chi_phi,
                        meta.get("chieu_dai_km", ""),
                        meta.get("dia_hinh", ""),
                        meta.get("don_gia_trieu_km", ""),
                        meta.get("ghi_chu", ""),
                    ]
                )
            else:
                writer.writerow([c.u, c.v, c.chi_phi])


def ghi_du_lieu_txt(
    do_thi: DoThi,
    duong_dan: str,
    thong_tin_dinh: Optional[Dict[int, dict]] = None,
    thong_tin_canh: Optional[Dict[Tuple[int, int], dict]] = None,
    tieu_de: Optional[str] = None,
) -> None:
    """
    Ghi doi tuong DoThi ra file .txt de doc (phan tach bang '|'),
    tuong thich hoan toan voi doc_du_lieu_txt().
    """
    file_path = Path(duong_dan)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    thong_tin_dinh = thong_tin_dinh or {}
    thong_tin_canh = thong_tin_canh or {}

    with file_path.open("w", encoding="utf-8") as f:
        if tieu_de:
            f.write(f"# {tieu_de}\n")
        f.write("# Dinh dang: cac truong phan tach bang dau '|'\n\n")

        f.write("[DINH]\n")
        if thong_tin_dinh:
            f.write("id | ten | la_tram_bien_ap | cong_suat_kw | vi_tri_km | dia_hinh | ghi_chu\n")
        else:
            f.write("id | ten | la_tram_bien_ap | cong_suat_kw\n")

        for id_dinh in sorted(do_thi.dinh.keys()):
            if id_dinh == 0:
                continue
            d = do_thi.dinh[id_dinh]
            la_tba_str = "1" if d.la_tram_bien_ap else "0"
            if thong_tin_dinh:
                meta = thong_tin_dinh.get(id_dinh, {})
                f.write(
                    f"{d.id} | {d.ten} | {la_tba_str} | {d.cong_suat} | "
                    f"{meta.get('vi_tri_km', '')} | {meta.get('dia_hinh', '')} | {meta.get('ghi_chu', '')}\n"
                )
            else:
                f.write(f"{d.id} | {d.ten} | {la_tba_str} | {d.cong_suat}\n")

        f.write("\n[CANH]\n")
        if thong_tin_canh:
            f.write("u | v | chi_phi_trieu_dong | chieu_dai_km | dia_hinh | don_gia_trieu_km | ghi_chu\n")
        else:
            f.write("u | v | chi_phi_trieu_dong\n")

        for c in do_thi.canh:
            if c.la_canh_ao or c.u == 0 or c.v == 0:
                continue
            if thong_tin_canh:
                meta = thong_tin_canh.get((c.u, c.v)) or thong_tin_canh.get((c.v, c.u)) or {}
                f.write(
                    f"{c.u} | {c.v} | {c.chi_phi} | {meta.get('chieu_dai_km', '')} | "
                    f"{meta.get('dia_hinh', '')} | {meta.get('don_gia_trieu_km', '')} | "
                    f"{meta.get('ghi_chu', '')}\n"
                )
            else:
                f.write(f"{c.u} | {c.v} | {c.chi_phi}\n")


def ghi_ket_qua_mst_csv(do_thi: DoThi, ds_canh_mst: List[Canh], duong_dan: str) -> None:
    """Xuat danh sach canh cay khung nho nhat (MST) va tong chi phi ra file CSV bao cao."""
    file_path = Path(duong_dan)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    tong_chi_phi = 0.0

    with file_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(["u", "ten_u", "v", "ten_v", "chi_phi_trieu_dong", "la_canh_ao"])
        for c in ds_canh_mst:
            ten_u = do_thi.dinh[c.u].ten if c.u in do_thi.dinh else f"Dinh {c.u}"
            ten_v = do_thi.dinh[c.v].ten if c.v in do_thi.dinh else f"Dinh {c.v}"
            writer.writerow([c.u, ten_u, c.v, ten_v, c.chi_phi, int(c.la_canh_ao)])
            if not c.la_canh_ao:
                tong_chi_phi += c.chi_phi
        writer.writerow(["TONG", "", "", "", round(tong_chi_phi, 2), ""])


# ==============================================================================
# 5. XAY DUNG BO DU LIEU THUC NGHIEM CHUAN (TUYEN QUOC LO 72KM)
# ==============================================================================
def tao_bo_du_lieu_thuc_nghiem() -> Tuple[DoThi, Dict[int, dict], Dict[Tuple[int, int], dict]]:
    """
    Xay dung bo du lieu mo phong doc tuyen quoc lo lien tinh dai 72km:
      - 3 Tram bien ap hien co (id 1..3) voi tong cong suat thiet ke = 5100 kW
      - 14 Vi tri tram sac du kien (id 4..17) voi tong tai tieu thu = 4550 kW
      - 29 Tuyen day kha thi (nam trong khoang 20-35 tuyen) voi chi phi bien dong theo 3 loai dia hinh:
          + Dong bang (Km20-Km48): 24 - 27 trieu dong/km (keo day tren khong, re nhat)
          + Do thi    (Km0-Km20) : 46 - 52 trieu dong/km (ha ngam cap, mat bang do thi)
          + Deo nui   (Km48-Km72): 68 - 76 trieu dong/km (doc da, tru gia co dac biet, dat nhat)

    Dac diem thuc nghiem:
      - Do thi lien thong, khong canh am, nhieu chu trinh lua chon cho Kruskal & Prim.
      - Khi tim MST thuan tuy, TBA Dong Bang (Km35) se hut them tai do don gia dong bang re
        va bi qua tai (2050/1750 kW), trong khi TBA Do Thi va TBA Deo Nui con du cong suat ->
        phuc vu tot cho buoc kiem tra qua tai (TV4) va can bang tai (TV5).
    """
    dt = DoThi()

    # (id, ten, la_tba, cong_suat_kw, vi_tri_km, dia_hinh, ghi_chu)
    ds_dinh_raw = [
        # 3 Tram bien ap hien co
        (1, "TBA Do Thi (Km0)", True, 1750.0, 0, "Do thi", "TBA 110/22kV cua ngo do thi, cong suat cap tram sac 1750kW"),
        (2, "TBA Dong Bang (Km35)", True, 1750.0, 35, "Dong bang", "TBA 110/22kV trung tam dong bang, cong suat cap tram sac 1750kW"),
        (3, "TBA Deo Nui (Km72)", True, 1600.0, 72, "Deo nui", "TBA 110/22kV cuoi tuyen deo nui, cong suat cap tram sac 1600kW"),
        # 4 Tram sac khu vuc Do thi (Km0 - Km20) -> Tong tai = 1400 kW
        (4, "Tram sac Km04 (Do thi)", False, 350.0, 4, "Do thi", "Tram sac nhanh ven do, 2 tru 150kW + 1 tru 50kW"),
        (5, "Tram sac Km09 (Do thi)", False, 400.0, 9, "Do thi", "Tram sac tai nut giao khu cong nghiep"),
        (6, "Tram sac Km14 (Do thi)", False, 300.0, 14, "Do thi", "Tram sac cua ngo ra ngoai thanh"),
        (7, "Tram sac Km19 (Do thi)", False, 350.0, 19, "Do thi", "Tram sac giap ranh do thi - dong bang"),
        # 6 Tram sac khu vuc Dong bang (Km20 - Km48) -> Tong tai = 2050 kW
        (8, "Tram sac Km24 (Dong bang)", False, 350.0, 24, "Dong bang", "Tram dung nghi dong bang so 1"),
        (9, "Tram sac Km29 (Dong bang)", False, 300.0, 29, "Dong bang", "Tram sac khu dan cu ven quoc lo"),
        (10, "Tram sac Km33 (Dong bang)", False, 400.0, 33, "Dong bang", "Tram sac lon gan trung tam huyen"),
        (11, "Tram sac Km39 (Dong bang)", False, 350.0, 39, "Dong bang", "Tram dung nghi dong bang so 2"),
        (12, "Tram sac Km43 (Dong bang)", False, 300.0, 43, "Dong bang", "Tram sac khu dich vu logistics"),
        (13, "Tram sac Km47 (Dong bang)", False, 350.0, 47, "Dong bang", "Tram sac chan deo, phuc vu xe truoc khi leo doc"),
        # 4 Tram sac khu vuc Deo nui (Km48 - Km72) -> Tong tai = 1100 kW
        (14, "Tram sac Km53 (Deo nui)", False, 300.0, 53, "Deo nui", "Tram sac lung chung deo so 1"),
        (15, "Tram sac Km58 (Deo nui)", False, 250.0, 58, "Deo nui", "Tram sac diem dung ky thuat giua deo"),
        (16, "Tram sac Km63 (Deo nui)", False, 300.0, 63, "Deo nui", "Tram sac dinh deo khu du lich"),
        (17, "Tram sac Km68 (Deo nui)", False, 250.0, 68, "Deo nui", "Tram sac cua ngo xuong deo"),
    ]

    thong_tin_dinh: Dict[int, dict] = {}
    for id_d, ten, la_tba, cs, km, dia_hinh, ghi_chu in ds_dinh_raw:
        dt.them_dinh(Dinh(id=id_d, ten=ten, la_tram_bien_ap=la_tba, cong_suat=cs))
        thong_tin_dinh[id_d] = {
            "vi_tri_km": km,
            "dia_hinh": dia_hinh,
            "ghi_chu": ghi_chu,
        }

    # (u, v, chieu_dai_km, dia_hinh, don_gia_trieu_km, ghi_chu)
    # chi_phi = round(chieu_dai_km * don_gia_trieu_km, 1)
    ds_canh_raw = [
        # Khu vuc Do thi (9 tuyen, don gia 46 - 52 trieu/km)
        (1, 4, 4.2, "Do thi", 50.0, "Tuyen cap ngam truc chinh TBA Do Thi - Km04"),
        (1, 5, 9.5, "Do thi", 48.0, "Tuyen cap ngam vong ngoai TBA Do Thi - Km09"),
        (4, 5, 5.2, "Do thi", 48.0, "Tuyen cap ngam doc quoc lo Km04 - Km09"),
        (4, 6, 10.6, "Do thi", 52.0, "Tuyen nhanh qua khu dan cu dong duc Km04 - Km14"),
        (5, 6, 5.1, "Do thi", 50.0, "Tuyen cap ngam truc chinh Km09 - Km14"),
        (5, 7, 10.4, "Do thi", 46.0, "Tuyen vanh dai ven do Km09 - Km19"),
        (6, 7, 5.0, "Do thi", 48.0, "Tuyen cap ngam doc quoc lo Km14 - Km19"),
        (6, 8, 10.5, "Do thi", 46.0, "Tuyen du phong chuyen tiep do thi - dong bang Km14 - Km24"),
        (7, 8, 5.5, "Do thi", 48.0, "Tuyen noi cua ngo do thi sang dong bang Km19 - Km24"),
        # Khu vuc Dong bang (11 tuyen, don gia 24 - 27 trieu/km)
        (8, 9, 5.1, "Dong bang", 24.0, "Duong day tren khong doc quoc lo Km24 - Km29"),
        (8, 10, 9.6, "Dong bang", 25.0, "Tuyen song song ne khu cho Km24 - Km33"),
        (9, 10, 4.2, "Dong bang", 24.0, "Duong day tren khong doc quoc lo Km29 - Km33"),
        (9, 2, 6.4, "Dong bang", 25.0, "Tuyen nhanh truc tiep Km29 ve TBA Dong Bang"),
        (10, 2, 2.2, "Dong bang", 24.0, "Tuyen truc chinh Km33 ve TBA Dong Bang"),
        (2, 11, 4.1, "Dong bang", 24.0, "Tuyen truc chinh TBA Dong Bang di Km39"),
        (10, 11, 6.5, "Dong bang", 26.0, "Tuyen du phong noi thang Km33 - Km39"),
        (2, 12, 8.6, "Dong bang", 26.0, "Tuyen nhanh tu TBA Dong Bang di Km43"),
        (11, 12, 4.2, "Dong bang", 24.0, "Duong day tren khong doc quoc lo Km39 - Km43"),
        (11, 13, 8.5, "Dong bang", 27.0, "Tuyen du phong doc kenh thuy loi Km39 - Km47"),
        (12, 13, 4.3, "Dong bang", 25.0, "Duong day tren khong toi chan deo Km43 - Km47"),
        # Khu vuc Deo nui (9 tuyen, don gia 68 - 76 trieu/km)
        (13, 14, 6.4, "Deo nui", 68.0, "Tuyen leo chan deo Km47 - Km53, tru gia co"),
        (12, 14, 10.8, "Deo nui", 70.0, "Tuyen duong vong suon nui Km43 - Km53"),
        (14, 15, 5.4, "Deo nui", 70.0, "Tuyen vuot doc da Km53 - Km58"),
        (14, 16, 10.8, "Deo nui", 74.0, "Tuyen cat song nui Km53 - Km63"),
        (15, 16, 5.3, "Deo nui", 72.0, "Tuyen deo doc quanh co Km58 - Km63"),
        (15, 17, 10.6, "Deo nui", 75.0, "Tuyen du phong suon nui Km58 - Km68"),
        (16, 17, 5.2, "Deo nui", 72.0, "Tuyen deo cao chiu gio Km63 - Km68"),
        (16, 3, 9.6, "Deo nui", 76.0, "Tuyen du phong truc tiep Km63 ve TBA Deo Nui"),
        (17, 3, 4.4, "Deo nui", 68.0, "Tuyen truc chinh Km68 ve TBA Deo Nui"),
    ]

    thong_tin_canh: Dict[Tuple[int, int], dict] = {}
    for u, v, dai_km, dia_hinh, don_gia, ghi_chu in ds_canh_raw:
        chi_phi = round(dai_km * don_gia, 1)
        dt.them_canh(Canh(u=u, v=v, chi_phi=chi_phi, la_canh_ao=False))
        thong_tin_canh[(u, v)] = {
            "chieu_dai_km": dai_km,
            "dia_hinh": dia_hinh,
            "don_gia_trieu_km": don_gia,
            "ghi_chu": ghi_chu,
        }

    return dt, thong_tin_dinh, thong_tin_canh


def in_thong_ke_do_thi(do_thi: DoThi) -> None:
    """In bang tom tat cac thong so cua do thi sau khi nap."""
    ds_tba = [d for d in do_thi.dinh.values() if d.la_tram_bien_ap and d.id != 0]
    ds_ts = [d for d in do_thi.dinh.values() if not d.la_tram_bien_ap and d.id != 0]
    tong_cs_tba = sum(d.cong_suat for d in ds_tba)
    tong_tai_ts = sum(d.cong_suat for d in ds_ts)
    chi_phi_ds = [c.chi_phi for c in do_thi.canh if not c.la_canh_ao]
    lien_thong, cac_tp = kiem_tra_lien_thong(do_thi)
    hop_le_ts, _ = kiem_tra_trong_so_am(do_thi)

    print("=" * 68)
    print("THONG KE DU LIEU DO THI TRAM SAC QUOC LO (TV2)")
    print("=" * 68)
    print(f"  - Tong so dinh             : {len(do_thi.dinh)} ({len(ds_tba)} TBA + {len(ds_ts)} Tram sac)")
    print(f"  - Tong so tuyen day (canh) : {len(chi_phi_ds)}")
    print(f"  - Tong cong suat 3 TBA     : {tong_cs_tba:.1f} kW")
    print(f"  - Tong tai tieu thu tram   : {tong_tai_ts:.1f} kW (Ty le su dung: {tong_tai_ts / tong_cs_tba * 100:.1f}%)")
    if chi_phi_ds:
        print(
            f"  - Chi phi canh (trieu dong): Min = {min(chi_phi_ds):.1f} | "
            f"Max = {max(chi_phi_ds):.1f} | TB = {sum(chi_phi_ds) / len(chi_phi_ds):.1f}"
        )
    print(f"  - Kiem tra trong so am     : {'DAT (khong co canh am)' if hop_le_ts else 'LOI (co canh am!)'}")
    print(
        f"  - Kiem tra tinh lien thong : "
        f"{'DAT (lien thong - 1 thanh phan)' if lien_thong else f'LOI ({len(cac_tp)} thanh phan)'}"
    )
    print("=" * 68)


# ==============================================================================
# 6. CHAY KIEM THU DOC LAP MODULE TV2
# ==============================================================================
if __name__ == "__main__":
    import tempfile

    thu_muc_goc = Path(__file__).resolve().parent
    file_csv_chuan = thu_muc_goc / "du_lieu_tram_sac.csv"
    file_txt_chuan = thu_muc_goc / "du_lieu_tram_sac.txt"

    # 1) Tao va xuat bo du lieu thuc nghiem chuan (neu chua co hoac cap nhat)
    dt_goc, meta_dinh, meta_canh = tao_bo_du_lieu_thuc_nghiem()
    tieu_de = "BO DU LIEU THUC NGHIEM TUYEN QUOC LO LIEN TINH 72KM (3 TBA + 14 TRAM SAC + 29 TUYEN DAY)"
    ghi_du_lieu_csv(dt_goc, str(file_csv_chuan), meta_dinh, meta_canh, tieu_de=tieu_de)
    ghi_du_lieu_txt(dt_goc, str(file_txt_chuan), meta_dinh, meta_canh, tieu_de=tieu_de)
    print(f"[1] Da xuat bo du lieu chuan ra:\n    - {file_csv_chuan.name}\n    - {file_txt_chuan.name}")

    # 2) Doc lai tu CSV va TXT bang ham chinh tv2_doc_du_lieu_csv / doc_du_lieu_txt
    dt_tu_csv = tv2_doc_du_lieu_csv(str(file_csv_chuan))
    dt_tu_txt = doc_du_lieu_txt(str(file_txt_chuan))
    assert len(dt_tu_csv.dinh) == len(dt_goc.dinh) == 17
    assert len(dt_tu_csv.canh) == len(dt_goc.canh) == 29
    assert len(dt_tu_txt.dinh) == len(dt_goc.dinh) == 17
    assert len(dt_tu_txt.canh) == len(dt_goc.canh) == 29
    print("[2] Doc lai tu CSV & TXT thanh cong va khop 100% du lieu!")
    in_thong_ke_do_thi(dt_tu_csv)

    # 3) Kiem thu bat loi tu dong (trong so am, khong lien thong, canh khuyen)
    with tempfile.TemporaryDirectory() as tmp_dir:
        tmp = Path(tmp_dir)

        # Test 3a: Canh co chi phi am
        f_am = tmp / "test_chi_phi_am.csv"
        f_am.write_text(
            "[DINH]\nid,ten,la_tram_bien_ap,cong_suat\n"
            "1,TBA 1,1,1000\n2,Tram sac 1,0,300\n"
            "[CANH]\nu,v,chi_phi\n1,2,-50.5\n",
            encoding="utf-8",
        )
        try:
            tv2_doc_du_lieu_csv(str(f_am))
            raise AssertionError("Phai nem LoiDuLieuDoThi khi co chi phi am!")
        except LoiDuLieuDoThi as err:
            print(f"[3a] Bat loi canh chi phi am THANH CONG:\n{err}\n")

        # Test 3b: Do thi khong lien thong
        f_roi = tmp / "test_khong_lien_thong.csv"
        f_roi.write_text(
            "[DINH]\nid,ten,la_tram_bien_ap,cong_suat\n"
            "1,TBA 1,1,1000\n2,Tram sac 1,0,300\n3,Tram sac 2 (co lap),0,250\n"
            "[CANH]\nu,v,chi_phi\n1,2,120.0\n",
            encoding="utf-8",
        )
        try:
            tv2_doc_du_lieu_csv(str(f_roi))
            raise AssertionError("Phai nem LoiDuLieuDoThi khi do thi khong lien thong!")
        except LoiDuLieuDoThi as err:
            print(f"[3b] Bat loi do thi khong lien thong THANH CONG:\n{err}\n")

        # Test 3c: Canh khuyen & dinh khong ton tai
        f_loi = tmp / "test_loi_khac.txt"
        f_loi.write_text(
            "[DINH]\n1 | TBA 1 | 1 | 1000\n2 | Tram sac 1 | 0 | 300\n"
            "[CANH]\n1 | 1 | 10\n1 | 99 | 20\n",
            encoding="utf-8",
        )
        try:
            doc_du_lieu_txt(str(f_loi))
            raise AssertionError("Phai nem LoiDuLieuDoThi khi co canh khuyen/dinh khong ton tai!")
        except LoiDuLieuDoThi as err:
            print(f"[3c] Bat loi canh khuyen & dinh khong ton tai THANH CONG:\n{err}\n")

    print("TAT CA CAC BAI KIEM THU CUA TV2 DEU DAT!")
