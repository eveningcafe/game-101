#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
HANSEL & GRETEL — Khu Rừng Của Những Lựa Chọn
Một trò chơi phiêu lưu tương tác bằng văn bản.

Dựa trên truyện cổ Grimm (1812), nhưng lồng ghép câu hỏi:
   Mẹ kế là kẻ độc ác, hay chỉ là một vật tế thần?
Lựa chọn của bạn sẽ dẫn tới những kết thúc khác nhau.

Chạy:  python3 hansel_gretel.py
"""

import sys
import time
try:
    import termios, tty as _tty
    _HAS_RAW = True
except ImportError:
    _HAS_RAW = False

# ─────────────────────────── Màu sắc terminal ───────────────────────────
class C:
    RESET = "\033[0m"
    DIM   = "\033[2m"
    BOLD  = "\033[1m"
    ITAL  = "\033[3m"
    WHITE = "\033[97m"
    GRAY  = "\033[90m"
    RED   = "\033[91m"
    GREEN = "\033[92m"
    YEL   = "\033[93m"
    BLUE  = "\033[94m"
    MAG   = "\033[95m"
    CYAN  = "\033[96m"

def col(text, code):
    return f"{code}{text}{C.RESET}" if sys.stdout.isatty() else text


# ─────────────────────────── Hiệu ứng gõ chữ ───────────────────────────
def typewrite(text, delay=0.018, color=None):
    """In từng ký tự cho có cảm giác như đang kể chuyện."""
    tty = sys.stdout.isatty()
    if color and tty:
        sys.stdout.write(color)
    for ch in text:
        sys.stdout.write(ch)
        sys.stdout.flush()
        time.sleep(delay)
    if color and tty:
        sys.stdout.write(C.RESET)
    sys.stdout.write("\n")

def slow(text, color=None):
    typewrite(text, delay=0.018, color=color)

def line():
    print(col("─" * 64, C.GRAY))


# ─────────────────────────── ASCII Art ───────────────────────────
TITLE = r"""
   _   _                      _    ___    ____           _       _
  | | | | __ _ _ __  ___  ___| |  ( _ )  / ___|_ __ ___| |_ ___| |
  | |_| |/ _` | '_ \/ __|/ _ \ |  / _ \/\ |  _| '__/ _ \ __/ _ \ |
  |  _  | (_| | | | \__ \  __/ | | (_>  < |_| | | |  __/ ||  __/ |
  |_| |_|\__,_|_| |_|___/\___|_|  \___/\/\____|_|  \___|\__\___|_|
"""

COTTAGE = r"""
                    .-~~~-.
            .- ~ ~-(       )_ _
           /                     ~ -.
          |    🍬  KẸO  &  BÁNH  🍪    \
           \   ___________________   .'
       _____|__|  [] |  | [] |__|_____
      / ___ |  🍭  |  🍩  | 🍫  | ___ \
     | |   ||______|______|______||   | |
     | |___||  ▦▦  | door |  ▦▦  ||___| |
     |______|______|______|______|______|
"""

BREADCRUMB = r"""
   🌲   🌲      🌲        🌲    🌲      🌲
      • • •  • •   • •  • •   • •  • •  • •
   🌲      🌲    🌲   🌲       🌲    🌲
"""

OVEN = r"""
        ╔══════════════════╗
        ║   ░░░░░░░░░░░░    ║
        ║  ▒▒  🔥🔥🔥  ▒▒   ║
        ║ ▓▓   🔥🔥🔥   ▓▓  ║
        ║  ▒▒  🔥🔥🔥  ▒▒   ║
        ╚══════════════════╝
            LÒ NƯỚNG
"""


# ─────────────────────────── Cơ chế game ───────────────────────────
class GameState:
    def __init__(self):
        self.pebbles = 0          # số viên sỏi nhặt được
        self.breadcrumbs = False  # có rải vụn bánh không
        self.wit = 0              # độ thông minh / mưu trí
        self.empathy = 0          # độ thấu cảm với "kẻ phản diện"
        self.gold = 0
        self.path = []            # ghi lại hành trình
        self.items = []           # đồ vật nhặt được trong rừng
        self.has_key = False      # có chìa khóa mở chuồng không
        self.visited = set()      # các địa điểm đã ghé qua
        # Ba "hạt giống thấu hiểu" — cùng nhau mở khóa kết thúc ẩn.
        # Mỗi cái là một lần người chơi chọn NHÌN thay vì SỢ.
        self.saw_truth = False    # giải được câu đố cú: hiểu "cái đói tạo ra quái vật"
        self.saved_deer = False   # cứu nai: trắc ẩn với kẻ yếu
        self.talked_to_witch = False  # đối thoại thay vì chỉ chống cự
        self.shared_food = False  # bẻ bánh rải chim: hy sinh bữa ăn của mình
        self.insight_seeds = 0   # số "hạt thấu hiểu" tích lũy (tối đa 3)
        self.ending = None        # kết thúc đã đạt được

state = GameState()

# Mũi tên → hướng tương ứng trong tiếng Việt
_ARROW_MAP = {"\x1b[A": "bắc", "\x1b[B": "nam", "\x1b[C": "đông", "\x1b[D": "tây"}

def _read_one():
    """Đọc một phím (kể cả mũi tên) nếu terminal hỗ trợ raw mode."""
    if not (_HAS_RAW and sys.stdin.isatty()):
        return None
    fd = sys.stdin.fileno()
    old = termios.tcgetattr(fd)
    try:
        _tty.setraw(fd)
        ch = sys.stdin.read(1)
        if ch == "\x1b":
            ch += sys.stdin.read(2)
        return ch
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old)

def ask(prompt, options):
    """Hỏi người chơi 1 lựa chọn. options = list các (phím, mô tả)."""
    print()
    print(col("  ▸ " + prompt, C.BOLD + C.WHITE))
    valid = {}
    for key, desc in options:
        valid[key.lower()] = desc
        print("    " + col(f"[{key}]", C.YEL) + " " + desc)
    while True:
        choice = input(col("\n  Lựa chọn của bạn › ", C.CYAN)).strip().lower()
        if choice in valid:
            print()
            return choice
        print(col("    (Hãy gõ một trong các phím trong ngoặc.)", C.RED))

def pause():
    try:
        input(col("\n  " + "─" * 3 + " Nhấn Enter để tiếp tục " + "─" * 3, C.GRAY))
    except (EOFError, KeyboardInterrupt):
        sys.exit(0)

def show_insight():
    """Hiển thị thanh theo dõi hạt thấu hiểu sau mỗi lần tích lũy."""
    filled = "✦ " * state.insight_seeds
    empty  = "◌ " * (3 - state.insight_seeds)
    bar = filled + empty
    print(col(f"\n  ✦ Sự thấu hiểu: {bar.strip()}", C.YEL))
    if state.insight_seeds == 1:
        print(col("  (con cú thì thầm: 'Tìm đủ ba điều, rồi ngươi sẽ thấy con đường thứ tư...')", C.DIM + C.YEL))
    elif state.insight_seeds == 2:
        print(col("  (con cú: 'Gần rồi. Còn một điều nữa thôi...')", C.DIM + C.YEL))
    elif state.insight_seeds >= 3:
        print(col("  (con cú: 'Ngươi đã đủ để nhìn thấy điều người khác bỏ qua.')", C.YEL))
    print()


# ─────────────────────────── Các cảnh ───────────────────────────
def scene_intro():
    print(col(TITLE, C.CYAN))
    line()
    slow("  Ngày xửa ngày xưa, bên bìa một khu rừng rộng lớn,", C.WHITE)
    slow("  có một bác tiều phu nghèo sống cùng hai con: Hansel và Gretel.", C.WHITE)
    slow("  Nạn đói tràn về. Trong nhà chẳng còn gì ngoài vài mẩu bánh khô...", C.DIM + C.WHITE)
    print()
    slow("  Đêm ấy, nằm trên giường, Hansel nghe loáng thoáng tiếng người lớn", C.GRAY)
    slow('  bàn nhau bỏ hai đứa trẻ vào rừng sâu cho bớt miệng ăn.', C.GRAY)
    pause()

def scene_who():
    line()
    slow("  Bạn là HANSEL. Bạn nín thở lắng nghe trong bóng tối.", C.BOLD + C.WHITE)
    slow("  Một giọng nói vang lên, lạnh lùng và mệt mỏi...", C.WHITE)
    print()
    c = ask("Bạn cố nghe xem AI là người đưa ra ý định bỏ rơi hai anh em?",
            [("M", "Lắng nghe thật kỹ giọng nói đó"),
             ("N", "Bịt tai lại, bạn không muốn biết")])
    if c == "m":
        slow('  Đó là giọng người mẹ kế: "Sáng mai, ta dẫn chúng vào rừng."', C.MAG)
        slow('  Nhưng rồi bạn cũng nghe tiếng cha thở dài... và KHÔNG phản đối.', C.MAG)
        state.wit += 1
        state.path.append("Nghe rõ cả hai người lớn đều đồng lõa.")
    else:
        slow("  Bạn kéo chăn trùm kín đầu. Sự thật quá đau để nghe.", C.GRAY)
        state.path.append("Chọn không nghe — sự thật vẫn còn mờ mịt.")
    pause()

def scene_pebbles():
    line()
    slow("  Trăng lên cao. Mọi người đã ngủ. Bạn rón rén ra ngoài...", C.WHITE)
    print(col(BREADCRUMB, C.GREEN))
    c = ask("Bạn chuẩn bị gì để tìm đường về?",
            [("S", "Nhặt thật nhiều SỎI TRẮNG — chúng phản chiếu ánh trăng"),
             ("B", "Lấy vụn BÁNH MÌ — nhanh và nhẹ hơn"),
             ("K", "Không làm gì — tin rằng cha sẽ không nỡ")])
    if c == "s":
        state.pebbles = 12
        slow("  Bạn nhét đầy túi 12 viên sỏi trắng. Chúng lạnh và chắc chắn.", C.CYAN)
        state.wit += 2
        state.path.append("Nhặt sỏi trắng — lựa chọn khôn ngoan.")
    elif c == "b":
        state.breadcrumbs = True
        state.shared_food = True
        slow("  Bạn bẻ vụn mẩu bánh cuối — bữa ăn của chính mình — rải cho chim rừng.", C.YEL)
        slow("  Đói, nhưng lòng nhẹ lạ. Có lẽ cho đi cũng là một cách sinh tồn.", C.MAG)
        state.empathy += 2
        state.insight_seeds += 1
        state.path.append("Rải vụn bánh — hi sinh bữa ăn của mình, lòng trắc ẩn nảy mầm.")
        show_insight()
    else:
        slow("  Bạn quay vào ngủ tiếp, đặt niềm tin vào tình thân.", C.GRAY)
        state.empathy += 1
        state.path.append("Tin vào tình thân — một canh bạc của trái tim.")
    pause()

def scene_forest():
    line()
    slow("  Bình minh. Cả nhà đi sâu vào rừng. Cha bảo hai con ngồi chờ", C.WHITE)
    slow("  bên đống lửa, rồi người lớn... biến mất giữa những thân cây.", C.WHITE)
    print()
    if state.pebbles > 0:
        slow("  Đêm xuống. Ánh trăng làm những viên sỏi bạn rải SÁNG LẤP LÁNH!", C.CYAN)
        slow("  Bạn nắm tay Gretel, lần theo vệt sỏi — và về được tới nhà.", C.GREEN)
        slow("  Nhưng cái đói vẫn còn đó. Ít hôm sau, họ lại dẫn hai em đi...", C.DIM + C.WHITE)
        slow("  Lần này, cửa đã bị khóa. Bạn không kịp nhặt sỏi.", C.RED)
    elif state.breadcrumbs:
        slow("  Đêm xuống. Bạn tìm vụn bánh để lần về... nhưng CHIM đã ăn sạch!", C.RED)
        slow("  Không còn dấu vết nào. Hai anh em lạc sâu trong rừng tối.", C.RED)
    else:
        slow("  Không một dấu vết. Niềm tin của bạn tan vào bóng tối của rừng già.", C.GRAY)
        slow("  Hai anh em lạc lối, đói lả, bước đi vô định.", C.RED)
    pause()

# ─────────────────────────── BẢN ĐỒ RỪNG (khám phá tự do) ───────────────────────────
# Mỗi địa điểm: tên, mô tả, các lối đi {hướng: id_địa_điểm}, và phần thưởng khi ghé lần đầu.
# Bố cục lưới thuần bắc/nam/đông/tây — mũi tên luôn hoạt động ở mọi nơi:
#
#   Đầm Lầy ──(đ)── Nhà Kẹo
#      │                │
#     (n)              (n)
#      │                │
#   Đống Lửa ─(đ)── Cây Sồi
#      │                │
#     (n)              (n)
#      │                │
#   Hang Đá ──(đ)────────╯
#
FOREST = {
    "swamp": {
        "name": "Đầm Lầy Sương Mù 🌫️",
        "desc": "Bùn lầy lép nhép, sương dày đặc. Có tiếng ếch nhái và thứ gì đó thở dài.",
        "exits": {"đông": "cottage", "nam": "campfire"},
    },
    "cottage": {
        "name": "Ngôi Nhà Kỳ Lạ 🍬",
        "desc": "Thấp thoáng sau hàng cây... một ngôi nhà tỏa mùi bánh nướng ngọt ngào.",
        "exits": {"tây": "swamp", "nam": "oak"},
    },
    "campfire": {
        "name": "Đống Lửa Tàn 🔥",
        "desc": "Nơi cha đã bỏ lại hai em. Tro than còn ấm. Ba lối mòn tỏa ra ba phía.",
        "exits": {"bắc": "swamp", "đông": "oak", "nam": "cave"},
    },
    "oak": {
        "name": "Cây Sồi Cổ Thụ 🦉",
        "desc": "Một cây sồi khổng lồ. Trên cành, một con cú già nhìn bạn chằm chằm.",
        "exits": {"bắc": "cottage", "tây": "campfire", "nam": "cave"},
    },
    "cave": {
        "name": "Hang Đá Tối 🪨",
        "desc": "Một hang nhỏ lạnh lẽo. Trong góc lấp lánh thứ gì đó bằng kim loại.",
        "exits": {"bắc": "campfire", "đông": "oak"},
    },
}

def draw_map(here):
    """Vẽ sơ đồ rừng dạng lưới thuần bắc/nam/đông/tây."""
    g = C.GRAY
    def cell(loc, label):
        return col(f"[{label}]", C.BOLD + C.GREEN) if loc == here else col(f" {label} ", g)
    h = col(" ─── ", g); v = col("│", g)
    print()
    print("  " + cell("swamp",    "Đầm Lầy") + h + cell("cottage", "Nhà Kẹo"))
    print(col("       │                  │", g))
    print("  " + cell("campfire", "Đống Lửa") + h + cell("oak",     "Cây Sồi"))
    print(col("       │                  │", g))
    print("  " + cell("cave",    "Hang Đá") + h + col("──────────╯", g))
    print()

def forest_reward(loc):
    """Phần thưởng / sự kiện khi lần đầu ghé một địa điểm."""
    if loc == "swamp":
        slow("  Bạn lội qua đầm. Một con nai con mắc kẹt trong bùn, run rẩy.", C.WHITE)
        c = ask("Bạn làm gì?",
                [("C", "Lội xuống cứu chú nai, dù bùn lạnh buốt"),
                 ("D", "Mặc kệ — bạn còn lo cho thân mình")])
        if c == "c":
            slow("  Bạn kéo chú nai lên. Nó dụi đầu cảm ơn rồi chạy mất.", C.GREEN)
            slow("  Một cảm giác ấm áp len lỏi giữa khu rừng lạnh giá.", C.MAG)
            state.empathy += 2
            state.saved_deer = True
            state.insight_seeds += 1
            state.path.append("Cứu chú nai mắc kẹt ở đầm lầy.")
            show_insight()
        else:
            slow("  Bạn quay lưng đi. Tiếng kêu yếu ớt của nó chìm vào sương.", C.GRAY)
            state.path.append("Bỏ mặc chú nai ở đầm lầy.")
    elif loc == "cave":
        slow("  Bạn nhặt được một CHIẾC CHÌA KHÓA RỈ SÉT trong hang!", C.YEL)
        slow("  Không biết nó mở được gì, nhưng cứ giữ lấy đã.", C.WHITE)
        state.has_key = True
        state.items.append("🗝️  Chìa khóa rỉ sét")
        state.wit += 1
        state.path.append("Tìm thấy chìa khóa rỉ sét trong hang đá.")
    elif loc == "oak":
        slow("  Con cú già khàn giọng: 'Ngàn năm ta gác khu rừng này. Đáp đúng câu đố,", C.WHITE)
        slow("  ta sẽ ban cho ngươi đôi mắt nhìn thấu lòng người.'", C.WHITE)
        slow("  'Và hãy nhớ: khu rừng này còn giấu ba điều thấu hiểu. Ai gom đủ,", C.DIM + C.WHITE)
        slow("   sẽ thấy con đường thứ tư mà người khác không thấy.'", C.DIM + C.WHITE)
        print()
        slow('  "Thứ gì biến cả người hiền lành nhất thành quái vật —', C.CYAN)
        slow('   mà chẳng cần đến một câu thần chú nào?"', C.CYAN)
        ans = input(col("\n  Lời giải của bạn › ", C.CYAN)).strip().lower()
        # Chỉ chấp nhận tiếng Việt có dấu — không thể đoán mò bằng tiếng Anh hay không dấu.
        if any(k in ans for k in ("đói", "nạn đói", "cái đói", "đói khát")):
            print()
            slow("  Con cú gật gù: 'CÁI ĐÓI. Đúng vậy.'", C.GREEN)
            slow("  'Mụ phù thủy trong rừng kia... cũng từng là người, trước khi đói.'", C.MAG)
            slow("  Bỗng dưng bạn thấy khu rừng rõ ràng hơn — và lòng người cũng vậy.", C.YEL)
            state.saw_truth = True
            state.insight_seeds += 1
            state.wit += 1
            state.empathy += 1
            state.path.append("Giải được câu đố cú già: nhìn thấu gốc rễ của cái ác.")
            show_insight()
        else:
            print()
            slow("  Con cú thở dài: 'Chưa đúng. Nhưng hãy khắc cốt điều này, nhóc —", C.GRAY)
            slow("   kẻ đói khát không phải lúc nào cũng là kẻ độc ác.'", C.CYAN)
            state.empathy += 1
            state.path.append("Không giải được câu đố cú, nhưng nghe lời cảnh tỉnh.")
    elif loc == "campfire":
        if state.pebbles > 0:
            slow("  Bạn nhặt thêm vài viên sỏi trắng quanh đống lửa, phòng thân.", C.CYAN)
            state.pebbles += 3

def _pebble_hud():
    """Hiển thị số sỏi còn lại như một thanh trạng thái."""
    if state.pebbles <= 0:
        return
    bar = "⚪" * min(state.pebbles, 12) + ("…" if state.pebbles > 12 else "")
    print(col(f"  Sỏi còn lại: {bar} ({state.pebbles})", C.CYAN))

def scene_forest_map():
    line()
    print(col("  🗺️  KHU RỪNG MỞ — Hãy tự tìm đường.", C.BOLD + C.WHITE))
    slow("  Hai em lạc giữa rừng sâu. Không ai dẫn lối nữa. Bạn phải tự đi.", C.WHITE)
    slow("  (Gõ phím trong ngoặc để di chuyển. Bản đồ hiện mỗi lượt;", C.GRAY)
    slow("   chọn [Túi] để xem đồ đang mang.)", C.GRAY)

    here = "campfire"
    lost_warned = False
    while True:
        loc = FOREST[here]
        first_time = here not in state.visited
        print()
        line()
        print(col("  📍 " + loc["name"], C.BOLD + C.GREEN))
        slow("  " + loc["desc"], C.WHITE)
        if first_time:
            state.visited.add(here)
            forest_reward(here)

        # Tới được nhà kẹo → hỏi có vào không
        if here == "cottage":
            c = ask("Bạn đã tìm thấy ngôi nhà. Làm gì tiếp?",
                    [("V", "Tiến lại gần và VÀO ngôi nhà"),
                     ("T", "Chưa vào — quay lại khám phá rừng thêm")])
            if c == "v":
                slow("  Bạn hít một hơi thật sâu, bước về phía ngôi nhà ngọt ngào...", C.WHITE)
                return  # kết thúc khám phá, sang scene_cottage
            else:
                here = "campfire"
                continue

        # Hiển thị HUD sỏi và bản đồ
        _pebble_hud()
        draw_map(here)
        dirs = loc["exits"]
        opts = [(d.capitalize(), f"Đi về phía {d} → {FOREST[dest]['name']}")
                for d, dest in dirs.items()]
        opts.append(("Túi", "Xem đồ vật đang mang theo"))

        # Thử đọc mũi tên (↑↓←→) trước; nếu không được thì hỏi bình thường
        valid_dirs = {d.lower(): dest for d, dest in dirs.items()}
        print()
        print(col("  ▸ Bạn đi hướng nào? (mũi tên ↑↓←→ hoặc gõ phím)", C.BOLD + C.WHITE))
        for k, desc in opts:
            print("    " + col(f"[{k}]", C.YEL) + " " + desc)
        choice = None
        while choice is None:
            raw = _read_one()
            if raw in _ARROW_MAP:
                arrow_dir = _ARROW_MAP[raw]
                if arrow_dir in valid_dirs:
                    print(col(f"\n  → {arrow_dir}", C.CYAN))
                    choice = arrow_dir
                else:
                    print(col(f"  (không có lối đi về hướng {arrow_dir})", C.RED))
            elif raw is not None:
                # Raw mode nhưng không phải mũi tên — dùng ký tự đó như text input
                sys.stdout.write(col("\n  Lựa chọn của bạn › ", C.CYAN) + raw)
                rest = input()
                typed = (raw + rest).strip().lower()
                valid = {k.lower(): v for k, v in opts}
                if typed in valid or typed in valid_dirs:
                    choice = typed
                else:
                    print(col("    (Hãy gõ một trong các phím trong ngoặc.)", C.RED))
            else:
                # Không có raw mode — fallback về input() bình thường
                typed = input(col("\n  Lựa chọn của bạn › ", C.CYAN)).strip().lower()
                valid = {k.lower(): v for k, v in opts}
                if typed in valid or typed in valid_dirs:
                    choice = typed
                else:
                    print(col("    (Hãy gõ một trong các phím trong ngoặc.)", C.RED))
        print()

        if choice == "túi":
            print(col("  🎒 Túi đồ:", C.YEL))
            if state.items:
                for it in state.items:
                    print("     • " + it)
            else:
                print(col("     (trống không)", C.GRAY))
            if state.pebbles:
                print(col(f"     • ⚪ Sỏi trắng x{state.pebbles}", C.WHITE))
            continue

        # Di chuyển — tiêu thụ 1 sỏi để đánh dấu lối đi
        for d, dest in dirs.items():
            if choice == d.lower():
                if state.pebbles > 0:
                    state.pebbles -= 1
                    if state.pebbles == 3 and not lost_warned:
                        print(col("  (Sỏi sắp hết... bạn có thể mất dấu đường về.)", C.YEL))
                    elif state.pebbles == 0:
                        lost_warned = True
                        print(col("  Viên sỏi cuối rơi xuống bùn đất.", C.RED))
                        slow("  Không còn dấu vết nào. Khu rừng bỗng trở nên xa lạ hơn.", C.RED)
                        state.wit = max(0, state.wit - 1)
                here = dest
                break

def scene_cottage():
    line()
    slow("  Đói và kiệt sức, hai em đi mãi... cho tới khi thấy một thứ kỳ lạ.", C.WHITE)
    print(col(COTTAGE, C.MAG))
    slow("  MỘT NGÔI NHÀ LÀM BẰNG BÁNH KẸO! Mái ngói là sô-cô-la,", C.YEL)
    slow("  cửa sổ bằng đường phèn, tường lát bánh quy thơm phức...", C.YEL)
    c = ask("Bạn làm gì?",
            [("A", "Lao tới ăn ngấu nghiến — đói quá rồi!"),
             ("Q", "Khựng lại — sao giữa rừng sâu lại có nhà bánh kẹo?"),
             ("G", "Gõ cửa lễ phép xin ăn")])
    if c == "q":
        slow("  Bạn chợt rùng mình: cái bẫy ngọt ngào nào cũng có cái giá.", C.CYAN)
        state.wit += 2
        state.path.append("Nghi ngờ ngôi nhà bánh kẹo — bản năng sinh tồn nhạy bén.")
    elif c == "a":
        slow("  Hai em ngấu nghiến bẻ ngói, gặm tường. Ngọt lịm cả người!", C.YEL)
        state.path.append("Ăn ngôi nhà — đói thắng nỗi sợ.")
    else:
        slow("  Bạn gõ cửa. Cánh cửa kẹo từ từ mở ra...", C.WHITE)
        state.empathy += 1
        state.path.append("Gõ cửa lễ phép.")
    print()
    slow("  Một bà lão lưng còng bước ra, nụ cười hiền: 'Vào đi các cháu...'", C.MAG)
    slow("  Nhưng đôi mắt mờ đục của bà ánh lên một tia... đói khát.", C.RED)
    slow("  ĐÓ LÀ MỘT MỤ PHÙ THỦY ĂN THỊT TRẺ CON.", C.BOLD + C.RED)
    pause()

def scene_witch():
    line()
    slow("  Mụ nhốt bạn vào chuồng sắt, ép ăn để vỗ béo. Gretel phải hầu hạ.", C.RED)
    slow("  Mỗi ngày, mụ bắt bạn chìa ngón tay ra để xem đã đủ mập chưa.", C.WHITE)
    print()
    c = ask("Mắt mụ kèm nhèm không nhìn rõ. Bạn chìa ra cái gì?",
            [("X", "Một KHÚC XƯƠNG gà — để mụ tưởng bạn vẫn gầy nhom"),
             ("F", "Ngón tay thật — bạn không nghĩ ra mẹo gì"),
             ("T", "Cố gắng thuyết phục mụ rằng ăn thịt trẻ con là sai")])
    if c == "x":
        slow("  Ngày qua ngày, mụ sờ 'ngón tay' xương khẳng khiu mà bực bội.", C.CYAN)
        slow("  'Sao mãi không béo lên?!' — bạn đã câu giờ thành công.", C.GREEN)
        state.wit += 3
        state.path.append("Lừa mụ bằng khúc xương — mưu trí cứu mạng.")
    elif c == "t":
        slow("  Mụ cười khành khạch: 'Đói thì ai cũng thành quái vật, nhóc ạ.'", C.MAG)
        slow("  Một câu nói lạnh người... nhưng ẩn chứa điều gì đó rất thật.", C.DIM + C.WHITE)
        state.empathy += 2
        state.talked_to_witch = True
        state.insight_seeds += 1
        state.path.append("Đối thoại với mụ phù thủy — chạm vào một sự thật cay đắng.")
        show_insight()
    else:
        slow("  Mụ mừng rỡ thấy bạn mập lên: 'Mai là bữa tiệc của ta!'", C.RED)
        state.path.append("Không có mẹo — thời gian sắp cạn.")
    pause()

def scene_oven():
    line()
    slow("  Cuối cùng, mụ phù thủy hết kiên nhẫn. Mụ nhóm lò.", C.RED)
    print(col(OVEN, C.YEL))
    slow("  'Chui vào xem lò đủ nóng chưa!' — mụ ra lệnh cho Gretel.", C.RED)
    slow("  Nhưng Gretel biết thừa cái bẫy đó.", C.WHITE)

    options = [("P", "'Cháu không biết chui vào kiểu gì' — dụ mụ tự làm mẫu"),
               ("R", "Mở chuồng cứu Hansel trước, rồi cùng bỏ chạy"),
               ("S", "Do dự — liệu giết mụ có thật sự là điều đúng đắn?")]
    # Lựa chọn ẩn: chỉ mở ra cho người đã HIỂU (giải câu đố cú) VÀ từng
    # chọn trắc ẩn (cứu nai hoặc đối thoại với mụ). Cơ chế chính là ý nghĩa:
    # chỉ ai đã học cách NHÌN thay vì SỢ mới thấy được con đường thứ tư.
    if state.saw_truth and state.insight_seeds >= 2:
        options.append(("E", "Đặt khúc xương xuống. Bước tới. Nhìn thẳng vào mắt mụ."))

    c = ask("Khoảnh khắc quyết định. Bạn (và Gretel) làm gì?", options)
    print()
    if c == "e":
        ending_secret()
    elif c == "p":
        slow("  Mụ gắt gỏng cúi đầu chui vào lò để làm mẫu —", C.WHITE)
        slow("  GRETEL DỒN HẾT SỨC ĐẨY MỤ VÀO TRONG VÀ ĐÓNG SẦM CỬA LÒ!", C.BOLD + C.RED)
        slow("  Tiếng gào thét... rồi im lặng. Mụ phù thủy không còn nữa.", C.GRAY)
        state.wit += 2
        state.gold = 1
        ending_classic()
    elif c == "r":
        if state.has_key:
            slow("  Chiếc CHÌA KHÓA RỈ SÉT nhặt trong hang vừa khít ổ khóa chuồng!", C.YEL)
            slow("  Cạch! Cửa bật mở. Hai anh em nắm tay nhau lao ra giữa lúc", C.GREEN)
            slow("  mụ còn loay hoay bên lò. Trơn tru như đã được sắp đặt.", C.GREEN)
            state.wit += 2
        else:
            slow("  Không có chìa, bạn phải nạy song sắt bằng tay không, rớm máu.", C.RED)
            slow("  Cuối cùng chuồng cũng bung ra. Hai em liều mạng lao ra cửa.", C.WHITE)
        state.empathy += 1
        ending_escape()
    else:
        slow("  Trong một tích tắc, bạn nhìn mụ phù thủy — một bà lão đói khát,", C.CYAN)
        slow("  sống cô độc giữa rừng sâu, bị cả thế giới ghê sợ và xua đuổi...", C.CYAN)
        state.empathy += 3
        ending_reflection()

# ─────────────────────────── Các kết thúc ───────────────────────────
def header(text, color):
    print()
    line()
    print(col(f"  ★ KẾT THÚC: {text}", C.BOLD + color))
    line()

def ending_classic():
    state.ending = "classic"
    header("CỔ TÍCH KINH ĐIỂN", C.GREEN)
    state.gold = 1
    slow("  Trong nhà mụ, hai em tìm thấy rương đầy châu báu và ngọc trai.", C.YEL)
    slow("  Một chú vịt trắng cõng hai em qua sông, trở về mái nhà xưa.", C.WHITE)
    slow("  Người mẹ kế đã qua đời tự bao giờ. Chỉ còn người cha đợi cửa,", C.WHITE)
    slow("  nước mắt giàn giụa ôm chầm lấy hai con. Họ sống hạnh phúc bên nhau.", C.GREEN)
    print()
    slow("  ...nhưng có bao giờ bạn tự hỏi: vì sao người mẹ kế lại chết", C.DIM + C.ITAL + C.WHITE)
    slow("  ĐÚNG vào lúc mụ phù thủy bị thiêu? Như thể họ là một?", C.DIM + C.ITAL + C.WHITE)

def ending_escape():
    state.ending = "escape"
    header("CUỘC ĐÀO THOÁT", C.CYAN)
    slow("  Hai anh em chạy mãi không dám ngoái đầu. Không vàng, không châu báu —", C.WHITE)
    slow("  chỉ có nhau và bầu trời tự do trên đầu.", C.GREEN)
    slow("  Họ không trở về ngôi nhà đã từng ruồng bỏ mình.", C.WHITE)
    slow("  Thay vào đó, hai em đi tìm một khởi đầu mới, do chính mình chọn lấy.", C.CYAN)

def ending_reflection():
    state.ending = "reflection"
    header("VẬT TẾ THẦN", C.MAG)
    slow("  Bạn hạ tay xuống. Câu nói của mụ vẫn vang vọng:", C.WHITE)
    slow('  "Đói thì ai cũng thành quái vật."', C.MAG)
    print()
    slow("  Bạn chợt hiểu: mụ phù thủy, người mẹ kế, và cả người cha nhu nhược —", C.CYAN)
    slow("  tất cả đều là nạn nhân của một thứ lớn hơn: NẠN ĐÓI và sự nghèo khó.", C.CYAN)
    slow("  Câu chuyện cần một 'kẻ ác' để trừng phạt, để có kết thúc có hậu.", C.WHITE)
    slow("  Nên nó chọn người phụ nữ — mẹ kế, mụ phù thủy — làm vật tế thần.", C.WHITE)
    print()
    slow("  Bạn dắt Gretel rời đi, để mụ lại với cái lò và nỗi cô độc của mụ.", C.GRAY)
    slow("  Có lẽ phá vỡ vòng lặp đổ lỗi... cũng là một cách để thoát khỏi rừng.", C.GREEN)

def ending_secret():
    state.ending = "secret"
    header("NGƯỜI GIẢI LỜI NGUYỀN", C.YEL)
    slow("  Bạn đặt khúc xương xuống. Gretel sững người. Mụ phù thủy khựng lại.", C.WHITE)
    print()
    slow("  Bạn nói khẽ, đúng những lời con cú đã dạy:", C.WHITE)
    slow('  "Cái đói biến người ta thành quái vật... Bà cũng từng đói, phải không?"', C.CYAN)
    print()
    slow("  Bàn tay mụ run lên. Ngọn lửa đói khát trong mắt mụ chợt lụi đi —", C.MAG)
    slow("  lần đầu tiên có một đứa trẻ không bỏ chạy, không chống cự, chỉ NHÌN mụ.", C.MAG)
    slow("  '...Đã lâu lắm rồi,' mụ thì thào, 'không ai còn gọi ta là người.'", C.YEL)
    print()
    slow("  Mụ lùi khỏi cái lò. Cánh cửa rừng mở ra. Bạn được tự do bước đi —", C.GREEN)
    slow("  không vàng bạc, không một xác chết, chỉ có một sự thật vừa được trả lại.", C.GREEN)
    print()
    slow("  Mụ phù thủy chưa bao giờ chỉ là quái vật. Mụ là thứ mà cái đói,", C.DIM + C.ITAL + C.WHITE)
    slow("  nỗi cô độc, và sự sợ hãi của làng quê đã nặn ra. Bằng cách KHÔNG", C.DIM + C.ITAL + C.WHITE)
    slow("  biến mụ thành kẻ ác của mình, bạn đã xé bỏ nhu cầu cần một vật tế thần.", C.DIM + C.ITAL + C.WHITE)

# ─────────────────────────── Tổng kết ───────────────────────────
def epilogue():
    print()
    line()
    print(col("  📜 HÀNH TRÌNH CỦA BẠN", C.BOLD + C.WHITE))
    line()
    for i, step in enumerate(state.path, 1):
        print(col(f"   {i}. ", C.YEL) + step)
    print()
    print(col(f"   🧠 Mưu trí (Wit):     {state.wit}", C.CYAN))
    print(col(f"   ❤️  Thấu cảm (Empathy): {state.empathy}", C.MAG))
    print(col(f"   💰 Vàng:               {state.gold}", C.YEL))
    if state.items:
        print(col(f"   🎒 Đồ vật:             {', '.join(state.items)}", C.WHITE))
    print(col(f"   🗺️  Nơi đã khám phá:    {len(state.visited)}/{len(FOREST)}", C.GREEN))
    print()

    # "Lời bình" tùy theo phong cách chơi
    if state.ending == "secret":
        verdict = ("Bạn chọn THẤU HIỂU: không giết, không chạy, mà nhìn kẻ ác như một con người.\n"
                   "  Đó không phải kết thúc 'đúng' hơn ba kết thúc kia — chỉ là một cách khác\n"
                   "  để rời khu rừng. Giết, chạy, hay hiểu — đều là phản ứng rất người.")
        color = C.YEL
        print(col("  ✦ " + verdict, color))
        print()
        line()
        slow("  Cảm ơn bạn đã chơi. Mọi câu chuyện cổ tích đều là một tấm gương —", C.DIM + C.WHITE)
        slow("  điều ta thấy trong đó, phần nào là chính ta. 🌙", C.DIM + C.WHITE)
        print()
        return
    if state.empathy > state.wit:
        verdict = ("Bạn chơi bằng TRÁI TIM. Với bạn, không nhân vật nào hoàn toàn\n"
                   "  là cái ác — ngay cả mụ phù thủy cũng có câu chuyện của mình.")
        color = C.MAG
    elif state.wit > state.empathy:
        verdict = ("Bạn chơi bằng LÝ TRÍ. Mưu trí và sự tỉnh táo đã đưa bạn\n"
                   "  vượt qua khu rừng — đúng như Hansel & Gretel trong truyện gốc.")
        color = C.CYAN
    else:
        verdict = ("Bạn cân bằng giữa LÝ TRÍ và TRÁI TIM — vừa đủ khôn ngoan\n"
                   "  để sống sót, vừa đủ thấu cảm để không đánh mất lòng người.")
        color = C.GREEN
    print(col("  ✦ " + verdict, color))
    print()
    line()
    slow("  Cảm ơn bạn đã chơi. Mọi câu chuyện cổ tích đều là một tấm gương —", C.DIM + C.WHITE)
    slow("  điều ta thấy trong đó, phần nào là chính ta. 🌙", C.DIM + C.WHITE)
    print()


def main():
    try:
        scene_intro()
        scene_who()
        scene_pebbles()
        scene_forest()
        scene_forest_map()
        scene_cottage()
        scene_witch()
        scene_oven()
        epilogue()
    except (EOFError, KeyboardInterrupt):
        print(col("\n\n  (Câu chuyện tạm khép lại giữa rừng... Hẹn gặp lại!)\n", C.GRAY))
        sys.exit(0)


if __name__ == "__main__":
    main()
