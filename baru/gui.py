import threading

import pandas as pd
import tkinter as tk
from tkinter import ttk
from PIL import Image, ImageTk

import data_wisata as data
import collaborative_filtering

data.cek_file()
GAMBAR_DIR = data.GAMBAR_DIR

DATA_WISATA = data.bangun_data_wisata()
INDEX_WISATA = {d["nama"].lower(): d for d in DATA_WISATA}

KATEGORI_PILIHAN = ["Wisata Alam", "Wisata Budaya", "Wisata Buatan", "Minat Khusus", "Desa Wisata"]
JUMLAH_REKOMENDASI = 10
USER_ID = "USER_BARU"

# ==================== PALET WARNA ====================
BG_COLOR     = "#EFEAE1"
PRIMARY      = "#1B2A41"
SECONDARY    = "#C9A227"
SECONDARY_HO = "#B08D1F"
TEXT_DARK    = "#1B2A41"
TEXT_MUTED   = "#6B7A8F"
TEXT_LIGHT   = "#F5F1E8"
ACCENT       = "#7A8B99"
CARD_BG      = "#FFFFFF"
CARD_BORDER  = "#E6E1D6"
CARD_HOVER   = "#FBF9F4"
SHADOW       = "#DCD6C9"
IMAGE_BG     = "#E8E3D7"


_cache_gambar = {}

def cari_gambar(nama):
    for ext in (".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"):
        p = GAMBAR_DIR / f"{nama}{ext}"
        if p.exists():
            return p
    nama_low = nama.lower()
    for p in GAMBAR_DIR.iterdir():
        if p.is_file() and p.stem.lower() == nama_low:
            return p
    return None


def load_thumb(nama, ukuran=(380, 180)):
    key = (nama, ukuran)
    if key in _cache_gambar:
        return _cache_gambar[key]

    path = cari_gambar(nama)
    if path is None:
        _cache_gambar[key] = None
        return None

    try:
        img = Image.open(path).convert("RGB")
        tw, th = ukuran
        w, h = img.size
        if w / h > tw / th:
            nw = int(h * tw / th)
            left = (w - nw) // 2
            img = img.crop((left, 0, left + nw, h))
        else:
            nh = int(w * th / tw)
            top = (h - nh) // 2
            img = img.crop((0, top, w, top + nh))
        img = img.resize(ukuran, Image.LANCZOS)
        photo = ImageTk.PhotoImage(img)
        _cache_gambar[key] = photo
        return photo
    except Exception as e:
        print(f"⚠ Gagal memuat {path}: {e}")
        _cache_gambar[key] = None
        return None



def top_wisata_kategori(kategori, n=3):
    """n wisata dengan rating Gmaps tertinggi pada satu kategori."""
    cocok = [d for d in DATA_WISATA if d["kategori"].lower() == kategori.lower()]
    cocok.sort(key=lambda d: d["rating"] if d["rating"] == d["rating"] else 0.0, reverse=True)
    return cocok[:n]


# ==================== APLIKASI ====================
class AplikasiWisata(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Rekomendasi Wisata Magelang")
        self._set_zoomed()
        self.configure(bg=BG_COLOR)
        self.minsize(980, 640)

        self._canvas = None
        self._current_cols = 2

        self._card_widgets = []
        self._gambar_refs = []
        self._popup = None

        self._items_tampil = []
        self._items_rekom = []
        self._mode = "rekomendasi"   # atau "semua"
        self._sedang_hitung = False
        self._thread = None
        self._hasil_thread = None

        self._mulai_pilih_wisata()

    # ---------- helper: zoomed lintas OS ----------
    def _set_zoomed(self):
        try:
            self.state("zoomed")              # Windows
            return
        except tk.TclError:
            pass
        try:
            self.attributes("-zoomed", True)  # Linux (X11)
            return
        except tk.TclError:
            pass
        try:
            sw = self.winfo_screenwidth()
            sh = self.winfo_screenheight()
            self.geometry(f"{int(sw * 0.9)}x{int(sh * 0.9)}+{int(sw * 0.05)}+{int(sh * 0.05)}")
        except Exception:
            pass

    # ==================== pilih 1 wisata per kategori ====================
    def _mulai_pilih_wisata(self):
        daftar = [(k, top_wisata_kategori(k)) for k in KATEGORI_PILIHAN]
        self._pilih_daftar = [(k, items) for k, items in daftar if items]
        self._pilih_langkah = 0
        self._pilih_hasil = {}
        self._pilih_ref = []

        if not self._pilih_daftar:
            self._selesai_pilih()
            return

        self._pilih_frame = tk.Frame(self, bg=BG_COLOR)
        self._pilih_frame.pack(fill="both", expand=True)
        self._tampil_langkah_pilih()

    def _tampil_langkah_pilih(self):
        frame = self._pilih_frame
        for w in frame.winfo_children():
            w.destroy()
        self._pilih_ref.clear()

        kategori, items = self._pilih_daftar[self._pilih_langkah]
        total = len(self._pilih_daftar)
        idx = self._pilih_langkah

        header = tk.Frame(frame, bg=PRIMARY, height=110)
        header.pack(fill="x")
        header.pack_propagate(False)
        tk.Frame(frame, bg=SECONDARY, height=3).pack(fill="x")

        inner = tk.Frame(header, bg=PRIMARY)
        inner.pack(fill="both", expand=True, padx=40, pady=20)
        left = tk.Frame(inner, bg=PRIMARY)
        left.pack(side="left", fill="y")
        tk.Label(left, text=f"✈  {kategori}", bg=PRIMARY, fg=TEXT_LIGHT, font=("Georgia", 22, "bold")).pack(anchor="w")
        right = tk.Frame(inner, bg=PRIMARY)
        right.pack(side="right", fill="y")
        tk.Label(right, text=f"{idx + 1} / {total}", bg=PRIMARY, fg=TEXT_LIGHT, font=("Georgia", 22, "bold")).pack(anchor="e")
        tk.Label(right, text="langkah", bg=PRIMARY, fg=SECONDARY, font=("Segoe UI", 9)).pack(anchor="e")

        footer = tk.Frame(frame, bg=BG_COLOR)
        footer.pack(side="bottom", fill="x", padx=40, pady=(0, 24))

        lbl_info = tk.Label(footer, text="", bg=BG_COLOR, fg=TEXT_MUTED, font=("Segoe UI", 10))
        lbl_info.pack(side="left")

        btn_lanjut = tk.Button(footer, text="Selesai  ✓" if idx == total - 1 else "Lanjut  →",
                               font=("Segoe UI", 11, "bold"), bg=SECONDARY, fg=PRIMARY,
                               activebackground=SECONDARY_HO, activeforeground=PRIMARY,
                               disabledforeground=TEXT_MUTED, relief="flat", bd=0,
                               padx=24, pady=8, command=self._pilih_lanjut)
        btn_lanjut.pack(side="right")

        if idx > 0:
            tk.Button(footer, text="←  Kembali", font=("Segoe UI", 11), bg=CARD_BG, fg=PRIMARY,
                      activebackground=CARD_HOVER, relief="flat", bd=0, padx=20, pady=8,
                      cursor="hand2", command=self._pilih_kembali).pack(side="right", padx=(0, 12))

        refreshers = []

        def update_tombol():
            dipilih = self._pilih_hasil.get(kategori)
            if dipilih:
                lbl_info.config(text=f"Dipilih: {dipilih}")
                btn_lanjut.config(state="normal", bg=SECONDARY, cursor="hand2")
            else:
                lbl_info.config(text="Belum ada yang dipilih")
                btn_lanjut.config(state="disabled", bg=SHADOW, cursor="arrow")

        # judul + kartu dalam satu wadah, dipusatkan di tengah layar
        tengah = tk.Frame(frame, bg=BG_COLOR)
        tengah.pack(expand=True)

        tk.Label(tengah, text="PILIH 1 WISATA", bg=BG_COLOR, fg=PRIMARY,
                 font=("Georgia", 32, "bold")).pack(pady=(0, 6))
        tk.Frame(tengah, bg=SECONDARY, width=90, height=4).pack(pady=(0, 18))

        grid = tk.Frame(tengah, bg=BG_COLOR)
        grid.pack()

        for col, data in enumerate(items):
            self._buat_card_pilih(grid, data, col, kategori, refreshers, update_tombol)

        update_tombol()

    def _buat_card_pilih(self, parent, data, col, kategori, refreshers, update_tombol):
        nama = data["nama"]

        outer = tk.Frame(parent, bg=SHADOW)
        outer.grid(row=0, column=col, sticky="nsew", padx=10, pady=10)

        card = tk.Frame(outer, bg=CARD_BG)
        card.pack(fill="both", expand=True, padx=3, pady=3)

        thumb = load_thumb(nama, ukuran=(300, 200))
        if thumb is not None:
            self._pilih_ref.append(thumb)
            lbl_img = tk.Label(card, image=thumb, bg=IMAGE_BG, bd=0)
            lbl_img.image = thumb
            lbl_img.pack(fill="x")
            area_img = [lbl_img]
        else:
            ph = tk.Frame(card, bg=IMAGE_BG, width=300, height=200)
            ph.pack(fill="x")
            ph.pack_propagate(False)
            lbl_ph = tk.Label(ph, text="gambar belum tersedia", bg=IMAGE_BG, fg=TEXT_MUTED, font=("Segoe UI", 10, "italic"))
            lbl_ph.pack(expand=True)
            area_img = [ph, lbl_ph]

        body = tk.Frame(card, bg=CARD_BG)
        body.pack(fill="both", expand=True, padx=16, pady=12)

        lbl_nama = tk.Label(body, text=nama, bg=CARD_BG, fg=PRIMARY, font=("Georgia", 13, "bold"), wraplength=270, justify="left", anchor="w")
        lbl_nama.pack(fill="x")
        lbl_rating = tk.Label(body, text=f"⭐ {data['rating']:.1f} / 5.0", bg=CARD_BG, fg=SECONDARY, font=("Segoe UI", 9, "bold"), anchor="w")
        lbl_rating.pack(fill="x", pady=(6, 0))
        lbl_meta = tk.Label(body, text=f"📍 {data['lokasi']}   •   🎟 {data['harga']}", bg=CARD_BG, fg=TEXT_MUTED, font=("Segoe UI", 9), anchor="w")
        lbl_meta.pack(fill="x", pady=(4, 0))

        status = tk.Label(card, text="", font=("Segoe UI", 9, "bold"), pady=6)
        status.pack(fill="x", side="bottom")

        def refresh():
            if self._pilih_hasil.get(kategori) == nama:
                outer.config(bg=SECONDARY)
                status.config(text="✓ Dipilih", bg=SECONDARY, fg=PRIMARY)
            else:
                outer.config(bg=SHADOW)
                status.config(text="Klik untuk memilih", bg=CARD_BG, fg=TEXT_MUTED)

        def pilih(_=None):
            if self._pilih_hasil.get(kategori) == nama:
                self._pilih_hasil.pop(kategori, None)
            else:
                self._pilih_hasil[kategori] = nama
            for r in refreshers:
                r()
            update_tombol()

        for w in [card, body, lbl_nama, lbl_rating, lbl_meta, status] + area_img:
            w.bind("<Button-1>", pilih)
            try:
                w.configure(cursor="hand2")
            except tk.TclError:
                pass

        refreshers.append(refresh)
        refresh()

    def _pilih_lanjut(self):
        if self._pilih_langkah < len(self._pilih_daftar) - 1:
            self._pilih_langkah += 1
            self._tampil_langkah_pilih()
        else:
            self._selesai_pilih()

    def _pilih_kembali(self):
        if self._pilih_langkah > 0:
            self._pilih_langkah -= 1
            self._tampil_langkah_pilih()

    # ==================== hubungan GUI -> rekomendasi ====================
    def _selesai_pilih(self):
        if getattr(self, "_pilih_frame", None) is not None:
            self._pilih_frame.destroy()
            self._pilih_frame = None
        self._pilih_ref.clear()
        print("Pilihan pengguna:", self._pilih_hasil)

        self._build_header()
        self._build_list_area()
        self.update_idletasks()

        tempat_suka = list(self._pilih_hasil.values())
        if not tempat_suka:
            self._items_rekom = sorted(DATA_WISATA, key=lambda d: d["rating"], reverse=True)[:JUMLAH_REKOMENDASI]
            self._items_tampil = self._items_rekom
            self._render(self._items_tampil)
            return

        # hitung rekomendasi di thread terpisah agar GUI tidak membeku
        self._sedang_hitung = True
        self.header_counter.config(text="…")
        self._tampil_loading()
        self._hasil_thread = None
        self._thread = threading.Thread(target=self._worker_rekomendasi, args=(tempat_suka,), daemon=True)
        self._thread.start()
        self.after(200, self._cek_thread)

    def _worker_rekomendasi(self, tempat_suka):
        try:
            _, matrix = data.baca_data()
            valid = [t for t in tempat_suka if t in matrix.columns]
            if not valid:
                raise ValueError("Tidak ada pilihan yang cocok dengan nama tempat di dataset rating.")
            pred = collaborative_filtering.rekomendasi(USER_ID, valid, JUMLAH_REKOMENDASI)
            self._hasil_thread = ("ok", pred)
        except Exception as e:
            self._hasil_thread = ("err", e)

    def _cek_thread(self):
        if self._thread is not None and self._thread.is_alive():
            self.after(200, self._cek_thread)
            return

        self._sedang_hitung = False
        status, isi = self._hasil_thread if self._hasil_thread else ("err", "tidak ada hasil")
        items = []
        if status == "ok":
            for nama, skor in isi.items():
                d = INDEX_WISATA.get(str(nama).strip().lower())
                if d is not None:
                    item = dict(d)
                    item["prediksi"] = float(skor)
                    items.append(item)
        else:
            print("⚠ Rekomendasi gagal:", isi)

        if not items:  # fallback: rating Gmaps tertinggi
            items = sorted(DATA_WISATA, key=lambda d: d["rating"], reverse=True)[:JUMLAH_REKOMENDASI]

        self._items_rekom = items
        if self._mode == "rekomendasi":      # kalau pengguna sedang di tab "Semua", jangan ditimpa
            self._items_tampil = items
            self._render(items)

    def _tampil_loading(self):
        for w in self.list_frame.winfo_children():
            w.destroy()
        box = tk.Frame(self.list_frame, bg=BG_COLOR)
        box.pack(fill="x", pady=80)
        tk.Label(box, text="Menyusun rekomendasi untukmu…", bg=BG_COLOR, fg=PRIMARY,
                 font=("Georgia", 16, "bold")).pack()
        tk.Label(box, text="Proses ini bisa memakan waktu beberapa saat", bg=BG_COLOR, fg=TEXT_MUTED,
                 font=("Segoe UI", 10)).pack(pady=(6, 0))
        self.after(1, self._update_scrollregion)

    # ==================== tampilan hasil ====================
    def _build_header(self):
        header = tk.Frame(self, bg=PRIMARY, height=110)
        header.pack(fill="x")
        header.pack_propagate(False)

        tk.Frame(self, bg=SECONDARY, height=3).pack(fill="x")

        inner = tk.Frame(header, bg=PRIMARY)
        inner.pack(fill="both", expand=True, padx=40, pady=20)

        left = tk.Frame(inner, bg=PRIMARY)
        left.pack(side="left", fill="y")

        tk.Label(left, text="✈  Rekomendasi Wisata Magelang", bg=PRIMARY, fg=TEXT_LIGHT, font=("Georgia", 22, "bold")).pack(anchor="w")
        tk.Label(left, text="Dipilihkan khusus berdasarkan wisata favoritmu", bg=PRIMARY, fg=SECONDARY, font=("Georgia", 11, "italic")).pack(anchor="w", pady=(4, 0))

        right = tk.Frame(inner, bg=PRIMARY)
        right.pack(side="right", fill="y")

        self.header_counter = tk.Label(right, text="0", bg=PRIMARY, fg=TEXT_LIGHT, font=("Georgia", 22, "bold"))
        self.header_counter.pack(anchor="e")
        self.header_sub = tk.Label(right, text="rekomendasi untukmu", bg=PRIMARY, fg=SECONDARY, font=("Segoe UI", 9))
        self.header_sub.pack(anchor="e")

        # ----- menu tab: Rekomendasi / Semua Wisata -----
        tabbar = tk.Frame(self, bg=BG_COLOR)
        tabbar.pack(fill="x", padx=40, pady=(16, 0))
        self._tab_btn = {}
        for kunci, teks in (("rekomendasi", "✨  Rekomendasi untukmu"), ("semua", "🗺  Semua Wisata")):
            b = tk.Button(tabbar, text=teks, font=("Segoe UI", 10, "bold"), relief="flat", bd=0,
                          padx=20, pady=8, cursor="hand2",
                          command=lambda k=kunci: self._set_mode(k))
            b.pack(side="left", padx=(0, 8))
            self._tab_btn[kunci] = b
        self._update_tab_style()

    def _update_tab_style(self):
        for kunci, b in self._tab_btn.items():
            if kunci == self._mode:
                b.config(bg=PRIMARY, fg=TEXT_LIGHT, activebackground=PRIMARY, activeforeground=TEXT_LIGHT)
            else:
                b.config(bg=CARD_BG, fg=PRIMARY, activebackground=CARD_HOVER, activeforeground=PRIMARY)

    def _set_mode(self, mode):
        if mode == self._mode:
            return
        self._mode = mode
        self._update_tab_style()
        if mode == "semua":
            self.header_sub.config(text="destinasi wisata")
            self._items_tampil = sorted(DATA_WISATA, key=lambda d: d["rating"], reverse=True)
            self._render(self._items_tampil)
        else:
            self.header_sub.config(text="rekomendasi untukmu")
            if self._sedang_hitung:          # hasil rekomendasi belum selesai
                self.header_counter.config(text="…")
                self._tampil_loading()
            else:
                self._items_tampil = self._items_rekom
                self._render(self._items_tampil)

    def _build_list_area(self):
        wrapper = tk.Frame(self, bg=BG_COLOR)
        wrapper.pack(fill="both", expand=True, padx=40, pady=(24, 20))

        self._canvas = tk.Canvas(wrapper, bg=BG_COLOR, highlightthickness=0, yscrollincrement=20)
        self._scrollbar = ttk.Scrollbar(wrapper, orient="vertical", command=self._canvas.yview)
        self.list_frame = tk.Frame(self._canvas, bg=BG_COLOR)

        self._canvas_window = self._canvas.create_window((0, 0), window=self.list_frame, anchor="nw")
        self._canvas.configure(yscrollcommand=self._scrollbar.set)

        self._canvas.pack(side="left", fill="both", expand=True)
        self._canvas.bind("<Configure>", self._on_canvas_resize)

        self._canvas.bind("<Enter>", self._bind_mousewheel)
        self._canvas.bind("<Leave>", self._unbind_mousewheel)

    def _bind_mousewheel(self, _=None):
        self._canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _unbind_mousewheel(self, _=None):
        self._canvas.unbind_all("<MouseWheel>")

    def _on_mousewheel(self, event):
        first, last = self._canvas.yview()

        if last >= 1.0 and event.delta < 0:
            return "break"
        if first <= 0.0 and event.delta > 0:
            return "break"

        if abs(event.delta) < 120:
            step = -event.delta
        else:
            step = -int(event.delta / 120)
        if step == 0:
            return "break"

        self._canvas.yview_scroll(step, "units")
        return "break"

    def _on_canvas_resize(self, event):
        self._canvas.itemconfig(self._canvas_window, width=event.width)
        w = event.width
        cols = 3 if w >= 1200 else (2 if w >= 780 else 1)
        menunggu = self._sedang_hitung and self._mode == "rekomendasi"
        if cols != self._current_cols and not menunggu:
            self._current_cols = cols
            self._render(self._items_tampil)
        else:
            if not menunggu:
                self._current_cols = cols
            self.after(1, self._update_scrollregion)

    def _update_scrollregion(self):
        if not self._canvas.winfo_exists():
            return
        self.list_frame.update_idletasks()
        tinggi = self.list_frame.winfo_reqheight()
        lebar = self._canvas.winfo_width()
        self._canvas.configure(scrollregion=(0, 0, lebar, tinggi))

    def _render(self, items):
        yview = self._canvas.yview()
        for w in self.list_frame.winfo_children():
            w.destroy()
        self._card_widgets.clear()
        self._gambar_refs.clear()

        self.header_counter.config(text=str(len(items)))

        if not items:
            self._render_empty()
            self.after(1, self._update_scrollregion)
            self._canvas.yview_moveto(0)
            return

        cols = self._current_cols
        for c in range(3):
            self.list_frame.grid_columnconfigure(c, weight=0)
        for c in range(cols):
            self.list_frame.grid_columnconfigure(c, weight=1, uniform="card")

        self.update_idletasks()
        lebar_canvas = self._canvas.winfo_width()
        if lebar_canvas < 50:
            lebar_canvas = max(self.winfo_width() - 80, 600)
        lebar_card = max(260, (lebar_canvas - (cols * 20 + 20)) // max(cols, 1))
        wrap_desc = max(180, lebar_card - 50)
        wrap_judul = max(140, lebar_card - 130)

        for idx, data in enumerate(items):
            row, col = divmod(idx, cols)
            info = self._buat_card(data, row, col, wrap_desc, wrap_judul)
            self._card_widgets.append(info)

        self.update_idletasks()
        self.after(1, self._update_scrollregion)

        if yview and yview != (0.0, 1.0):
            self._canvas.yview_moveto(yview[0])
        else:
            self._canvas.yview_moveto(0)

    def _render_empty(self):
        self._card_widgets.clear()
        box = tk.Frame(self.list_frame, bg=CARD_BG, highlightbackground=CARD_BORDER, highlightthickness=1)
        box.pack(fill="x", pady=20)
        inner = tk.Frame(box, bg=CARD_BG)
        inner.pack(pady=40)
        tk.Label(inner, text="", bg=CARD_BG, fg=ACCENT, font=("Segoe UI", 40)).pack()
        tk.Label(inner, text="Destinasi tidak ditemukan", bg=CARD_BG, fg=PRIMARY, font=("Georgia", 15, "bold")).pack(pady=(8, 4))
        tk.Label(inner, text="Belum ada rekomendasi yang bisa ditampilkan", bg=CARD_BG, fg=TEXT_MUTED, font=("Segoe UI", 10)).pack()

    def _buat_card(self, data, row, col, wrap_desc=360, wrap_judul=300):
        nama, lokasi, kategori, deskripsi, harga, rating = data["nama"], data["lokasi"], data["kategori"], data["deskripsi"], data["harga"], data["rating"]

        deskripsi_pendek = deskripsi
        if len(deskripsi_pendek) > 160:
            deskripsi_pendek = deskripsi_pendek[:157].rsplit(" ", 1)[0] + "..."

        outer = tk.Frame(self.list_frame, bg=SHADOW)
        outer.grid(row=row, column=col, sticky="nsew", padx=10, pady=10)
        outer.grid_columnconfigure(0, weight=1)
        outer.grid_rowconfigure(0, weight=1)

        card = tk.Frame(outer, bg=CARD_BG)
        card.grid(row=0, column=0, sticky="nsew", padx=(0, 2), pady=(0, 2))
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(1, weight=1)

        target_gambar = []
        thumb = load_thumb(nama, ukuran=(380, 180))
        if thumb is not None:
            self._gambar_refs.append(thumb)
            img_frame = tk.Frame(card, bg=IMAGE_BG)
            img_frame.grid(row=0, column=0, sticky="ew")
            img_frame.grid_propagate(False)
            img_frame.configure(height=180)

            lbl_img = tk.Label(img_frame, image=thumb, bg=IMAGE_BG, bd=0)
            lbl_img.image = thumb
            lbl_img.pack(fill="both", expand=True)
            target_gambar = [img_frame, lbl_img]
        else:
            ph = tk.Frame(card, bg=IMAGE_BG, height=140)
            ph.grid(row=0, column=0, sticky="ew")
            ph.grid_propagate(False)
            lbl_ph = tk.Label(ph, text="gambar belum tersedia", bg=IMAGE_BG, fg=TEXT_MUTED, font=("Segoe UI", 10, "italic"))
            lbl_ph.pack(expand=True)
            target_gambar = [ph, lbl_ph]

        body = tk.Frame(card, bg=CARD_BG)
        body.grid(row=1, column=0, sticky="nsew", padx=20, pady=16)

        top = tk.Frame(body, bg=CARD_BG)
        top.pack(fill="x")

        lbl_nama = tk.Label(top, text=nama, bg=CARD_BG, fg=PRIMARY, font=("Georgia", 14, "bold"), wraplength=wrap_judul, justify="left", anchor="w")
        lbl_nama.pack(side="left", fill="x", expand=True)

        badge = tk.Label(top, text=kategori, bg=SECONDARY, fg=PRIMARY, font=("Segoe UI", 8, "bold"), padx=10, pady=3)
        badge.pack(side="right", anchor="ne")

        meta = tk.Frame(body, bg=CARD_BG)
        meta.pack(fill="x", pady=(8, 0))
        tk.Label(meta, text=f"📍 {lokasi}", bg=CARD_BG, fg=TEXT_MUTED, font=("Segoe UI", 9)).pack(side="left")
        tk.Label(meta, text="•", bg=CARD_BG, fg=CARD_BORDER, font=("Segoe UI", 9)).pack(side="left", padx=8)
        tk.Label(meta, text=f"🎟 {harga}", bg=CARD_BG, fg=TEXT_MUTED, font=("Segoe UI", 9)).pack(side="left")

        lbl_rating = tk.Label(body, text=f"⭐ {rating:.1f} / 5.0", bg=CARD_BG, fg=SECONDARY, font=("Segoe UI", 9, "bold"))
        lbl_rating.pack(anchor="w", pady=(8, 0))

        extra = []
        if "prediksi" in data:
            lbl_pred = tk.Label(body, text=f"🎯 Prediksi cocok untukmu: {data['prediksi']:.1f} / 5.0",
                                bg=CARD_BG, fg=PRIMARY, font=("Segoe UI", 9, "bold"))
            lbl_pred.pack(anchor="w", pady=(4, 0))
            extra.append(lbl_pred)

        lbl_desc = tk.Label(body, text=deskripsi_pendek, bg=CARD_BG, fg=TEXT_DARK, font=("Segoe UI", 10), wraplength=wrap_desc, justify="left", anchor="w")
        lbl_desc.pack(fill="x", pady=(8, 0))

        kandidat = [card, body, top, meta, lbl_nama, lbl_rating, lbl_desc] + extra + target_gambar
        for child in meta.winfo_children():
            kandidat.append(child)

        warna_asli = {}
        for w in kandidat:
            try:
                warna_asli[w] = w.cget("bg")
            except tk.TclError:
                pass

        def repaint(warna):
            for widget, asli in warna_asli.items():
                if asli == CARD_BG:
                    try:
                        widget.config(bg=warna)
                    except tk.TclError:
                        pass

        def on_enter(_): repaint(CARD_HOVER)
        def on_leave(_): repaint(CARD_BG)
        def on_click(_): self._buka_detail(data)

        for widget in kandidat + [badge]:
            widget.bind("<Enter>", on_enter)
            widget.bind("<Leave>", on_leave)
            widget.bind("<Button-1>", on_click)
            try:
                widget.configure(cursor="hand2")
            except tk.TclError:
                pass

        return {"card": outer, "data": data}

    def _buka_detail(self, data):
        if self._popup is not None:
            try:
                if self._popup.winfo_exists():
                    self._popup.destroy()
            except Exception:
                pass

        popup = tk.Toplevel(self)
        self._popup = popup
        popup.title("Detail Wisata")
        popup.configure(bg=BG_COLOR)
        popup.resizable(False, False)

        w_width, w_height = 900, 520
        popup.geometry(f"{w_width}x{w_height}")
        popup.transient(self)
        popup.grab_set()

        popup.update_idletasks()
        x = (popup.winfo_screenwidth() // 2) - (w_width // 2)
        y = (popup.winfo_screenheight() // 2) - (w_height // 2)
        popup.geometry(f"{w_width}x{w_height}+{x}+{y}")

        popup.bind("<Escape>", lambda e: popup.destroy())
        popup.bind("<Enter>", lambda e: self._unbind_mousewheel())

        shadow_frame = tk.Frame(popup, bg=SHADOW)
        shadow_frame.pack(fill="both", expand=True, padx=20, pady=20)

        main_frame = tk.Frame(shadow_frame, bg=CARD_BG)
        main_frame.pack(fill="both", expand=True, padx=(0, 2), pady=(0, 2))
        main_frame.grid_columnconfigure(0, weight=1, minsize=380)
        main_frame.grid_columnconfigure(1, weight=1)
        main_frame.grid_rowconfigure(0, weight=1)

        left_frame = tk.Frame(main_frame, bg=CARD_BG)
        left_frame.grid(row=0, column=0, sticky="nsew", padx=(24, 12), pady=24)

        thumb = load_thumb(data["nama"], ukuran=(360, 440))
        if thumb is not None:
            self._gambar_refs.append(thumb)
            lbl_img = tk.Label(left_frame, image=thumb, bg=CARD_BG, bd=0)
            lbl_img.image = thumb
            lbl_img.pack(fill="both", expand=True)
        else:
            ph = tk.Frame(left_frame, bg=IMAGE_BG)
            ph.pack(fill="both", expand=True)
            tk.Label(ph, text="\nGambar belum tersedia", bg=IMAGE_BG, fg=TEXT_MUTED, font=("Segoe UI", 12, "italic")).pack(expand=True)

        right_frame = tk.Frame(main_frame, bg=CARD_BG)
        right_frame.grid(row=0, column=1, sticky="nsew", padx=(12, 24), pady=24)

        top_title_frame = tk.Frame(right_frame, bg=CARD_BG)
        top_title_frame.pack(fill="x", pady=(0, 10))

        lbl_judul = tk.Label(top_title_frame, text=data["nama"], bg=CARD_BG, fg=PRIMARY, font=("Georgia", 20, "bold"), wraplength=340, justify="left", anchor="w")
        lbl_judul.pack(side="left", fill="x", expand=True)

        badge = tk.Label(top_title_frame, text=data["kategori"], bg=SECONDARY, fg=PRIMARY, font=("Segoe UI", 9, "bold"), padx=12, pady=4)
        badge.pack(side="right", anchor="ne")

        tk.Frame(right_frame, bg=SECONDARY, height=2).pack(fill="x", pady=(0, 16))

        details_frame = tk.Frame(right_frame, bg=CARD_BG)
        details_frame.pack(fill="x", pady=(0, 16))
        details_frame.grid_columnconfigure(2, weight=1)

        def add_detail(row, icon, label, value):
            tk.Label(details_frame, text=icon, bg=CARD_BG, fg=TEXT_MUTED, font=("Segoe UI", 10)).grid(row=row, column=0, sticky="nw", pady=4, padx=(0, 8))
            tk.Label(details_frame, text=label, bg=CARD_BG, fg=TEXT_MUTED, font=("Segoe UI", 10, "bold"), anchor="w").grid(row=row, column=1, sticky="nw", pady=4)
            tk.Label(details_frame, text=value, bg=CARD_BG, fg=TEXT_DARK, font=("Segoe UI", 10), anchor="w", wraplength=340, justify="left").grid(row=row, column=2, sticky="nw", pady=4, padx=(8, 0))

        add_detail(0, "⭐", "Rating", f"{data['rating']:.1f} / 5.0")
        add_detail(1, "🎟", "Tiket Weekday", data.get("harga_weekday", "-"))
        add_detail(2, "🎟", "Tiket Weekend", data.get("harga_weekend", "-"))
        add_detail(3, "📍", "Alamat", data.get("alamat", "-"))

        tk.Label(right_frame, text="Deskripsi Lengkap", bg=CARD_BG, fg=PRIMARY, font=("Georgia", 12, "bold"), anchor="w").pack(fill="x", pady=(0, 6))

        desc_frame = tk.Frame(right_frame, bg=BG_COLOR, highlightbackground=CARD_BORDER, highlightthickness=1)
        desc_frame.pack(fill="both", expand=True)

        txt = tk.Text(desc_frame, bg=BG_COLOR, fg=TEXT_DARK, font=("Segoe UI", 10), wrap="word", relief="flat", padx=12, pady=12, height=6)
        txt.insert("1.0", data["deskripsi"])
        txt.config(state="disabled")

        scroll = ttk.Scrollbar(desc_frame, orient="vertical", command=txt.yview)
        txt.configure(yscrollcommand=scroll.set)

        scroll.pack(side="right", fill="y")
        txt.pack(side="left", fill="both", expand=True)


# ==================== JALANKAN ====================
if __name__ == "__main__":
    print("Total destinasi :", len(DATA_WISATA))
    print("Folder dataset  :", data.FOLDER)

    app = AplikasiWisata()
    app.mainloop()