#!/usr/bin/env python3
import os
import sys
from array import array
from bisect import bisect_right
from itertools import chain, islice, repeat
import os as _os


def read_input():
    in_dir = os.environ.get("IN_DIR", "/input")
    names = [n for n in os.listdir(in_dir) if n.endswith(".in")]
    if len(names) != 1:
        names.sort()
    path = os.path.join(in_dir, names[0])
    with open(path, "rb") as f:
        data = f.read()
    # parse ints (including possible negatives not expected, but be safe)
    nums = []
    val = 0
    sign = 1
    in_num = False
    for b in data:
        if 48 <= b <= 57:
            val = val * 10 + (b - 48)
            in_num = True
        else:
            if in_num:
                nums.append(sign * val)
                val = 0
                sign = 1
                in_num = False
            if b == 45:
                sign = -1
            else:
                sign = 1
    if in_num:
        nums.append(sign * val)
    return names[0], nums


def solve_all_fit(items):
    total = 0
    for w, v in items:
        total += v
    return total


def meet_in_middle(items, W):
    # items: list of (w,v), n <= 30
    n = len(items)
    mid = n // 2
    left = items[:mid]
    right = items[mid:]

    def enumerate_half(half):
        res = [(0, 0)]
        for w, v in half:
            cur = res
            extra = [(cw + w, cv + v) for (cw, cv) in cur]
            merged = []
            i = j = 0
            len_cur = len(cur)
            len_extra = len(extra)
            while i < len_cur and j < len_extra:
                a = cur[i]
                b = extra[j]
                aw = a[0]; bw = b[0]
                if aw < bw:
                    merged.append(a); i += 1
                elif bw < aw:
                    merged.append(b); j += 1
                else:
                    if a[1] >= b[1]:
                        merged.append(a)
                    else:
                        merged.append(b)
                    i += 1
                    j += 1
            if i < len_cur:
                merged.extend(cur[i:])
            elif j < len_extra:
                merged.extend(extra[j:])
            pruned = []
            best_v = -1
            for cw, cv in merged:
                if cw > W:
                    break
                if cv > best_v:
                    pruned.append((cw, cv))
                    best_v = cv
            res = pruned
        return res

    l = enumerate_half(left)
    r = enumerate_half(right)
    # r should be pruned by weight with increasing value
    # For each left, binary search right for W - lw
    # build arrays for r
    r_w = [p[0] for p in r]
    r_v = [p[1] for p in r]
    # prefix max of values in r (already increasing but be explicit)
    best = 0
    for lw, lv in l:
        rem = W - lw
        if rem < 0:
            continue
        j = bisect_right(r_w, rem) - 1
        if j >= 0:
            val = lv + r_v[j]
            if val > best:
                best = val
        else:
            if lv > best:
                best = lv
    return best


_C_CAP = None
_C_VAL = None

def _build_c_lib():
    global _C_CAP, _C_VAL
    if _C_CAP is not None:
        return
    import ctypes, subprocess, tempfile, sys, os as _os
    src = r'''
#include <stdint.h>
#include <string.h>
void cap_dp(int64_t *dp, int W, int32_t *ws, int64_t *vs, int n){
    for(int i=0;i<n;i++){
        int w = ws[i];
        int64_t v = vs[i];
        for(int cap=W; cap>=w; cap--){
            int64_t nv = dp[cap-w] + v;
            if(nv > dp[cap]) dp[cap] = nv;
        }
    }
}
long long cap_dp_ans(int64_t *dp, int W){
    int64_t best = 0;
    for(int i=0;i<=W;i++){ if(dp[i]>best) best=dp[i]; }
    return (long long)best;
}
void val_dp(uint64_t *dp, int maxv, int64_t *ws, int32_t *vs, int n){
    for(int i=0;i<n;i++){
        uint64_t w = (uint64_t)ws[i];
        int32_t v = vs[i];
        for(int val=maxv; val>=v; val--){
            uint64_t nw = dp[val-v] + w;
            uint64_t cur = dp[val];
            if(nw < cur) dp[val] = nw;
        }
    }
}
int val_dp_ans(uint64_t *dp, int maxv, uint64_t W){
    for(int v=maxv; v>=0; v--){ if(dp[v] <= W) return v; }
    return 0;
}
'''
    try:
        tmp = tempfile.gettempdir()
        so = _os.path.join(tmp, 'knap_cdp_v2.so')
        cpath = _os.path.join(tmp, 'knap_cdp_v2.c')
        if not _os.path.exists(so):
            with open(cpath,'w') as f: f.write(src)
            r = subprocess.run(['gcc','-shared','-O2','-pipe','-fPIC','-o',so,cpath], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            if r.returncode != 0:
                _C_CAP = False; _C_VAL = False; return
        lib = ctypes.CDLL(so)
        lib.cap_dp.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
        lib.cap_dp.restype = None
        lib.cap_dp_ans.argtypes = [ctypes.c_void_p, ctypes.c_int]
        lib.cap_dp_ans.restype = ctypes.c_longlong
        lib.val_dp.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int]
        lib.val_dp.restype = None
        lib.val_dp_ans.argtypes = [ctypes.c_void_p, ctypes.c_int, ctypes.c_ulonglong]
        lib.val_dp_ans.restype = ctypes.c_int
        _C_CAP = lib
        _C_VAL = lib
    except Exception:
        _C_CAP = False
        _C_VAL = False


def capacity_dp(items, W):
    W = int(W)
    groups = {}
    for w, v in items:
        w = int(w)
        if w <= 0 or w > W:
            continue
        if v <= 0:
            continue
        g = groups.get(w)
        if g is None:
            groups[w] = [v]
        else:
            g.append(v)
    ws = []
    vs = []
    for w, vals in groups.items():
        vals.sort(reverse=True)
        max_k = W // w
        if len(vals) > max_k:
            vals = vals[:max_k]
        for v in vals:
            ws.append(w)
            vs.append(v)
    n = len(ws)
    if n == 0:
        return 0
    _build_c_lib()
    lib = _C_CAP
    if lib and lib is not False and not _os.environ.get('KNAP_FORCE_PY'):
        dp = array('q', [0]) * (W + 1)
        import ctypes
        ws_arr = (ctypes.c_int32 * n)(*ws)
        vs_arr = (ctypes.c_int64 * n)(*vs)
        dp_addr = ctypes.addressof(ctypes.c_int64.from_buffer(dp))
        lib.cap_dp(dp_addr, W, ctypes.addressof(ws_arr), ctypes.addressof(vs_arr), n)
        return int(lib.cap_dp_ans(dp_addr, W))
    dp = [0] * (W + 1)
    _max = max
    _islice = islice
    _repeat = repeat
    _chain = chain
    for i in range(n):
        ww = ws[i]; vv = vs[i]
        if vv <= 0:
            continue
        # 0/1: new[cap] = max(dp[cap], dp[cap-ww] + vv) for cap>=ww else dp[cap]
        dp = list(map(_max, dp, _chain(_repeat(0, ww), (x + vv for x in _islice(dp, 0, W + 1 - ww)))))
    ans = 0
    for x in dp:
        if x > ans:
            ans = x
    return ans


def value_dp(items, W):
    groups = {}
    total_value = 0
    for w, v in items:
        w = int(w); v = int(v)
        if w <= 0 or w > W or v <= 0:
            continue
        total_value += v
        g = groups.get(v)
        if g is None:
            groups[v] = [w]
        else:
            g.append(w)
    if not groups:
        return 0
    ws = []
    vs = []
    for v, wlist in groups.items():
        wlist.sort()
        for w in wlist:
            ws.append(w)
            vs.append(v)
    n = len(ws)
    Wlim = int(W)
    INF = Wlim + 1
    _build_c_lib()
    lib = _C_VAL
    if lib and lib is not False and not _os.environ.get('KNAP_FORCE_PY'):
        if INF > 2**64 - 1:
            INF = 2**64 - 1
        dp = array('Q', [INF]) * (total_value + 1)
        dp[0] = 0
        import ctypes
        ws_arr = (ctypes.c_int64 * n)(*ws)
        vs_arr = (ctypes.c_int32 * n)(*vs)
        dp_addr = ctypes.addressof(ctypes.c_uint64.from_buffer(dp))
        lib.val_dp(dp_addr, total_value, ctypes.addressof(ws_arr), ctypes.addressof(vs_arr), n)
        return int(lib.val_dp_ans(dp_addr, total_value, int(W)))
    dp = [INF] * (total_value + 1)
    dp[0] = 0
    _min = min
    _islice = islice
    _repeat = repeat
    _chain = chain
    for i in range(n):
        ww = ws[i]; vv = vs[i]
        # 0/1: new[val] = min(dp[val], dp[val-vv] + ww) for val>=vv
        dp = list(map(_min, dp, _chain(_repeat(INF, vv), (x + ww for x in _islice(dp, 0, total_value + 1 - vv)))))
    for val in range(total_value, -1, -1):
        if dp[val] <= Wlim:
            return val
    return 0


def solve_case(N, W, items):
    # items is list of (w,v) length N
    if W <= 0 or N == 0:
        # but weight 0 items with value can be taken if W>=0? W<=0 means cap 0, weight 0 items still fit.
        if N == 0:
            return 0
        free_v = 0
        for w, v in items:
            if w <= 0 and v > 0 and W >= 0:
                free_v += v
        return free_v
    usable = []
    sw = 0
    sv = 0
    free_v = 0
    for w, v in items:
        if w < 0:
            w = 0
        if v < 0:
            v = 0
        if w <= W:
            if w == 0:
                if v > 0:
                    free_v += v
                continue
            usable.append((w, v))
            sw += w
            sv += v
    n = len(usable)
    if n == 0:
        return free_v
    if sw <= W:
        return sv + free_v
    if n <= 30:
        return meet_in_middle(usable, W) + free_v
    if W <= 2_000_000 and n * W <= 2_000_000:
        return capacity_dp(usable, W) + free_v
    if sv <= 2_000_000 and n * sv <= 2_000_000:
        return value_dp(usable, W) + free_v
    if W >= 0 and W <= 10_000_000 and n * W <= 2_000_000:
        return capacity_dp(usable, W) + free_v
    if sv <= 10_000_000 and n * sv <= 2_000_000:
        return value_dp(usable, W) + free_v
    if n <= 40:
        return meet_in_middle(usable, W) + free_v
    if W <= 200_000:
        return capacity_dp(usable, W) + free_v
    if sv <= 200_000:
        return value_dp(usable, W) + free_v
    if sv <= 5_000_000:
        return value_dp(usable, W) + free_v
    return branch_and_bound(usable, W) + free_v


def branch_and_bound(items, W):
    # simple branch and bound for unexpected cases
    # sort by value/weight desc
    items2 = [(w, v) for w, v in items if w <= W and v > 0]
    items2.sort(key=lambda x: (-(x[1] / x[0]), x[0]))
    n = len(items2)
    # prefix sums
    prefix_w = [0] * (n + 1)
    prefix_v = [0] * (n + 1)
    for i in range(n):
        prefix_w[i + 1] = prefix_w[i] + items2[i][0]
        prefix_v[i + 1] = prefix_v[i] + items2[i][1]

    best = 0
    sys.setrecursionlimit(max(10000, n + 100))

    def bound(i, cw, cv):
        # fractional bound
        rem = W - cw
        b = cv
        for j in range(i, n):
            w, v = items2[j]
            if w <= rem:
                rem -= w
                b += v
            else:
                b += v * (rem / w)
                break
        return b

    # iterative DFS
    stack = [(0, 0, 0, 0)]  # (i, cw, cv, state) state 0=try include,1=try exclude,2=done
    # easier recursive with limit; but n can be large. Use iterative.
    # For safety implement iterative.
    # stack holds frames: (index, current_weight, current_value, phase)
    # phase 0: not decided, 1: included done go exclude
    best_local = 0
    # Use explicit stack
    stack = []
    # push initial
    cw = 0
    cv = 0
    i = 0
    # We'll do iterative DFS
    # frames: (i,cw,cv, branched)
    stack.append([0, 0, 0, 0])
    while stack:
        i, cw, cv, state = stack[-1]
        if i == n:
            if cv > best_local:
                best_local = cv
            stack.pop()
            continue
        if state == 0:
            stack[-1][3] = 1
            w, v = items2[i]
            if cw + w <= W:
                nv = cv + v
                if nv > best_local:
                    best_local = nv
                # bound check
                b = nv
                rem = W - (cw + w)
                ok = True
                # quick bound
                # compute fractional bound from i+1
                fb = nv
                rrem = rem
                for j in range(i + 1, n):
                    wj, vj = items2[j]
                    if wj <= rrem:
                        rrem -= wj
                        fb += vj
                    else:
                        fb += vj * (rrem / wj)
                        break
                if fb > best_local:
                    stack.append([i + 1, cw + w, nv, 0])
            continue
        elif state == 1:
            stack[-1][3] = 2
            # exclude item i
            # bound
            fb = cv
            rrem = W - cw
            for j in range(i + 1, n):
                wj, vj = items2[j]
                if wj <= rrem:
                    rrem -= wj
                    fb += vj
                else:
                    fb += vj * (rrem / wj)
                    break
            if fb > best_local:
                stack.append([i + 1, cw, cv, 0])
            continue
        else:
            stack.pop()
    return best_local


def main():
    in_name, nums = read_input()
    if not nums:
        return
    it = iter(nums)
    try:
        T = int(next(it))
    except StopIteration:
        return
    out_lines = []
    for _ in range(T):
        try:
            N = int(next(it))
            W = int(next(it))
        except StopIteration:
            # missing case header
            out_lines.append('0')
            continue
        items = []
        # read N items
        for _i in range(N):
            try:
                w = int(next(it))
                v = int(next(it))
            except StopIteration:
                w = 0
                v = 0
            items.append((w, v))
        ans = solve_case(N, W, items)
        out_lines.append(str(ans))

    out_dir = os.environ.get("OUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    base = in_name
    if base.endswith('.in'):
        out_name = base[:-3] + '.out'
    else:
        out_name = base + '.out'
    out_path = os.path.join(out_dir, out_name)
    # write output
    with open(out_path, 'w') as f:
        f.write('\n'.join(out_lines))
        f.write('\n')


if __name__ == '__main__':
    main()
