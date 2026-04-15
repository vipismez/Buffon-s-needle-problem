"""
蒲丰投针问题可视化模拟器

该程序使用 Python Tkinter 实现了蒲丰投针（Buffon's Needle Problem）的进
行可视化演示和实时统计。

蒲丰投针问题：
  在一组间距为 t 的平行线上随机投掷长度为 L 的针（L ≤ t），统计针与线
  相交的概率可用来估算圆周率 π 的值。

基本公式：
  相交概率 P = 2L/(πt)
  π 估算值 ≈ 2LN/(tH)，其中 N 为投针总数，H 为相交次数

使用方法：
  python buffon_simulator.py

依赖：
  - Python 3.10+
  - tkinter（Python 标准库）
"""

import math
import random
import tkinter as tk
from collections import deque
from tkinter import ttk
from datetime import datetime


class BuffonSimulatorApp:
    """蒲丰投针模拟器主应用类"""
    def __init__(self, root: tk.Tk) -> None:
        """
        初始化应用

        参数:
            root: Tkinter 根窗口
        """
        self.root = root
        self.root.title("蒲丰投针问题可视化模拟")
        self.root.geometry("1100x700")

        # 画布对应的“物理空间”尺寸（单位可理解为厘米）
        self.world_width = 100.0
        self.world_height = 80.0

        self.max_display_needles = 800
        self.needle_items: deque[int] = deque()

        self.total_needles = 0
        self.hit_needles = 0
        self.running = False
        self.after_id: str | None = None

        self.line_spacing = tk.DoubleVar(value=10.0)
        self.needle_length = tk.DoubleVar(value=8.0)
        self.batch_size = tk.IntVar(value=30)
        self.tick_ms = tk.IntVar(value=30)

        self.total_var = tk.StringVar(value="0")
        self.hit_var = tk.StringVar(value="0")
        self.hit_ratio_var = tk.StringVar(value="0.000000")
        self.pi_var = tk.StringVar(value="-")
        self.error_var = tk.StringVar(value="-")

        self._build_ui()
        self._draw_background_lines()

    def _build_ui(self) -> None:
        """构建用户界面布局"""
        root_frame = ttk.Frame(self.root, padding=12)
        root_frame.pack(fill=tk.BOTH, expand=True)

        left = ttk.Frame(root_frame)
        left.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        right = ttk.Frame(root_frame, width=330)
        right.pack(side=tk.RIGHT, fill=tk.Y)
        right.pack_propagate(False)

        self.canvas = tk.Canvas(left, bg="#faf8f2", highlightthickness=1, highlightbackground="#b6b2a8")
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Configure>", lambda _e: self._redraw_all())

        title = ttk.Label(right, text="蒲丰投针模拟器", font=("Microsoft YaHei UI", 16, "bold"))
        title.pack(anchor="w", pady=(0, 10))

        desc = (
            "随机投针到一组平行线上，统计针与线相交的概率。\n"
            "当针长 L <= 线距 t 时，可用公式估算 π：\n"
            "π ≈ (2 * L * N) / (t * H)"
        )
        ttk.Label(right, text=desc, justify=tk.LEFT, wraplength=300).pack(anchor="w", pady=(0, 12))

        controls = ttk.LabelFrame(right, text="参数控制", padding=10)
        controls.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(controls, text="线距 t").grid(row=0, column=0, sticky="w")
        spacing_scale = ttk.Scale(controls, from_=5, to=20, variable=self.line_spacing, command=self._on_spacing_change)
        spacing_scale.grid(row=0, column=1, sticky="ew", padx=(8, 0))
        self.spacing_value = ttk.Label(controls, text=f"{self.line_spacing.get():.1f}")
        self.spacing_value.grid(row=0, column=2, sticky="e", padx=(8, 0))

        ttk.Label(controls, text="针长 L").grid(row=1, column=0, sticky="w", pady=(10, 0))
        length_scale = ttk.Scale(controls, from_=1, to=20, variable=self.needle_length, command=self._on_length_change)
        length_scale.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=(10, 0))
        self.length_value = ttk.Label(controls, text=f"{self.needle_length.get():.1f}")
        self.length_value.grid(row=1, column=2, sticky="e", padx=(8, 0), pady=(10, 0))

        ttk.Label(controls, text="每帧投针数").grid(row=2, column=0, sticky="w", pady=(10, 0))
        batch_scale = ttk.Scale(controls, from_=1, to=300, variable=self.batch_size, command=self._on_batch_change)
        batch_scale.grid(row=2, column=1, sticky="ew", padx=(8, 0), pady=(10, 0))
        self.batch_value = ttk.Label(controls, text=str(self.batch_size.get()))
        self.batch_value.grid(row=2, column=2, sticky="e", padx=(8, 0), pady=(10, 0))

        ttk.Label(controls, text="刷新间隔(ms)").grid(row=3, column=0, sticky="w", pady=(10, 0))
        tick_scale = ttk.Scale(controls, from_=10, to=100, variable=self.tick_ms, command=self._on_tick_change)
        tick_scale.grid(row=3, column=1, sticky="ew", padx=(8, 0), pady=(10, 0))
        self.tick_value = ttk.Label(controls, text=str(self.tick_ms.get()))
        self.tick_value.grid(row=3, column=2, sticky="e", padx=(8, 0), pady=(10, 0))

        controls.columnconfigure(1, weight=1)

        btn_frame = ttk.Frame(right)
        btn_frame.pack(fill=tk.X, pady=(0, 10))

        self.start_button = ttk.Button(btn_frame, text="开始", command=self.toggle_running)
        self.start_button.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.step_button = ttk.Button(btn_frame, text="单步投针", command=lambda: self.drop_needles(1))
        self.step_button.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)

        btn_frame2 = ttk.Frame(right)
        btn_frame2.pack(fill=tk.X, pady=(0, 10))

        self.reset_button = ttk.Button(btn_frame2, text="重置", command=self.reset)
        self.reset_button.pack(side=tk.LEFT, fill=tk.X, expand=True)

        self.export_button = ttk.Button(btn_frame2, text="导出数据", command=self.export_stats)
        self.export_button.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(6, 0))

        stats = ttk.LabelFrame(right, text="实时统计", padding=10)
        stats.pack(fill=tk.X)

        self._stat_row(stats, 0, "总投针数 N", self.total_var)
        self._stat_row(stats, 1, "命中数 H", self.hit_var)
        self._stat_row(stats, 2, "命中率 H/N", self.hit_ratio_var)
        self._stat_row(stats, 3, "π 估计值", self.pi_var)
        self._stat_row(stats, 4, "相对误差", self.error_var)

        tips = ttk.LabelFrame(right, text="提示", padding=10)
        tips.pack(fill=tk.X, pady=(10, 0))
        ttk.Label(
            tips,
            text="蓝色：未命中\n红色：命中平行线\n建议运行一段时间后观察 π 的收敛",
            justify=tk.LEFT,
        ).pack(anchor="w")

    @staticmethod
    def _stat_row(parent: ttk.LabelFrame, row: int, name: str, var: tk.StringVar) -> None:
        ttk.Label(parent, text=name).grid(row=row, column=0, sticky="w", pady=2)
        ttk.Label(parent, textvariable=var, font=("Consolas", 10, "bold")).grid(row=row, column=1, sticky="e", pady=2)
        parent.columnconfigure(1, weight=1)

    def _on_spacing_change(self, _value: str) -> None:
        spacing = float(self.line_spacing.get())
        self.spacing_value.config(text=f"{spacing:.1f}")

        # 蒲丰经典公式要求 L <= t，这里自动限制针长上界以避免错误估算。
        if self.needle_length.get() > spacing:
            self.needle_length.set(spacing)
            self.length_value.config(text=f"{spacing:.1f}")

        self._redraw_all()
        self._update_stats()

    def _on_length_change(self, _value: str) -> None:
        spacing = float(self.line_spacing.get())
        length = min(float(self.needle_length.get()), spacing)
        if length != self.needle_length.get():
            self.needle_length.set(length)
        self.length_value.config(text=f"{length:.1f}")
        self._update_stats()

    def _on_batch_change(self, _value: str) -> None:
        self.batch_value.config(text=str(int(self.batch_size.get())))

    def _on_tick_change(self, _value: str) -> None:
        self.tick_value.config(text=str(int(self.tick_ms.get())))

    def world_to_canvas(self, x: float, y: float) -> tuple[float, float]:
        w = max(self.canvas.winfo_width(), 1)
        h = max(self.canvas.winfo_height(), 1)
        pad = 24

        usable_w = max(w - pad * 2, 1)
        usable_h = max(h - pad * 2, 1)

        cx = pad + (x / self.world_width) * usable_w
        cy = pad + (y / self.world_height) * usable_h
        return cx, cy

    def _draw_background_lines(self) -> None:
        self.canvas.delete("line_grid")
        spacing = float(self.line_spacing.get())
        y = 0.0
        while y <= self.world_height + 1e-9:
            x1, y1 = self.world_to_canvas(0.0, y)
            x2, y2 = self.world_to_canvas(self.world_width, y)
            self.canvas.create_line(x1, y1, x2, y2, fill="#d8d2c4", width=2, tags="line_grid")
            y += spacing

    def _redraw_all(self) -> None:
        self._draw_background_lines()

        # 背景重绘后，保留当前可见针的世界坐标并重新绘制。
        old_items = list(self.needle_items)
        self.needle_items.clear()
        for item in old_items:
            try:
                data = self.canvas.gettags(item)
                self.canvas.delete(item)
                if len(data) == 6 and data[0] == "needle":
                    x1, y1, x2, y2 = map(float, data[1:5])
                    hit = data[5] == "1"
                    self._draw_needle(x1, y1, x2, y2, hit)
            except tk.TclError:
                continue

    def _draw_needle(self, x1: float, y1: float, x2: float, y2: float, hit: bool) -> None:
        cx1, cy1 = self.world_to_canvas(x1, y1)
        cx2, cy2 = self.world_to_canvas(x2, y2)
        color = "#d64541" if hit else "#2b78c5"

        item = self.canvas.create_line(
            cx1,
            cy1,
            cx2,
            cy2,
            fill=color,
            width=2,
            tags=("needle", f"{x1}", f"{y1}", f"{x2}", f"{y2}", "1" if hit else "0"),
        )
        self.needle_items.append(item)

        if len(self.needle_items) > self.max_display_needles:
            old = self.needle_items.popleft()
            self.canvas.delete(old)

    def _drop_one(self) -> None:
        """投掷单根针"""
        spacing = float(self.line_spacing.get())
        length = float(self.needle_length.get())

        x_center = random.uniform(0, self.world_width)
        y_center = random.uniform(0, self.world_height)
        theta = random.uniform(0.0, math.pi)

        dx = 0.5 * length * math.cos(theta)
        dy = 0.5 * length * math.sin(theta)

        x1 = x_center - dx
        y1 = y_center - dy
        x2 = x_center + dx
        y2 = y_center + dy

        # 通过中心点到最近平行线的距离判断是否相交。
        mod = y_center % spacing
        dist_to_nearest_line = min(mod, spacing - mod)
        hit = dist_to_nearest_line <= (0.5 * length * abs(math.sin(theta)))

        self.total_needles += 1
        if hit:
            self.hit_needles += 1

        self._draw_needle(x1, y1, x2, y2, hit)

    def drop_needles(self, count: int) -> None:
        """
        投掷多根針

        参数:
            count: 投针数量
        """
        for _ in range(count):
            self._drop_one()
        self._update_stats()

    def _update_stats(self) -> None:
        """
        更新统计显示

        计算并刷新：命中率、π 估算值、相对误差等
        """
        total = self.total_needles
        hits = self.hit_needles

        self.total_var.set(str(total))
        self.hit_var.set(str(hits))

        if total > 0:
            hit_ratio = hits / total
            self.hit_ratio_var.set(f"{hit_ratio:.8f}")
        else:
            self.hit_ratio_var.set("0.00000000")

        spacing = float(self.line_spacing.get())
        length = float(self.needle_length.get())

        # π 估算公式：π ≈ 2*L*N / (t*H)
        # 条件：L ≤ t，且需要足够的命中次数（H ≥ 1）
        if hits > 0 and length <= spacing:
            pi_est = (2.0 * length * total) / (spacing * hits)
            rel_err = abs(pi_est - math.pi) / math.pi
            self.pi_var.set(f"{pi_est:.10f}")
            self.error_var.set(f"{rel_err:.6%}")
        else:
            reason = "需要更多命中" if hits == 0 else "针长 L 必须 ≤ 线距 t"
            self.pi_var.set(f"- ({reason})")
            self.error_var.set("-")

    def toggle_running(self) -> None:
        """切换运行/暂停状态"""
        self.running = not self.running
        self.start_button.config(text="暂停" if self.running else "开始")
        self.step_button.config(state=tk.DISABLED if self.running else tk.NORMAL)

        if self.running:
            self._schedule_tick()
        else:
            self._cancel_tick()

    def _schedule_tick(self) -> None:
        """
        计划下一帧的投针

        根据参数进行一批投针，然后为下一帧注册定时器
        """
        self.drop_needles(int(self.batch_size.get()))
        if self.running:
            self.after_id = self.root.after(int(self.tick_ms.get()), self._schedule_tick)

    def _cancel_tick(self) -> None:
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None

    def reset(self) -> None:
        """重置模拟：清空数据和画布"""
        self.running = False
        self._cancel_tick()
        self.start_button.config(text="开始")
        self.step_button.config(state=tk.NORMAL)

        self.total_needles = 0
        self.hit_needles = 0
        self._update_stats()

        while self.needle_items:
            self.canvas.delete(self.needle_items.popleft())

        self._draw_background_lines()

    def export_stats(self) -> None:
        """导出当前统计数据到文件"""
        spacing = float(self.line_spacing.get())
        length = float(self.needle_length.get())
        total = self.total_needles
        hits = self.hit_needles

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"buffon_stats_{timestamp}.csv"

        with open(filename, "w", encoding="utf-8") as f:
            f.write("蒲丰投针问题模拟统计数据\n")
            f.write(f"导出时间,{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            f.write("参数设置\n")
            f.write(f"线距(t),{spacing}\n")
            f.write(f"针长(L),{length}\n")
            f.write(f"L ≤ t,{length <= spacing}\n\n")
            f.write("统计结果\n")
            f.write(f"总投针数(N),{total}\n")
            f.write(f"命中数(H),{hits}\n")
            if total > 0:
                f.write(f"命中率(H/N),{hits / total:.8f}\n")
            if hits > 0 and length <= spacing:
                pi_est = (2.0 * length * total) / (spacing * hits)
                f.write(f"π估计值,{pi_est:.10f}\n")
                f.write(f"实际π,{math.pi:.10f}\n")
                f.write(f"相对误差,{abs(pi_est - math.pi) / math.pi:.6%}\n")

        print(f"数据已导出到: {filename}")


def main() -> None:
    """主函数：初始化Tkinter并启动应用"""
    root = tk.Tk()

    # 在 Windows 上尽量让 ttk 使用更现代的主题。
    style = ttk.Style(root)
    if "vista" in style.theme_names():
        style.theme_use("vista")

    app = BuffonSimulatorApp(root)
    app._update_stats()
    root.mainloop()


if __name__ == "__main__":
    main()
