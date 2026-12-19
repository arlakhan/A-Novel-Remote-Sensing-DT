# SDO-FLDT Simulator — UAV Remote Sensing · Urban Digital Twin · Federated-Learning Edge-Cloud
<img width="1910" height="1003" alt="Demo" src="https://github.com/user-attachments/assets/7f6b0ecf-07ad-4da6-9bdd-42c08cbba982" />

Interactive Python/Tkinter implementation of the framework in the paper
*"A Novel Remote Sensing Unmanned Drone System for Urban Digital Twin Based on Federated Learning-Enabled Edge Cloud Networks"*.
It animates the 30-UAV testbed (Table 3), a geospatial **operational** Digital Twin (not a 3-D mesh), secure offloading, and
homomorphically-encrypted federated learning on VisDrone frames, and lets you benchmark SDO-FLDT against four baselines.

## Quick start
```bash
pip install -r requirements.txt          # numpy, matplotlib, Pillow  (Linux also: sudo apt install python3-tk)
python main.py                           # GUI
python main.py --visdrone /path/to/VisDrone2019-DET-train     # real VisDrone frames + annotations
python main.py --headless --strategy sdo --duration 120       # console summary
python main.py --benchmark               # 5-approach benchmark -> outputs/*.csv|png
python tests/test_core.py                # unit tests
xvfb-run -a python scripts/gui_selftest.py   # GUI smoke test + screenshots (Linux)
```
**VisDrone data** (`https://github.com/VisDrone/VisDrone-Dataset`): unzip anywhere and pass `--visdrone`, or use *📂 VisDrone…* in
the GUI. DET (`images/` + `annotations/`) and VID (`sequences/<seq>/` + `annotations/<seq>.txt`) layouts are auto-detected.
Without the dataset a procedural aerial-scene generator (same API/annotation format) is used so everything still runs.
Real frames are assigned to zones by object density (d3 sparse, d1 mixed, d2 crowded) -> non-IID federated data.

## GUI tabs
| Tab | What you see | Paper |
|---|---|---|
| 1 Live simulation | Physical layer (UAVs, edge towers, cloud, packets) above the Digital-Twin layer (◆ DT state coloured by age, red line = spatial sync error, ▪ cloud replica); KPIs; click a drone to inspect | Fig. 1, Eqs. 6-11 |
| 2 Drone camera & secure pipeline | VisDrone frame + boxes, real Paillier ciphertext / SHA-256 / HMAC / σ per partition, **all (edge, λ) candidates scored with Eqs. 12-16**, sliders for HE key size, σ_min, tamper probability | Alg. 2-3, Eq. 12-16 |
| 3 Digital-Twin state | Per-UAV DT records (edge + cloud replica), per-zone fidelity curves | Alg. 4, Eq. 2-11 |
| 4 Edge–cloud & offloading | CPU, latency, backhaul ρ, λ histogram, per-node load, failure reasons | Alg. 5 |
| 5 Federated learning | Live rounds, encrypted-aggregate vs plaintext check, loss gate, fixed-vs-adaptive scheduler comparison | Alg. 5-6, Fig. 19 |
| 6 Benchmark | 5 approaches on one seeded scenario with 2 injected edge faults; scalability sweep 10→100 UAVs; paper-vs-measured | Figs. 10-18 |
| 7 Event log | faults, flagged GPS outliers, FL rounds | |

Toolbar: start/pause, +10 s, speed, approach selector, seed, **Fail edge / Restore** (fault injection), packet animation toggle.

## Project layout
```
main.py                     entry point (GUI / headless / benchmark)
data/uav_testbed_30.csv     Table 3 of the paper;  data/visdrone/  put VisDrone here
sdofldt/config.py           all parameters (Config) – symbols follow Table 1
sdofldt/geo.py              zones/tiles, lat-lon <-> metres, haversine d_H
sdofldt/models.py           UAV kinematics, GPS noise / dead-reckoning drift, Observation O_i(t) (Eq.1)
sdofldt/visdrone.py         VisDrone DET/VID loader + procedural fallback, scene classes
sdofldt/features.py         31-D image features for the FL task
sdofldt/crypto.py           Paillier HE, SHA-256, HMAC, σ score (Alg. 3)
sdofldt/digital_twin.py     zone DT, F_update, E_spatial/E_temporal, fidelity (Eqs. 3-11, Alg. 4)
sdofldt/edge_cloud.py       edge servers (queues, CPU, faults), cloud, backhaul, Wi-Fi/RSSI model
sdofldt/offloading.py       Eqs. 12-16 optimiser + the 5 compared strategies
sdofldt/federated.py        FL with encrypted, packed updates; ciphertext FedAvg; loss gate (Alg. 5-6)
sdofldt/simulator.py        engine wiring Algorithms 1-6, metrics
sdofldt/benchmark.py        benchmark/scaling runners and plots
sdofldt/paper_results.py    numbers reported in the paper (reference only)
sdofldt/gui/                canvases.py (maps) + app.py (tabs)
tests/test_core.py          unit tests;   scripts/gui_selftest.py   GUI smoke test
```

## Algorithm → code map
Alg.1 `Simulation.step` · Alg.2 `Simulation._process` · Alg.3 `crypto.secure_partition`/`Simulation._secure` ·
Alg.4 `DigitalTwin.f_update`+`_apply` · Alg.5 `FLCoordinator.select/run_round` · Alg.6 `FLCoordinator.run_round` (weights n_k/Σn, loss gate ε, version check).
Eq.12-15 `offloading.estimate`; Eq.16 constraints = `Plan.feasible`.

## Honest notes (please read)
* **Measured ≠ paper.** The simulator computes its own numbers from a queueing/radio/DT model. The paper's VisDrone-section values are
  labelled "illustrative" by the authors, so tab 6 shows them *next to* — never as — the measured values. Rankings emerge from the model;
  absolute values differ (e.g. latencies here are ms-scale per observation, Table 5 reports minutes for task batches).
* **Modelling assumptions you may tune** (`Config`, `offloading.STRATEGIES`): failure-detection heartbeat per approach (SDO 1 s, fixed 3 s,
  conventional 5 s, edge/cloud-only no failover), payload factor (selective transmission: SDO 0.65, fixed 0.85), incremental vs full DT sync, reboot time 15 s.
* **Eq. 12 is used literally** (edge and cloud portions add), so λ tends to 0/1 unless Eq. 16 constraints bind.
* **Crypto is demo-grade**: Paillier with ~511-bit modulus so it runs live (use ≥2048-bit + vetted library in production). Per-observation
  encryption is real for the inspected UAV (mode *selected*), modelled (hash stand-in) for the rest; FL updates are always really encrypted.
  Key authority decrypts only the aggregate (a simplification of threshold decryption).
* **Zones**: three 300 m tiles; Table-3 lat/lon are normalised into each UAV's zone tile as its home position (the raw coordinates overlap).
* FL task = scene-density classification (sparse/medium/crowded) with a softmax model; the paper does not define its learning task.
* Table-3 sensor gaps are honoured: no camera ⇒ no image features; no GPS ⇒ dead-reckoning drift (visible as larger DT error).
