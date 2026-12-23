import heapq
import itertools
import networkx as nx
import matplotlib.pyplot as plt

INF = float('inf')

# ---------------- input ----------------
grid_rows = [
    "00010000",
    "01000010",
    "00001000",
    "00100100"
]

grid = [[int(ch) for ch in row] for row in grid_rows]
R, C = len(grid), len(grid[0])

SRC, SINK = 'SRC', 'SINK'

# ---------------- settings ----------------
START_TIME = 0
END_TIME = C  # الزمن ينتهي بطول العقد الكامل (عدد الأعمدة)

STAY_COST = 0
SWITCH_COST = 100
GAP_REWARD_PER_ZERO = 50
PENALTY_K = 60          # الثابت K في المعادلة K/gap

# ---------------- gap detection (reward: fully enclosed gaps OR edge-to-1 gaps) ----------------
GAP = {}


def rebuild_gap():
    """إعادة حساب GAP بناءً على grid الحالي (يُستدعى بعد أي تعديل على grid)."""
    global GAP
    GAP = {}
    for r in range(R):
        c = 0
        while c < C:
            if grid[r][c] == 1:
                c += 1
                continue
            start = c
            while c < C and grid[r][c] == 0:
                c += 1
            end = c - 1
            left_ok = (start == 0) or (start - 1 >= 0 and grid[r][start - 1] == 1)
            right_ok = (end == C - 1) or (end + 1 < C and grid[r][end + 1] == 1)
            if left_ok and right_ok:
                reward = (end - start + 1) * GAP_REWARD_PER_ZERO
                for cc in range(start, end + 1):
                    GAP[(r, cc)] = (start, end, reward)


rebuild_gap()

# ---------------- gap_before / gap_after via bitmask ----------------
row_mask = []


def rebuild_row_mask():
    """إعادة بناء bitmasks بناءً على grid الحالي."""
    global row_mask
    row_mask = []
    for r in range(R):
        m = 0
        for c in range(C):
            if grid[r][c] == 1:
                m |= (1 << c)
        row_mask.append(m)


rebuild_row_mask()


def gap_before(r, c):
    m = row_mask[r]
    mask = (1 << c) - 1
    before = m & mask
    if before == 0:
        return c
    highest = before.bit_length() - 1
    return c - highest - 1


def gap_after(r, c):
    m = row_mask[r]
    after = m >> (c + 1)
    if after == 0:
        return C - c - 1
    tz = (after & -after).bit_length() - 1
    return tz


def nearest_1_before_pos(r, c):
    """
    موقع أقرب 1 قبل الخانة c في السطر r.
    إذا لم يوجد 1 قبل c، نُعيد -1 (نعتبر '1 وهمي' قبل بداية السطر).
    """
    m = row_mask[r]
    mask = (1 << c) - 1
    before = m & mask
    if before == 0:
        return -1
    return before.bit_length() - 1


def nearest_1_after_pos(r, c):
    """
    موقع أقرب 1 بعد الخانة c في السطر r.
    إذا لم يوجد 1 بعد c، نُعيد C (نعتبر '1 وهمي' بعد نهاية السطر).
    """
    m = row_mask[r]
    after = m >> (c + 1)
    if after == 0:
        return C
    tz = (after & -after).bit_length() - 1
    return c + 1 + tz


def block_size_at(r, c):
    """
    حجم البلوك الفاضي (المتصل) الذي يحتوي الخانة (r, c).
    نستخدم أقرب 1 على كل جانب — أو حواف السطر ككأنها 1 وهمي.
    """
    left = nearest_1_before_pos(r, c)     # -1 إذا لا يوجد
    right = nearest_1_after_pos(r, c)     # C إذا لا يوجد
    return right - left - 1


def entry_penalty(r, c):
    """
    مساهمة ΔPiecePenalty عند الدخول للسلوت r عند خانة c.
    ΔPP = PP_after − PP_before

    عند الدخول نحسب:
      + K/gap_before   →  penalty للفراغ المتروك على اليسار (part of PP_after)
      − K/block_size   →  خصم PP_before للبلوك الكامل قبل الحجز

    (K/gap_after يُضاف عند الخروج — انظر exit_penalty)
    """
    gb = gap_before(r, c)
    block = block_size_at(r, c)
    pen_left = PENALTY_K / gb if gb > 0 else 0
    pp_before = PENALTY_K / block if block > 0 else 0
    return pen_left - pp_before


def exit_penalty(r, c):
    """
    مساهمة ΔPiecePenalty عند الخروج من السلوت r عند خانة c.
    نحسب فقط K/gap_after (فراغ متروك على اليمين).
    خصم PP_before تم مسبقاً في entry_penalty.
    """
    ga = gap_after(r, c)
    return PENALTY_K / ga if ga > 0 else 0

# ---------------- helpers ----------------


def is_grid_node(n):
    return isinstance(n, tuple) and len(n) >= 2


def states_of(r, c):
    return [0, 1] if (r, c) in GAP else [0]


def entry_states(r, c):
    if (r, c) in GAP:
        return [0, 1] if c == GAP[(r, c)][0] else [0]
    return [0]


def validate_cell(cell):
    if not (isinstance(cell, tuple) and len(cell) == 2):
        raise ValueError("العقدة يجب أن تكون (row, col)")
    r, c = cell
    if not (0 <= r < R and 0 <= c < C):
        raise ValueError(f"العقدة {cell} خارج الحدود")
    if grid[r][c] == 1:
        raise ValueError(f"العقدة {cell} مسدودة")

# ---------------- graph building ----------------


def build_graph(start_time, end_time):
    G = nx.DiGraph()
    G.add_node(SRC)
    G.add_node(SINK)

    for r in range(R):
        for c in range(C):
            for s in states_of(r, c):
                G.add_node((r, c, s))

    # بناء الحواف بين الأعمدة ضمن نطاق الزمن المحدد
    for r in range(R):
        for c in range(start_time, end_time - 1):
            if grid[r][c] == 1:
                continue
            for s in states_of(r, c):
                u = (r, c, s)

                # stay في نفس السلوت
                if grid[r][c + 1] == 0:
                    s2 = s if ((r, c) in GAP and (r, c + 1) in GAP) else 0
                    G.add_edge(u, (r, c + 1, s2), weight=STAY_COST)

                # switch إلى سلوت آخر
                base_switch = SWITCH_COST
                gap_reward = 0
                if s == 1 and (r, c) in GAP and c == GAP[(r, c)][1]:
                    gap_reward = GAP[(r, c)][2]
                exit_pen = exit_penalty(r, c)

                for r2 in range(R):
                    if r2 == r:
                        continue
                    if grid[r2][c + 1] == 1:
                        continue
                    enter_pen = entry_penalty(r2, c + 1)
                    total_w = base_switch + exit_pen + enter_pen - gap_reward
                    for s2 in entry_states(r2, c + 1):
                        G.add_edge(u, (r2, c + 1, s2), weight=total_w)

    # SRC → عقد البداية (عند الزمن start_time في أي صف متاح)
    start_col = start_time
    for r in range(R):
        if grid[r][start_col] == 0:
            enter_pen = entry_penalty(r, start_col)
            for s in entry_states(r, start_col):
                G.add_edge(SRC, (r, start_col, s), weight=enter_pen)

    # عقد النهاية (عند الزمن end_time - 1 في أي صف) → SINK
    end_col = end_time - 1
    for r in range(R):
        if grid[r][end_col] == 0:
            exit_pen = exit_penalty(r, end_col)
            for s in states_of(r, end_col):
                gap_reward = 0
                if s == 1 and (r, end_col) in GAP and end_col == GAP[(r, end_col)][1]:
                    gap_reward = GAP[(r, end_col)][2]
                G.add_edge((r, end_col, s), SINK, weight=exit_pen - gap_reward)

    return G

# ---------------- shortest path ----------------


def dijkstra(G, src, dst):
    dist = {n: INF for n in G.nodes}
    prev = {}
    dist[src] = 0
    tie = itertools.count()
    pq = [(0, next(tie), src)]

    while pq:
        d, _, u = heapq.heappop(pq)
        if d > dist[u]:
            continue
        for v, dat in G[u].items():
            nd = d + dat['weight']
            if nd < dist[v]:
                dist[v] = nd
                prev[v] = u
                heapq.heappush(pq, (nd, next(tie), v))

    if dist[dst] == INF:
        return INF, None

    path = [dst]
    while path[-1] != src:
        path.append(prev[path[-1]])
    path.reverse()
    return dist[dst], path

# ---------------- drawing (single view - DAG only) ----------------


def draw(G, path=None, total_cost=None, start_time=None, end_time=None):
    """رسم البيان - نسخة تُستخدم عند التشغيل المستقل."""
    if start_time is None:
        start_time = START_TIME
    if end_time is None:
        end_time = END_TIME

    path = path or []
    path_nodes = list(dict.fromkeys(path))
    path_edges = list(zip(path, path[1:]))

    pos = {}
    for r in range(R):
        for c in range(C):
            pos[(r, c)] = (c * 2.0, -r * 2.0)

    pos[SRC] = (start_time * 2.0 - 2.5, - (R // 2) * 2.0)
    pos[SINK] = ((end_time - 1) * 2.0 + 2.5, - (R // 2) * 2.0)

    fig, ax = plt.subplots(figsize=(15, 6.5))
    _draw_dag_on_axes(ax, G, path, total_cost, start_time, end_time, pos)
    plt.tight_layout()
    plt.subplots_adjust(bottom=0.10)
    plt.show()


def _draw_dag_on_axes(ax, G, path, total_cost, start_time, end_time, pos):
    """المنطق الفعلي للرسم على axes معطى - قابل لإعادة الاستخدام في نافذة الاختبار."""
    path = path or []
    path_nodes = list(dict.fromkeys(path))
    path_edges = list(zip(path, path[1:]))

    all_cells = [(r, c) for r in range(R) for c in range(C)]
    free_cells = [(r, c) for (r, c) in all_cells if grid[r][c] == 0]
    busy_cells = [(r, c) for (r, c) in all_cells if grid[r][c] == 1]

    nx.draw_networkx_nodes(G, pos, nodelist=[SRC], node_color='#2ecc71', node_size=700, ax=ax)
    nx.draw_networkx_nodes(G, pos, nodelist=[SINK], node_color='#9b59b6', node_size=700, ax=ax)
    nx.draw_networkx_labels(G, pos, labels={SRC: f'SRC\nt={start_time}', SINK: f'SINK\nt={end_time}'},
                            font_size=10, font_weight='bold', ax=ax)

    nx.draw_networkx_nodes(G, pos, nodelist=free_cells,
                           node_color='#aed6f1', node_size=700, ax=ax)
    nx.draw_networkx_labels(G, pos, labels={n: '0' for n in free_cells},
                            font_size=11, font_weight='bold', font_color='#1a5490', ax=ax)

    nx.draw_networkx_nodes(G, pos, nodelist=busy_cells, node_color='#f1948a', node_size=700, ax=ax,
                           edgecolors='#922b21', linewidths=1.5)
    nx.draw_networkx_labels(G, pos, labels={n: '1' for n in busy_cells},
                            font_size=11, font_weight='bold', font_color='#7b241c', ax=ax)

    path_simple_nodes = []
    for n in path_nodes:
        if n in (SRC, SINK):
            path_simple_nodes.append(n)
        elif is_grid_node(n):
            path_simple_nodes.append((n[0], n[1]))
    if path_simple_nodes:
        nx.draw_networkx_nodes(G, pos, nodelist=path_simple_nodes,
                               node_color='none', edgecolors='#27ae60',
                               linewidths=4.0, node_size=950, ax=ax)

    simple_edges = {}
    for u, v, d in G.edges(data=True):
        su = u if u in (SRC, SINK) else (u[0], u[1])
        sv = v if v in (SRC, SINK) else (v[0], v[1])
        if su in pos and sv in pos:
            key = (su, sv)
            if key not in simple_edges or d['weight'] < simple_edges[key]:
                simple_edges[key] = d['weight']

    for r in range(R):
        for c in range(start_time, end_time - 1):
            key = ((r, c), (r, c + 1))
            if key not in simple_edges:
                simple_edges[key] = INF

    for c in range(start_time, end_time - 1):
        for r1 in range(R):
            for r2 in range(R):
                if r1 == r2:
                    continue
                key = ((r1, c), (r2, c + 1))
                if key not in simple_edges:
                    simple_edges[key] = INF

    path_simple_edges = set()
    for u, v in path_edges:
        su = u if u in (SRC, SINK) else (u[0], u[1])
        sv = v if v in (SRC, SINK) else (v[0], v[1])
        path_simple_edges.add((su, sv))

    def fmt_w(w):
        if w == INF:
            return "∞"
        if abs(w - round(w)) < 1e-9:
            return f"{int(round(w))}"
        return f"{w:.1f}"

    inf_edges = [e for e, w in simple_edges.items() if w == INF and e not in path_simple_edges]
    finite_normal = [e for e, w in simple_edges.items() if w != INF and e not in path_simple_edges]

    nx.draw_networkx_edges(G, pos, edgelist=inf_edges, edge_color='#e74c3c', style='dashed',
                           arrows=True, arrowsize=8, ax=ax, alpha=0.35, width=0.8)
    nx.draw_networkx_edge_labels(G, pos, edge_labels={e: '∞' for e in inf_edges},
                                 font_size=7, font_color='#c0392b', label_pos=0.5, ax=ax,
                                 bbox=dict(boxstyle='round,pad=0.05', facecolor='white', edgecolor='none', alpha=0.7))

    nx.draw_networkx_edges(G, pos, edgelist=finite_normal, edge_color='#95a5a6', arrows=True, arrowsize=10,
                           ax=ax, alpha=0.55, width=1.2)
    nx.draw_networkx_edge_labels(G, pos, edge_labels={e: fmt_w(simple_edges[e]) for e in finite_normal},
                                 font_size=8, font_color='#34495e', label_pos=0.4, ax=ax,
                                 bbox=dict(boxstyle='round,pad=0.05', facecolor='white', edgecolor='none', alpha=0.85))

    if path_simple_edges:
        nx.draw_networkx_edges(G, pos, edgelist=list(path_simple_edges), edge_color='#27ae60', width=3.5,
                               arrows=True, arrowsize=18, ax=ax)
        nx.draw_networkx_edge_labels(G, pos, edge_labels={e: fmt_w(simple_edges[e]) for e in path_simple_edges},
                                     font_size=9, font_color='#c0392b', font_weight='bold', label_pos=0.4, ax=ax,
                                     bbox=dict(boxstyle='round,pad=0.15', facecolor='#fdf2e9', edgecolor='#c0392b', linewidth=1))

    if total_cost is not None:
        cost_txt = f"Total path cost = {fmt_w(total_cost)}"
        ax.text(0.5, -0.02, cost_txt, transform=ax.transAxes, ha='center', va='top', fontsize=13, fontweight='bold',
                color='#c0392b', bbox=dict(boxstyle='round,pad=0.5', facecolor='#fdf2e9', edgecolor='#c0392b', linewidth=1.5))

    ax.axis('off')


# =====================================================================
# ============  TEST HARNESS (يمكن حذف كل هذا القسم لاحقاً)  =========
# =====================================================================
# دالة واحدة اسمها run_tests_from_excel() تقرأ من ملف Excel وتعرض:
#   - الواجهة الأولى: نظرة عامة على الكراج (كل سلوت كخانات ملونة)
#   - 3 رسمات DAG: واحدة لكل وضع (Conservation, Balance, Optimization)
# المستخدم يضغط أي زر للانتقال للحالة التالية.
# =====================================================================

def run_tests_from_excel(excel_path='garage_tests.xlsx'):
    """
    تابع اختبار — يقرأ سيناريوهات من Excel ويشغلها واحدة تلو الأخرى.
    لكل سيناريو، تُشغَّل الخوارزمية 3 مرات بأوزان الأوضاع الثلاث
    (Conservation, Balance, Optimization) وتُعرض النتائج جنب بعض.

    ⚠️ هذا التابع للاختبار فقط ويمكن حذفه (مع الاستيرادات openpyxl و matplotlib.gridspec).
    """
    import openpyxl
    from matplotlib import gridspec
    from matplotlib.patches import Rectangle

    # ============ إعدادات الأوضاع الثلاثة ============
    # كل tuple: (اسم الوضع, w_sw, w_R)
    # w_sw = SWITCH_COST  |  w_R = GAP_REWARD_PER_ZERO (المكافأة لكل خانة في بلوك مكتمل)
    MODES = [
        ('Conservation', 150, 30),
        ('Balance',      100, 60),
        ('Optimization',  50, 100),
    ]
    MODE_COLORS = {
        'Conservation': '#548235',
        'Balance':      '#BF8F00',
        'Optimization': '#C00000',
    }

    # قراءة السيناريوهات من Excel
    wb = openpyxl.load_workbook(excel_path, data_only=True)
    ws = wb['Test Cases']
    tests = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row or row[0] is None:
            continue
        test_id, desc, s0, s1, s2, s3, s4, req_start, req_end, expected = row[:10]
        tests.append({
            'id': test_id,
            'desc': desc or '',
            'slots': [s0, s1, s2, s3, s4],
            'req_start': int(req_start),
            'req_end': int(req_end),
            'expected': expected or ''
        })
    wb.close()

    if not tests:
        print("لا توجد سيناريوهات في الملف.")
        return

    print(f"تم تحميل {len(tests)} سيناريو من {excel_path}")
    print("لكل سيناريو، الخوارزمية تعمل 3 مرات (Conservation, Balance, Optimization).")
    print("اضغط أي زر للانتقال للسيناريو التالي. Q أو إغلاق النافذة للخروج.")

    state = {'idx': 0, 'done': False}

    # نافذة عريضة أفقياً لاستيعاب 3 عروض للكراج جنب بعض
    fig = plt.figure(figsize=(22, 7))
    fig.canvas.manager.set_window_title('Parking Algorithm — Test Runner (3 Modes)')

    def run_mode(tc, w_sw, w_R):
        """يُشغّل الخوارزمية مرة واحدة بأوزان محددة، ويعيد (dist, path, G)."""
        # نحفظ الأوزان القديمة ونضع الجديدة
        import sys
        m = sys.modules[__name__]
        old_sw = m.SWITCH_COST
        old_r  = m.GAP_REWARD_PER_ZERO
        m.SWITCH_COST = w_sw
        m.GAP_REWARD_PER_ZERO = w_R

        # نعيد بناء الـ GAP لأن reward يعتمد على GAP_REWARD_PER_ZERO
        rebuild_gap()
        rebuild_row_mask()

        try:
            G = build_graph(m.START_TIME, m.END_TIME)
            dist, path = dijkstra(G, SRC, SINK)
        except Exception as e:
            dist, path, G = INF, None, None
            print(f"    [error] {e}")

        # نستعيد الأوزان الأصلية
        m.SWITCH_COST = old_sw
        m.GAP_REWARD_PER_ZERO = old_r

        return dist, path, G

    def render_current():
        """رسم السيناريو الحالي (view 1: garage grid + 3 DAG views)."""
        global grid, R, C, START_TIME, END_TIME

        tc = tests[state['idx']]

        # ============ إعادة تهيئة الكراج ============
        new_grid = [[int(ch) for ch in row_str] for row_str in tc['slots']]
        grid.clear()
        grid.extend(new_grid)
        R = len(grid)
        C = len(grid[0]) if grid else 0
        import sys
        mod = sys.modules[__name__]
        mod.R = R
        mod.C = C
        START_TIME = tc['req_start']
        END_TIME = tc['req_end'] + 1
        mod.START_TIME = START_TIME
        mod.END_TIME = END_TIME

        # ============ تشغيل الوضع الثلاث ============
        results = []  # list of (mode_name, w_sw, w_R, dist, path, G)
        for mode_name, w_sw, w_R in MODES:
            dist, path, G = run_mode(tc, w_sw, w_R)
            results.append((mode_name, w_sw, w_R, dist, path, G))

        # ============ تحضير الرسم: 3 كراجات جنب بعض ============
        fig.clear()
        gs = gridspec.GridSpec(1, 3, wspace=0.15, figure=fig)

        # صياغة الكلفة
        def fmt_c(d):
            if d == INF: return '∞'
            return f"{d:.1f}" if abs(d - round(d)) > 1e-9 else str(int(round(d)))

        # ============ عنوان رئيسي ============
        results_str = "   |   ".join(f"{r[0]}: {fmt_c(r[3])}" for r in results)
        fig.suptitle(
            f"Test {tc['id']}  ({state['idx']+1}/{len(tests)}):  {tc['desc']}\n"
            f"Request window:  t={tc['req_start']}  →  t={tc['req_end']}   "
            f"({tc['req_end']-tc['req_start']+1} hours)   |   "
            f"Costs:  {results_str}",
            fontsize=12, fontweight='bold', color='#1F4E79'
        )

        # ============ رسم كراج لكل وضع ============
        for i, (name, w_sw, w_R, dist, path, G) in enumerate(results):
            ax = fig.add_subplot(gs[0, i])

            # عنوان الكراج (اسم الوضع + الأوزان + الكلفة)
            ax.set_title(
                f"{name}  (w_sw={w_sw}, w_R={w_R})\n"
                f"Total cost = {fmt_c(dist)}",
                fontsize=11, fontweight='bold', color=MODE_COLORS[name]
            )

            ax.set_xlim(-0.5, C + 0.5)
            ax.set_ylim(-0.5, R + 0.5)
            ax.set_aspect('equal')
            ax.invert_yaxis()

            # عقد المسار لهذا الوضع
            path_cells = set()
            if path:
                for n in path:
                    if is_grid_node(n):
                        path_cells.add((n[0], n[1]))

            # رسم الخلايا
            for r in range(R):
                for c in range(C):
                    v = grid[r][c]
                    fc = '#f1948a' if v == 1 else '#aed6f1'
                    ec = '#922b21' if v == 1 else '#5499c7'
                    lw = 1.4 if v == 1 else 0.8
                    ax.add_patch(Rectangle((c, r), 1, 1,
                                            facecolor=fc, edgecolor=ec, linewidth=lw))
                    ax.text(c + 0.5, r + 0.5, str(v), ha='center', va='center',
                            fontsize=12, fontweight='bold',
                            color='#7b241c' if v == 1 else '#1a5490')
                    # علامة إذا الخلية على المسار (بلون الوضع)
                    if (r, c) in path_cells:
                        ax.add_patch(Rectangle((c + 0.10, r + 0.10), 0.80, 0.80,
                                                facecolor='none',
                                                edgecolor=MODE_COLORS[name],
                                                linewidth=3.0))

            # إطار نافذة الطلب
            ws_left, ws_right = tc['req_start'], tc['req_end'] + 1
            ax.add_patch(Rectangle((ws_left, 0), ws_right - ws_left, R,
                                    facecolor='none', edgecolor='#d4ac0d',
                                    linewidth=2.5, linestyle='--'))

            # عناوين الأعمدة
            for c in range(C):
                in_window = tc['req_start'] <= c <= tc['req_end']
                ax.text(c + 0.5, -0.15, f"t={c}", ha='center', va='bottom',
                        fontsize=8, fontweight='bold' if in_window else 'normal',
                        color='#c0392b' if in_window else '#7f8c8d')
            # عناوين الصفوف (فقط للعمود الأول لتوفير المساحة)
            if i == 0:
                for r in range(R):
                    ax.text(-0.15, r + 0.5, f"Slot {r}", ha='right', va='center',
                            fontsize=9, fontweight='bold', color='#1F4E79')

            ax.set_xticks([]); ax.set_yticks([])
            for spine in ax.spines.values():
                spine.set_visible(False)

        # نُعيد الأوزان الافتراضية بعد كل الرسم
        mod.SWITCH_COST = 100
        mod.GAP_REWARD_PER_ZERO = 50
        rebuild_gap()
        rebuild_row_mask()

        # ============ Footer ============
        exp_text = f"Options: {tc['expected'][:150]}" if tc['expected'] else ""
        fig.text(0.5, 0.005,
                 f"{exp_text}\n"
                 "Press any key → next  |  Press Q → quit  |  Close window → exit",
                 ha='center', va='bottom', fontsize=8,
                 color='#555', style='italic')

        fig.canvas.draw_idle()

        # ============ طباعة ملخص ============
        print(f"\n[{tc['id']}] {tc['desc']}")
        print(f"  Window: t={tc['req_start']}..{tc['req_end']}")
        for name, w_sw, w_R, dist, path, _ in results:
            cells = [(n[0], n[1]) for n in (path or []) if is_grid_node(n)]
            print(f"  {name:14s} (w_sw={w_sw}, w_R={w_R}):  cost={fmt_c(dist)}   "
                  f"cells={cells}")

    def on_key(event):
        if event.key in ('q', 'Q', 'escape'):
            state['done'] = True
            plt.close(fig)
            return
        state['idx'] += 1
        if state['idx'] >= len(tests):
            print("\nانتهت السيناريوهات.")
            state['done'] = True
            plt.close(fig)
            return
        render_current()

    def on_close(event):
        state['done'] = True

    fig.canvas.mpl_connect('key_press_event', on_key)
    fig.canvas.mpl_connect('close_event', on_close)

    render_current()
    plt.show()

# =====================================================================
# ==============  END of TEST HARNESS (deletable section)  ============
# =====================================================================


# ---------------- run ----------------
if __name__ == "__main__":
    import sys

    # لتشغيل الاختبارات من Excel:  python parking_bitmask.py test
    if len(sys.argv) > 1 and sys.argv[1] == 'test':
        excel_path = sys.argv[2] if len(sys.argv) > 2 else 'garage_tests.xlsx'
        run_tests_from_excel(excel_path)
    else:
        G = build_graph(START_TIME, END_TIME)
        dist, path = dijkstra(G, SRC, SINK)

        if path is None:
            print("No path")
        else:
            print(f"Best cost: {dist}")
            for u, v in zip(path, path[1:]):
                w = G[u][v]['weight']
                if u == SRC:
                    kind = "enter (start time)"
                elif v == SINK:
                    kind = "exit (end time)"
                elif u[0] == v[0]:
                    kind = "same chain"
                else:
                    kind = f"switch {u[0]}->{v[0]}"
                print(f"  {u} -> {v}  w={w}  ({kind})")

        draw(G, path, total_cost=dist)
