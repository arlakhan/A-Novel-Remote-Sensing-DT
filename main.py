#!/usr/bin/env python3
"""SDO-FLDT simulator entry point.

  python main.py                         # open the GUI (procedural scenes if no VisDrone folder)
  python main.py --visdrone D:\\VisDrone2019-DET-train
  python main.py --headless --duration 120 --strategy sdo
  python main.py --benchmark             # 5-approach benchmark, writes outputs/*.csv|png
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sdofldt.config import Config, DATA_DIR, OUT_DIR  # noqa: E402
from sdofldt.offloading import ORDER, STRATEGIES  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--visdrone", default=None, help="folder with VisDrone images (auto-detects DET/VID layout)")
    ap.add_argument("--strategy", default="sdo", choices=ORDER)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--uavs", type=int, default=30)
    ap.add_argument("--headless", action="store_true", help="no GUI: run one simulation and print the summary")
    ap.add_argument("--benchmark", action="store_true", help="no GUI: run all 5 approaches and export results")
    ap.add_argument("--duration", type=float, default=120.0)
    a = ap.parse_args()

    root = a.visdrone
    if root is None:
        default = os.path.join(DATA_DIR, "visdrone")
        if any(f.lower().endswith((".jpg", ".png")) for _, _, fs in os.walk(default) for f in fs):
            root = default

    if a.headless or a.benchmark:
        from sdofldt.visdrone import FrameSource
        src = FrameSource(root)
        print("Data:", src.description)
        if a.benchmark:
            from sdofldt import benchmark as bm
            from matplotlib.figure import Figure
            res = bm.run_benchmark(src, a.duration, a.seed, a.uavs, progress=lambda m, f: print(f"  {m}"))
            print("CSV:", bm.save_csv(res))
            for name, fn in (("benchmark_measured", bm.plot_benchmark), ("benchmark_paper_vs_measured", bm.plot_paper_vs_measured),
                             ("benchmark_timeseries", bm.plot_timeseries)):
                fig = Figure(figsize=(14, 6), dpi=110)
                fn(fig, res)
                fig.savefig(os.path.join(OUT_DIR, name + ".png"))
            print("PNGs saved in", OUT_DIR)
            for k in ORDER:
                r = res[k]
                print(f"{r['strategy']:<30} sync {r['sync_delay_ms']:6.0f} ms | F_DT {r['dt_fidelity_pct']:5.1f}% | "
                      f"tasks {r['task_completion_pct']:5.1f}% | edge CPU {r['cpu_edge_pct']:4.0f}% | recovery {r['recovery_s']:5.1f}s")
        else:
            from sdofldt.simulator import Simulation
            cfg = Config()
            cfg.crypto_mode = "off"
            sim = Simulation(cfg, a.strategy, src, a.seed, a.uavs)
            s = sim.run(a.duration)
            for k, v in s.items():
                print(f"{k:28} {v:.3f}" if isinstance(v, float) else f"{k:28} {v}")
        return

    try:
        from sdofldt.gui.app import run_gui
    except ImportError as e:
        sys.exit(f"GUI unavailable ({e}). Install Tk (Linux: sudo apt install python3-tk) or use --headless.")
    run_gui(root, a.strategy, a.seed)


if __name__ == "__main__":
    main()
