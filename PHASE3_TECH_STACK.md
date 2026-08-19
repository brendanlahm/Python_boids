# Phase 3 (swarm) — tech stack, simulation and compute

**Status:** proposal, not settled. Written 2026-08-19 in response to the hardware
lead's project brief of 2026-07-30. Nothing here has been agreed with the rest of the team.

**Scope:** what to build the swarm software *on*. It does not attempt to answer the brief's
real question — what the swarm should *be* — which is a separate piece of work.

Where the brief says a decision is open, it is still open here. Per-instance compute figures
are estimates from typical behavior of these tools, not measurements of our workloads.

## Contents

- [The decision that gates the stack](#the-decision-that-gates-the-stack)
- [The stack](#the-stack)
- [Simulation software](#simulation-software)
- [Compute](#compute)
- [What to send the hardware side](#what-to-send-the-hardware-side)
- [Deliberately still open](#deliberately-still-open)

## The decision that gates the stack

PX4 or ArduPilot. The brief flags this as the biggest open decision and it is correct that
the two are not interchangeable in practice.

| | PX4 | ArduPilot |
| --- | --- | --- |
| Offboard / external control | Stronger. Offboard mode is a first-class concept, plus uXRCE-DDS giving native ROS 2 topics | Via MAVLink GUIDED mode and MAVROS. Works, but more of a bridge |
| Multi-vehicle SITL | Well-trodden, scripted for N instances | `sim_vehicle.py -I <n>`, very light per instance |
| Quadplane (Phase 2) | Supported as VTOL standard plane | Best in class; QuadPlane is a flagship strength |
| License | BSD — permissive if this ever goes commercial | GPLv3 — relevant to the startup context |
| Onboard scripting | — | Lua on the flight controller, genuinely useful |

**Recommendation: develop against PX4, architect so it is swappable.** The offboard control
and ROS 2 story is materially better for swarm work, and BSD is the safer license for a
startup. But every autopilot interaction goes behind a thin vehicle-abstraction layer of our
own, because ArduPilot's quadplane maturity is a real argument the hardware side may win on
Phase 2 grounds. With that abstraction, switching costs about a week. Without it, it costs a
rewrite. This is also the brief's own "target the interface, not the airframe" point.

## The stack

| Layer | Choice | Notes |
| --- | --- | --- |
| OS | Ubuntu 24.04 LTS | Non-negotiable in practice; everything downstream targets it |
| Autopilot (simulated) | PX4 SITL, N instances | Each needs its own MAVLink SYSID and UDP port set |
| Physics | Built-in SITL models for scale; Gazebo Harmonic (LTS) for worlds | Where the compute goes — see below |
| Vehicle interface | **Our own abstraction** over MAVSDK-Python | The most important architectural choice we make |
| Middleware | ROS 2 Jazzy (LTS) | One node per vehicle; namespaces from day one |
| Coordination logic | Python first — this is the actual product | C++ only where profiling proves it necessary |
| Comms modeling | A deliberate lossy-channel layer of our own | Ranked above almost everything else; see below |
| Optimization / planning | CasADi or acados for MPC, OMPL for path planning | Only once basic behaviors work |
| Learning (if pursued) | PettingZoo + RLlib, or Isaac Lab for GPU-parallel | Defer. Do not let it define the early stack |
| Operator UI | QGroundControl plus a custom swarm view | The A3 / VLOS takeover path lives here. A requirement, not a nicety |
| Orchestration | Docker Compose, then a launch system | We will be starting 20+ processes constantly |
| CI | GitLab CI running headless scenario tests | `.gitlab-ci.yml` already exists in this repo |
| Log analysis | pyulog plus Foxglove or PlotJuggler | At 20 vehicles, log tooling is not optional |

Versions move; check current upstream docs before pinning. LTS releases are the right default
for a team of this size.

### The comms layer is not optional

ROS 2's DDS provides free, reliable, low-latency, effectively unlimited-bandwidth messaging
between agents. Real radios provide none of those. Coordination built directly on raw ROS 2
topics will work beautifully in simulation and fail on contact with a shared 2.4 GHz channel —
and it will have silently answered the centralized-versus-decentralized question by accident.

So: an explicit comms layer with configurable range, packet loss, latency and bandwidth cap,
with all inter-agent messages routed through it. This is the same gap described in
[DRONE_SWARMS.md](DRONE_SWARMS.md) between the boids model in this repo and a real swarm —
`VISUAL_RANGE` with perfect global state is a fiction. Making degradable comms a first-class
concern early is what allows the architecture question to be *decided* rather than inherited.

## Simulation software

In rough order of how much weight to put on each.

1. **SITL instances with built-in physics, no Gazebo.** Cheap enough to run dozens. Around 80%
   of coordination work happens here: formation, task allocation, dropout handling, N-scaling.
   Both stacks support faster-than-real-time, which makes CI regression sweeps viable.
2. **Gazebo Harmonic** for anything needing a world — obstacles, terrain, sensors, collisions.
   Standard, well integrated with PX4, free. Will not scale past roughly a dozen vehicles at
   real-time, which is acceptable because that is the regime real flights occupy. Gazebo
   Classic is end-of-life; do not start there despite the volume of tutorials.
3. **NVIDIA Isaac Sim / Isaac Lab** only on a deliberate commitment to learning-based
   coordination or camera-based perception. Photorealistic and GPU-parallel, but a heavy
   dependency with an RTX-class GPU requirement. Pegasus Simulator bridges it to PX4.
4. **gym-pybullet-drones** for fast RL iteration on coordination policies without autopilot
   fidelity. A research tool, not a validation environment.
5. **ns-3 or OMNeT++** if comms realism becomes central. Probably overkill — our own
   lossy-channel layer should get most of the value.

**Avoid AirSim.** Microsoft archived it; the Colosseum fork exists but is not a good
foundation to build on.

### Worth considering: a cheap real testbed

**Crazyflie 2.1 with Crazyswarm2.** Palm-sized quadcopters with ROS 2 support, built for
exactly this, where a 5-10 unit indoor swarm costs a fraction of one quadplane. That would
give real multi-vehicle flight — real radio contention, real dropouts, real clock skew — while
the airframes are still on paper. Different airframe, but the coordination layer is the
platform-agnostic part, which is the brief's own argument.

## Compute

Per-vehicle cost estimates:

| Configuration | Per vehicle | Practical ceiling |
| --- | --- | --- |
| SITL headless, built-in physics | ~0.3 core, ~250 MB | 30-50 vehicles on 16 cores |
| SITL + Gazebo, no cameras | ~0.5 core plus shared server | 10-15 at real-time |
| SITL + Gazebo + cameras | ~1 core plus GPU | 4-8, GPU-bound |
| Isaac Sim | GPU-bound | Needs RTX 24 GB or more |

**Tier 0 — now, on my own laptop.** 4-8 cores and 16 GB runs 3-5 headless instances. The first
month of work fits here, so this is not blocked on the hardware side.

**Tier 1 — the actual ask.** 16 cores / 32 threads (Ryzen 9 or Threadripper class), 64 GB RAM,
1 TB NVMe, mid-range GPU (RTX 4070/4080-class, 12-16 GB) for Gazebo rendering and early
learning work. Runs 30-40 headless vehicles, or 10-15 with full physics, plus tooling. A normal
desktop workstation, not exotic hardware.

**Tier 2 — only on a committed direction.** 24-32 cores, 128 GB RAM, 24 GB+ GPU (RTX 4090/5090
or A6000 class). A large cost step; it should be funded against a decided approach to
learning-based coordination, not a maybe.

**Form factor: a machine, not a container.** The work needs real cores, full control of UDP
port ranges for N MAVLink instances, root for Docker, and preferably a GPU. Shared container
infrastructure fights all four. Add a small cloud budget for bursts — CI runs, parameter
sweeps, RL training — where spot instances beat owning idle silicon. Local for iteration, cloud
for volume.

## What to send the hardware side

The brief notes that hardware asks are nearly free now and expensive once flying, so these are
worth raising before the airframes firm up.

**Compute:** Tier 1 above — 16 cores, 64 GB RAM, 1 TB NVMe, mid-range GPU, as a machine with
root access, plus a small cloud budget. Tier 0 covers the first month, so this is not urgent
this week.

**Relative positioning accuracy.** Standard GNSS is roughly ±1.5-3 m absolute. Formation flying
at those spacings is unsafe on GNSS alone. If tight formation features in the concept, it needs
**RTK** (centimetre-level, requiring a base station and a correction link; ArduPilot supports
moving-baseline) or **UWB**. That is a hardware and budget decision, not a software one.

**The swarm radio link.** Inter-aircraft comms is a distinct requirement from both the pilot's
control link and the video feed. Whether it is WiFi mesh, ESP-NOW, LoRa or multi-node SiK
telemetry sets the available bandwidth and range, which in turn bounds how much coordination
can be decentralized at all. This is the hardware decision most tightly coupled to the software
architecture, and it is currently unowned.

**On aircraft count.** It is undecided, and it changes the design. Three or four aircraft do not
need decentralized coordination: a ground station can plan optimally for four vehicles and will
do it better. Decentralization earns its cost at scale, under comms denial, or when dropout
tolerance is the point. Whichever we choose should be chosen for a stated reason — "we built it
decentralized because swarms are decentralized" will not survive being asked why.

## Deliberately still open

- **PX4 versus ArduPilot.** Recommendation above, decision not made. The abstraction layer is
  what keeps it deferrable.
- **Centralized versus decentralized coordination.** Should follow from the radio link and the
  aircraft count, not precede them.
- **Aircraft count.** The brief says not fifty and probably not ten.
- **What the swarm actually does.** The brief's real question, and out of scope for this file.
