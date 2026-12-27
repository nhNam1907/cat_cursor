# Cursor Cat MVP

MVP Windows cho "cat cursor": mot lop phu trong suot, khong chan thao tac chuot, voi 6 trang thai hoat hoa goc lay cam hung tu video tham chieu.

## Chay

```powershell
python .\cursor_cat.py
```

Mo `start_cursor_cat.bat` de chay nen khong hien cua so terminal. Thoat app o bat ky dau bang `Ctrl+Shift+Q`.

## Skin va Playground

- Co 2 skin vector goc: `Black cat` va `Orange cat`.
- Playground mo san khi app chay. Co 3 tab: `Playground` de chon skin va 16 trang thai, `Sprite sheet` de xem cac key pose cua trang thai dang chon, va `Mechanism` de xem khung xương 2D.
- Playground co D-pad 8 huong, timeline, toc do `0.25x`/`0.5x`/`1x`, nut dung/chay va `Show bones`.
- Dong Playground de an no, va dung `Ctrl+Shift+P` o bat ky dau de an/hien lai. Cua so nay la cua so binh thuong nen co the click de chon nut; overlay tren desktop van click-through.

## Trang thai

- `idle`: dung yen, duoi du dua va thinh thoang co chu `z`.
- `walk`: di chuyen vua phai.
- `run`: di chuyen nhanh, buoc dai hon.
- `click`: phan hoi nhanh khi click trai, phai hoac giua.
- `scroll`: hieu ung vong cuon theo banh xe chuot.
- `drag`: meo keo cuon len khi keo chuot qua nguong 12 px.
- Playground bo sung 16 trang thai: `idle`, `walk`, `run`, `sit`, `loading`, `lie_down`, `sleep`, `wake_up`, `left_paw`, `right_paw`, `both_paws`, `spin_fall`, `purr`, `stretch`, `meow` va `roll`.

## Nguyen tac hoat dong

- Theo doi nut chuot va banh xe bang Windows low-level mouse hook, chi dung de doi animation; app khong chan, sua, luu hay gui input di dau ca.
- Meo theo khoang cach thuc den cursor: tren 250 px thi `run`, 40-250 px thi `walk`, gan hon thi `idle`; sau 10 giay khong di chuyen se lan luot `sit`, `lie_down`, roi `sleep`.
- Overlay tu dong chuyen sang monitor dang chua chuot, nen hoat dong ca khi cac man hinh co do phan giai, DPI hoac vi tri lech nhau.
- Xu ly `HTTRANSPARENT` cua Windows dam bao moi click di xuong ung dung ben duoi; meo khong nhan input.
- Khong can cai them thu vien Python. Yeu cau Windows va Python 3.10+.

## Animation engine

- Meo dung sprite sheet du lieu goc va noi suy giua cac key pose de chan, duoi va than chuyen dong mem hon.
- Pose duoc xoay theo 8 huong (Bac, Dong Bac, Dong, Dong Nam, Nam, Tay Nam, Tay, Tay Bac) de phan hoi chuyen dong doc va cheo, khong chi trai/phai.
- Duong di van nhan du 8 huong, nhung meo tren desktop luon dung ngang va phan chieu trai/phai theo cursor. Vi vay dau luon huong ve phia chuot, chan luon nam duoi than va khong bi xoay chinh dien hay lon nguoc khi di cheo.
- Khi doi hanh dong, animation bat dau lai o frame dau de phan hoi click, cuon va keo ro rang.

## Gioi han MVP

- App khong ve tren UAC Secure Desktop va mot so game fullscreen - day la gioi han bao mat cua Windows.
- Sprite sheet hien duoc bieu dien bang pose vector de app khong phu thuoc vao thu vien ngoai.
