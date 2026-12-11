# CER-Intent: 6G Transport Domain Intent Management PoC

> **Proof-of-Concept** — Intent-Based Networking for Ceragon transport devices in 6G architectures.

Translates high-level natural-language or structured intents from operators and agents into specific Ceragon device configurations, applied via simulated NETCONF, TeraFlow SDN, or direct RESTCONF.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│              Intent Input Layer                             │
│   NL Text · Structured JSON · Agent REST API               │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│              Intent Engine                                  │
│  LLM Parser (Gemini) or Rule Parser → Schema Validation    │
│  Conflict Detection · Hardware Capability Checks           │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│              Translation Layer                              │
│  Capacity · QoS · Modulation · Resilience · Slice          │
│  MRMC Script Selection · YANG XML Builder                  │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│     ┌──────────────┐ ┌──────────────┐ ┌──────────────────┐  │
│     │  Simulated   │ │  TeraFlow    │ │  Direct Ceragon  │  │
│     │  Adapter     │ │  SDN Adapter │ │  REST Adapter    │  │
│     │  (default)   │ │  (REST API)  │ │  (RESTCONF)      │  │
│     └──────────────┘ └──────────────┘ └──────────────────┘  │
│              Device Adapter Layer                           │
└──────────────────────────┬──────────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────────┐
│              Closed-Loop Assurance                          │
│  Hardware-Aware Resilience Fallbacks · State Verification  │
│  Append-Only Audit Log                                     │
└─────────────────────────────────────────────────────────────┘
                           │
               Offline-Safe Dashboard (Native SVG)
```

---

## Smart Reconciliation Engine

The system features an advanced **Intent Architect** capable of multi-domain reasoning and constraint solving:

- **Hardware-Aware Fallbacks**: Automatically downgrades intents when hardware limits are hit (e.g., Falling back from Space Diversity to 1+1 HSB on unsupported IP-20C nodes).
- **Optimization (No-Op) Detection**: Intelligently skips configuration steps if the desired optimal state is already active on the device.
- **Reasoning Trace**: Provides a full audit of the Architect's logic for every decision made, visible directly in the dashboard.

---

## Offline Resilience

Optimized for restricted network and field environments:
- **Zero-Dependency Visualizer**: Replaced D3.js with a native SVG engine for 100% reliable topology rendering without internet access.
- **Local Asset Hosting**: All required frontend libraries (Socket.IO) and fonts are hosted locally by the backend.
- **Graceful Degradation**: Dashboard components remain functional even if individual external assets fail to load.

---

## Quick Start

```bash
# 1. Clone / enter the project
cd CER_Intent

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure (optional — works without LLM key)
cp .env.example .env
# Edit .env to add GEMINI_API_KEY if you have one

# 4. Start the system
python run.py

# 5. Open the dashboard
#    → http://localhost:5000
```

---

## Deploy

| | |
|---|---|
| everything emulated, any machine with Docker | `deploy/get-sources.sh && docker compose -f compose.demo.yaml up --build` |
| next to your TeraFlowSDN | `cp .env.example .env` (set `TERAFLOW_URL`), `deploy/get-sources.sh`, `docker compose up -d --build` |
| on TeraFlowSDN's MicroK8s | `deploy/get-sources.sh && deploy/microk8s/deploy.sh` (Helm charts in `deploy/helm/`) |
| Windows, no Docker | `deploy\windows\run-demo.ps1` |

Then open `http://<host>:5000/intent-studio.html`; `/healthz` and `/readyz` are the probes.
The digital twin runs NS-3.45 inside its own image, so pre-flight verdicts come from real
runs. Auto-approval, once switched on, applies a checked intent at once when every guardrail
holds and rolls it back if an objective breaks while it is watched; sign-in with tokens is
`CER_AUTH=token`. Details: [docs/DEPLOY.md](docs/DEPLOY.md).

---

## Supported Intent Types (12 Domains)

| Type | Example Input | Ceragon Config Generated |
|---|---|---|
| **Capacity** | `"Ensure 5 Gbps on link-A-B for eMBB"` | MRMC script #50, 112 MHz BW, ACM 64QAM–2048QAM |
| **QoS** | `"Enforce < 5ms latency on link-D-E for URLLC"` | QoS profile: EF class, DSCP 46, IEEE 802.1Qbv GCL |
| **Modulation** | `"Set minimum ACM to 256QAM on all links"` | ACM profile: min=256QAM, max=2048QAM |
| **Resilience** | `"Enable 1+1 HSB protection on sector-north"` | Protection group: mode=1+1-hsb / active-backup bond |
| **Slice** | `"Allocate 30% to eMBB slice on link-E-H"` | Slice config: VLAN 104 / `user-bridge`, priority 5, 30% BW |
| **Beamforming** | `"Steer 60 GHz beam +15 deg on ctu-96 and run topo-scan"` | `radio-bridge-tg-radio-dn` beam override + `start-topo-scan` RPC |
| **Multi-Band** | `"Bond E-band and 18 GHz microwave on IP-50EX"` | `ceragon-multiband` L1 carrier bonding + hitless failover |
| **Sync / Timing** | `"Configure ITU-T G.8275.1 PTP + SyncE PRC on node-A"` | `ietf-ptp` + `ceragon-sync` / `radio-bridge-tg-gps` |
| **Security** | `"Enable line-rate AES-256 MACsec on link-A-B"` | `ieee802-dot1ae-macsec` + `ceragon-macsec` GCM-AES-256 |
| **Energy** | `"Enable green ATPC and low-load carrier sleep on sector-south"` | Green-ATPC target RSL + secondary carrier sleep |
| **O-RAN xHaul** | `"Provision Split 7.2x eCPRI with BFP9 compression"` | `ceragon-oran-xhaul` BFP-9bit IQ compression & delay window |
| **Interference** | `"Mitigate co-channel interference on 60 GHz sector"` | Channel switch / XPIC cross-pol cancellation + ATPC boost |

---

## Ceragon Portfolio & YANG 1.1 Schema Support

The [`ceragon_tfs_adapter`](file:///c:/CER_Intent/ceragon_tfs_adapter/README.md) supports the full Ceragon & Siklu product portfolio. It bundles the standard YANG 1.1 modules; the Ceragon and Siklu modules stay outside the repository and are read from the directories in `CERAGON_YANG_PATH`:

| Product Family | Models Covered | API Flavor | YANG Schemas |
|---|---|---|---|
| **MultiHaul TG** (60 GHz Terragraph) | `MH-T261` *(lab-verified at `192.168.1.225`)*, `MH-T260`, `MH-T265`, `MH-T280`, `MH-N265`, `MH-N366`, `MH-N367` + family fallback | `siklu_tg` | 62 modules (`radio-bridge-tg-*`, `ietf-snmp-*`, NMDA/RESTCONF) |
| **EtherHaul** (70/80 GHz E-Band & 60 GHz PtP) | `EH-614TX`, `EH-710TX`, `EH-1200TX`, `EH-1200FX`, `EH-2500FX`, `EH-8010FX`, `EH-8020FX` + family fallback | `siklu_eh` | `radio-bridge-eh-radio.yang` + shared `radio-bridge-tg-*` & standard models |
| **FibeAir IP-20** (4–86 GHz CeraOS) | `IP-20C`, `IP-20C-HP`, `IP-20S`, `IP-20E`, `IP-20V`, `IP-20N`, `IP-20A`, `IP-20A-LH`, `IP-20G`, `IP-20GX` + family fallback | `ceraos` | 10 `ceragon-*.yang` modules + `ietf-microwave-radio-link` (RFC 8561) |
| **IP-50** (Disaggregated MW, E-Band & Nodal) | `IP-50C`, `IP-50CX`, `IP-50E`, `IP-50EX`, `IP-50EXA`, `IP-50FX` + family fallback | `ceraos` | 10 `ceragon-*.yang` + `ieee802-dot1q-sched` (802.1Qbv) + `ieee802-dot1ae-macsec` + `ietf-ptp` |
| **IP-100** (Next-Gen 25 Gbps Dual-Carrier E-Band) | `IP-100E` + family fallback | `ceraos` | 10 `ceragon-*.yang` + RFC 8561 + IEEE 802.1Qbv / 802.1AE |

---

## NS-3.45 Functional Digital Twin (`contrib/ceragon`)

The [`ns3_ceragon/contrib/ceragon`](file:///c:/CER_Intent/ns3_ceragon/contrib/ceragon/README.md) C++20 module provides a packet-level **Functional Digital Twin** of all 36 Ceragon/Siklu portfolio entries inside **ns-3.45** (`libns3.45-ceragon-default.so`):

- **ITU-R Millimeter-Wave & Microwave PHY**: ITU-R P.525 free-space path loss, ITU-R P.676 gaseous absorption (including the 60 GHz $O_2$ peak and 22 GHz $H_2O$ line), ITU-R P.838-3 rain attenuation, and ITU-R P.530-17 depolarization (XPD) with time-varying `CeragonWeatherModel`.
- **Hitless ACM & Multi-Carrier Bonding**: CeraOS MRMC (`BPSK`..`4096QAM`) and Siklu 802.11ad (`MCS1`..`MCS12`) state machines with hysteresis, XPIC `2+0` cross-pol cancellation, and `IP-50EX` Multi-Band L1 bonding (E-Band + Microwave anchor).
- **Resilience & 60 GHz Beamforming**: `1+1 HSB`, `Space Diversity`, and Terragraph `active-backup` protection; 60 GHz phased-array beam steering, wind-induced pole sway, and `start-topo-scan` RPC emulation.
- **Deterministic QoS, TSN, Security, Timing & O-RAN**: 8-CoS SP+DRR `CeragonQosQueueDisc` with per-slice PIR shapers, IEEE 802.1Qbv Time-Aware Shaper (GCL), and IEEE 802.1Qbu frame preemption; AES-128/256-GCM MACsec overhead; Green-ATPC + carrier sleep; IEEE 1588v2 PTP / SyncE cTE/dTE/holdover time error; and O-RAN Split 7.2x eCPRI BFP9 dimensioning.
- **Full Documentation**: See [Ceragon Functional Digital Twin for NS-3 Guide](file:///c:/CER_Intent/docs/CERAGON_NS3_FUNCTIONAL_TWIN_GUIDE.md) and Sphinx manual [`doc/ceragon.rst`](file:///c:/CER_Intent/ns3_ceragon/contrib/ceragon/doc/ceragon.rst).

---

## Device Adapter Backends

Select backend via `ADAPTER_BACKEND` environment variable:

| Value | Description | Required Env Vars |
|---|---|---|
| `simulated` (default) | In-memory mock, no device needed | None |
| `teraflow` | TeraFlow SDN controller REST API | `TERAFLOW_URL`, `TERAFLOW_TOKEN` |
| `direct_rest` | Ceragon RESTCONF directly on devices | `CERAGON_DEVICE_MAP`, `CERAGON_USER`, `CERAGON_PASSWORD` |

### TeraFlow Example
```bash
ADAPTER_BACKEND=teraflow
TERAFLOW_URL=http://10.0.0.1:8080
TERAFLOW_TOKEN=your-bearer-token
python run.py
```

### Direct RESTCONF Example
```bash
ADAPTER_BACKEND=direct_rest
CERAGON_DEVICE_MAP={"node-A":"192.168.1.10","node-B":"192.168.1.11"}
CERAGON_USER=admin
CERAGON_PASSWORD=ceragon123
CERAGON_PORT=443
CERAGON_TLS_VERIFY=false  # Lab use only
python run.py
```

---

## REST API

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/intent` | Submit intent (NL text or JSON) |
| `GET` | `/api/v1/intents` | List all intents |
| `GET` | `/api/v1/intents/<id>` | Get specific intent |
| `DELETE` | `/api/v1/intents/<id>` | Delete intent |
| `GET` | `/api/v1/topology` | Network topology + device states |
| `GET` | `/api/v1/devices` | List all nodes and links |
| `GET` | `/api/v1/devices/<id>/state` | Device running config |
| `GET` | `/api/v1/adapter/portfolio` | Full Ceragon product catalog (5 families, 36 models) |
| `GET` | `/api/v1/adapter/schemas` | YANG 1.1 schema catalog (bundled and `CERAGON_YANG_PATH` modules) + dependency closure report |
| `GET` | `/api/v1/adapter/schemas/<module>` | Raw YANG text + parsed metadata for a specific module |
| `GET` | `/api/v1/adapter/telemetry` | Live northbound PM telemetry & event stream from device |
| `POST` | `/api/v1/adapter/control` | Direct southbound SetConfig/DeleteConfig across all 12 domains |
| `POST` | `/api/v1/adapter/subscribe` | Start/stop background bidirectional telemetry streaming |
| `GET` | `/api/v1/digital-twin/ceragon/portfolio` | Query compiled ns-3 `contrib/ceragon` portfolio catalog (36 entries) |
| `GET` | `/api/v1/digital-twin/ceragon/topology` | Export active CER-Intent / TeraFlowSDN topology in `.twin` format |
| `POST` | `/api/v1/digital-twin/ceragon/run` | Run live ns-3.45 Ceragon functional twin simulation with rain/cut/override |
| `GET` | `/api/v1/audit-log` | Event audit trail |
| `GET` | `/api/v1/health` | System health check |

### Example API calls

```bash
# Natural language intent
curl -X POST http://localhost:5000/api/v1/intent \
  -H "Content-Type: application/json" \
  -d '{"intent": "Enable 1+1 HSB protection on link-A-B", "source": "agent"}'

# Structured JSON intent
curl -X POST http://localhost:5000/api/v1/intent \
  -H "Content-Type: application/json" \
  -d '{
    "intent": {
      "intent_type": "capacity",
      "target": {"target_type": "link", "identifier": "link-D-E"},
      "parameters": {"min_throughput_gbps": 8.0, "channel_bandwidth_mhz": 112}
    }
  }'
```

---

## Simulated Topology

8 Ceragon nodes across 4 sectors, 10 bidirectional links:

```
[sector-south]  node-A (IP-50FX) ── node-B (IP-50FX)
                    │                    │
[sector-west]  node-C (IP-20C)      node-F (IP-20N)  [sector-east]
                    │                    │
[sector-north] node-D (IP-20N) ── node-E (IP-50FX) ── node-H (IP-50FX)
                              node-G (IP-20C) ──────────┘
```

---

## LLM Integration

If a Gemini API key is set, natural-language parsing uses the Gemini LLM with few-shot examples tuned for 6G/Ceragon terminology.

Without an API key, the system automatically falls back to the built-in keyword-based rule parser — all functionality still works.

```bash
# .env
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-1.5-flash  # or gemini-1.5-pro
```

---

## Simulated Features

- **SNR-driven ACM**: Modulation shifts with simulated atmospheric conditions
- **Daily utilization cycles**: Traffic load follows sinusoidal patterns  
- **Intent drift detection**: Reconciler detects when applied intent is violated
- **Closed-loop remediation**: Drift events are emitted to the dashboard
- **NETCONF XML generation**: Full RFC 6241-compliant edit-config payloads

---

## Project Structure

```
CER_Intent/
├── run.py                    # Entry point
├── requirements.txt
├── .env.example
├── cer_intent/
│   ├── intent_schema.py      # Pydantic data models
│   ├── intent_parser.py      # LLM + rule-based parser
│   ├── intent_validator.py   # Topology + hardware validation
│   ├── yang_builder.py       # NETCONF XML generator
│   ├── translators/          # 5 intent type translators
│   ├── device/               
│   │   ├── registry.py       # Network topology registry
│   │   ├── adapter.py        # Multi-backend adapter (Sim/TeraFlow/REST)
│   │   └── state_store.py    # Persistent JSON state
│   ├── assurance/
│   │   ├── telemetry_simulator.py
│   │   ├── reconciler.py     # Closed-loop drift detection
│   │   └── audit_log.py      # Append-only event log
│   └── api/
│       ├── server.py         # Flask REST + Socket.IO
│       └── digital_twin_routes.py  # NS-3 & TeraFlowSDN Digital Twin API
├── ceragon_tfs_adapter/      # TeraFlowSDN Ceragon RESTCONF/YANG Adapter (standard YANGs)
├── ns3_ceragon/              # NS-3.45 Functional Twin C++ module (contrib/ceragon)
│   ├── contrib/ceragon/      # Model, helper, 11-test suite, 6 examples, Sphinx docs
│   ├── tools/                # CER-Intent / TeraFlowSDN -> .twin topology converter
│   └── deploy_to_ns3.sh      # Automated NS-3.45 installer & builder
└── dashboard/                # Web UI (Native SVG topology + live telemetry)
```

---

## Documentation

- **Deployment**: [docs/DEPLOY.md](docs/DEPLOY.md) — the emulated demo with Docker, CER-Intent and the NS-3 twin next to your TeraFlowSDN, Helm on TeraFlowSDN's MicroK8s, sign-in, auto-approval, probes.
- **Intent manager and intent studio**: [docs/INTENT_MANAGER.md](docs/INTENT_MANAGER.md) — one intent record for words, forms, TMF921 v5, 3GPP TS 28.312 and MCP; questions, checks on the twin, alternatives, approval, schedules, objectives and reports. Studio: `http://localhost:5000/intent-studio.html`.
- **TeraFlowSDN Adapter Guide**: [Ceragon TeraFlowSDN Adapter Guide](file:///c:/CER_Intent/docs/CERAGON_TFS_ADAPTER_GUIDE.md) — Complete portfolio, YANG 1.1 schema closure, and bidirectional control/telemetry reference.
- **NS-3 Functional Twin Guide**: [Ceragon Functional Digital Twin for NS-3 (`contrib/ceragon`)](file:///c:/CER_Intent/docs/CERAGON_NS3_FUNCTIONAL_TWIN_GUIDE.md) — Architecture, ITU-R PHY/MAC/QoS/TSN mathematical models, `.twin` grammar, and validation suite.
- **NS-3 Sphinx Module Manual**: [`ns3_ceragon/contrib/ceragon/doc/ceragon.rst`](file:///c:/CER_Intent/ns3_ceragon/contrib/ceragon/doc/ceragon.rst) — Native ns-3 Sphinx documentation.
- **System Specification**: [Ceragon Intent Architect — The Cognitive Future of 6G Transport](file:///c:/CER_Intent/docs/Ceragon_Intent_Architect_System_Spec.docx) — Detailed 10-page enterprise architecture guide.
- **Technical Whitepaper**: [The Cognitive Future of 6G Transport](file:///c:/CER_Intent/docs/CER_Intent_Technical_Whitepaper.docx) — Deep dive into intent lifecycle management.
- Ceragon CeraOS NETCONF/YANG: [Ceragon Support Portal](https://www.ceragon.com)
- TeraFlow SDN: [teraflowsdn.etsi.org](https://teraflowsdn.etsi.org)
- IETF IBN: [RFC 9417 — SAIN](https://www.rfc-editor.org/rfc/rfc9417)
- ETSI ZSM: [Zero-Touch Network Management](https://www.etsi.org/technologies/zero-touch-network-service-management)
