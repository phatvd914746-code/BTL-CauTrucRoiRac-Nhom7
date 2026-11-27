from typing import List

from models import Canh, DoThi
from tv2_io import (
    LoiDuLieuDoThi,
    doc_du_lieu,
    ghi_du_lieu_csv,
    in_thong_ke_do_thi,
    tao_bo_du_lieu_thuc_nghiem,
    tv2_doc_du_lieu_csv,
)
from tv3_kruskal import tv3_chay_kruskal, xuat_danh_sach_thi_cong
from tv4_prim import (
    duong_cap_dien,
    tv4_kiem_tra_qua_tai,
    tv4_so_sanh_voi_kruskal,
    tv4_tach_cay_con,
)
from tv5_can_bang import tv5_can_bang_tai, xuat_so_do_truoc_sau
from xu_ly_dinh_ao import tach_cay_con_theo_tba, tao_do_thi_co_dinh_ao


def main():
    # Tự động tạo file CSV chuẩn của TV2 nếu trong thư mục chưa có
    try:
        do_thi_goc = tv2_doc_du_lieu_csv("du_lieu_tram_sac.csv")
    except FileNotFoundError:
        dt_mau, meta_dinh, meta_canh = tao_bo_du_lieu_thuc_nghiem()
        ghi_du_lieu_csv(dt_mau, "du_lieu_tram_sac.csv", meta_dinh, meta_canh)
        do_thi_goc = tv2_doc_du_lieu_csv("du_lieu_tram_sac.csv")

    do_thi_ao = None
    mst_ket_qua: List[Canh] = []

    while True:
        print("\n" + "=" * 65)
        print("HE THONG TOI UU KET NOI TRAM SAC XE DIEN QUOC LO (DE TAI 7)")
        print("=" * 65)
        print("1. Nap du lieu tu file CSV/TXT & Kiem tra do thi (TV2)")
        print("2. Them dinh ao (id=0) & Xem thong tin do thi mo rong (TV1)")
        print("3. Tim MST bang Kruskal & Prim, so sanh hieu nang (TV3 & TV4)")
        print("4. Tach cay con theo Tram bien ap & Kiem tra qua tai (TV1 & TV4)")
        print("5. Xu ly can bang tai khi vuot cong suat & Xuat so do SVG (TV5)")
        print("0. Thoat")

        chon = input("Nhap lua chon cua ban: ").strip()

        if chon == "1":
            ten_file = input("Nhap ten file du lieu (Enter de dung 'du_lieu_tram_sac.csv'): ").strip()
            if not ten_file:
                ten_file = "du_lieu_tram_sac.csv"
            try:
                do_thi_goc = doc_du_lieu(ten_file)
            except FileNotFoundError:
                print(f"-> LOI: Khong tim thay file '{ten_file}'.")
                continue
            except LoiDuLieuDoThi as loi:
                print(f"-> DU LIEU KHONG HOP LE:\n{loi}")
                continue

            do_thi_ao = None
            mst_ket_qua = []
            in_thong_ke_do_thi(do_thi_goc)

        elif chon == "2":
            do_thi_ao = tao_do_thi_co_dinh_ao(do_thi_goc)
            canh_ao = [c for c in do_thi_ao.canh if c.la_canh_ao]
            print(f"-> Da them dinh ao id=0. Tong so dinh: {len(do_thi_ao.dinh)}, Tong so canh: {len(do_thi_ao.canh)}")
            for c in canh_ao:
                print(f"   + Canh ao: Dinh 0 <---> {do_thi_ao.dinh[c.v].ten} (Chi phi: {c.chi_phi})")

        elif chon == "3":
            if do_thi_ao is None:
                do_thi_ao = tao_do_thi_co_dinh_ao(do_thi_goc)

            print("\n--- DOI CHIEU THUAT TOAN PRIM VA KRUSKAL ---")
            tv4_so_sanh_voi_kruskal(do_thi_ao, tv3_chay_kruskal)

            mst_ket_qua = tv3_chay_kruskal(do_thi_ao)
            xuat_danh_sach_thi_cong(mst_ket_qua, do_thi_ao)

        elif chon == "4":
            if not mst_ket_qua:
                print("-> Ban can chay Buoc 3 truoc de tim cay khung nho nhat (MST)!")
                continue

            phan_cum = tach_cay_con_theo_tba(do_thi_goc, mst_ket_qua)
            print("\n--- KET QUA PHAN NHOM & KIEM TRA TAI TRONG TRAM BIEN AP ---")
            tv4_kiem_tra_qua_tai(do_thi_goc, phan_cum)

            kq_tach_tv4 = tv4_tach_cay_con(do_thi_goc, mst_ket_qua)
            print("\n--- TUYEN CAP DIEN CHI TIET CHO TUNG TRAM SAC ---")
            for id_ts in sorted(kq_tach_tv4.truy_vet):
                tuyen = duong_cap_dien(kq_tach_tv4, id_ts)
                ten_tuyen = " -> ".join(do_thi_goc.dinh[i].ten for i in tuyen)
                print(f"   * {ten_tuyen}")

        elif chon == "5":
            if not mst_ket_qua:
                print("-> Ban can chay Buoc 3 truoc de tim cay khung nho nhat (MST)!")
                continue

            print("\n--- XU LY CAN BANG TAI TRAM BIEN AP ---")
            kq = tv5_can_bang_tai(do_thi_goc, mst_ket_qua)
            print(f"-> Chi phi MST ban dau     : {kq.chi_phi_ban_dau:.1f} trieu dong")
            print(f"-> Chi phi sau can bang tai: {kq.chi_phi_sau_can_bang:.1f} trieu dong "
                  f"(Tang them: +{kq.chi_phi_tang_them:.1f} trieu dong)")

            if not kq.dieu_chuyen:
                print("-> Khong phat sinh dieu chuyen nao (cac TBA deu an toan hoac khong the chuyen them).")
            else:
                print("-> Chi tiet cac tram sac da duoc dieu chuyen:")
                for dc in kq.dieu_chuyen:
                    ten_ts = do_thi_goc.dinh[dc.tram_sac].ten
                    ten_cu = do_thi_goc.dinh[dc.tba_cu].ten
                    ten_moi = do_thi_goc.dinh[dc.tba_moi].ten
                    print(f"   + Chuyen [{ten_ts}]: {ten_cu} ---> {ten_moi} "
                          f"(Chi phi tang: +{dc.chi_phi_tang_them:.1f} trieu)")

            if kq.con_qua_tai:
                print("-> CANH BAO: Van con TBA bi qua tai do het du phong, can nang cap cong suat tram!")

            file_truoc, file_sau = xuat_so_do_truoc_sau(do_thi_goc, kq)
            print(f"-> Da xuat 2 file so do minh hoa: '{file_truoc}' va '{file_sau}'")

        elif chon == "0":
            print("Ket thuc chuong trinh.")
            break
        else:
            print("Lua chon khong hop le, vui long nhap lai.")


if __name__ == "__main__":
    main()