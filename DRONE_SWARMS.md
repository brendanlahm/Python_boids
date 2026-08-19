# Drone swarms: centralized vs decentralized

Background notes on how the boids model in this repo relates to real drone swarms, and on
the engineering trade-off between centralized and decentralized coordination. Written
August 2026; the "state of the art" claims below age quickly.

## Contents

- [Feasibility of decentralized drone swarms](#feasibility-of-decentralized-drone-swarms)
- [Trade-offs](#trade-offs)
- [The hybrid middle ground](#the-hybrid-middle-ground)
- [How this repo's simulation differs from a real swarm](#how-this-repos-simulation-differs-from-a-real-swarm)

## Feasibility of decentralized drone swarms

Decentralized swarms already fly outside the lab, but the demonstrated scale and autonomy
is far narrower than the marketing suggests. The core flocking problem — stay together,
avoid collisions, move as a group using only local information — is essentially solved for
tens of drones.

- **Vásárhelyi et al. (2018, *Science Robotics*)** flew 30 autonomous quadcopters outdoors
  with no central controller, using onboard GPS and short-range radio to broadcast state to
  neighbors. The notable part was evolutionary tuning of the rule gains to cope with real
  latency, noise and inertia: naive Reynolds rules oscillate badly on real hardware.
- **Zhou et al. (2022, *Science Robotics*)** flew 10 palm-sized drones through dense bamboo
  forest on onboard vision and decentralized trajectory optimization — no GPS, no external
  motion capture, no prior map.
- **Military programs** push scale further with less public detail on how much is genuinely
  decentralized: Perdix (~103 air-launched micro-drones in a 2016 US test) and DARPA OFFSET
  (targeting a few hundred mixed air and ground assets for urban tactics).

The instructive contrast is the drone light show: 500 to 2,000+ aircraft, almost entirely
**centralized and pre-choreographed**. Trajectories are computed offline and the ground
station streams waypoints, so each drone is close to a GPS-following actuator. Large
numbers, near-zero autonomy.

### What is still hard

| Constraint | Status |
| --- | --- |
| Relative localization without GPS | The hardest practical blocker. Vision and UWB work, but are heavy, short-range or drift-prone. |
| Communication in dense swarms | Wireless is a shared medium. Naive all-to-all broadcast collapses; needs neighbor caps and gossip protocols. |
| Onboard compute and power | Real autonomy costs watts, and watts cost flight time. |
| Verification and certification | No accepted method for certifying emergent behavior. A regulatory dead end today. |
| Adversarial, GPS-denied operation | Jamming and spoofing are cheap and effective. |

**Realistic summary:** tens of drones, decentralized, in open or moderately cluttered
airspace is engineering. Hundreds, with tight task coordination and safety guarantees, is
still research.

## Trade-offs

Note that this is a spectrum rather than a binary choice; see
[the hybrid middle ground](#the-hybrid-middle-ground).

### Centralized

**Advantages**

- Global optimality: the assignment or joint trajectory problem can actually be solved
  rather than approximated.
- Predictability and testability, which is what makes certification and integration with
  managed airspace possible.
- Cheap, simple, light agents — less onboard sensing and compute per unit.
- Straightforward human oversight, with a clear accountability chain.

**Disadvantages**

- Single point of failure in the ground station and its communication link.
- Communication scales as O(n) into one hub, and joint optimization scales worse.
- Latency limits how fast any drone can react to a local event.
- The hub is the obvious target for jamming or kinetic attack.

### Decentralized

**Advantages**

- Graceful degradation: losing 30% of units leaves a smaller swarm, not a dead one.
- Scales, because each agent's cost depends on its neighborhood rather than swarm size.
- Millisecond local reactions, with no round trip to a controller.
- Keeps working when communications are degraded or GPS is denied.

**Disadvantages**

- Emergence you did not ask for — deadlock, fragmentation, oscillation, cascading
  behavior — which is hard to predict, reproduce or debug.
- No global optimum, and consensus takes time to converge.
- Every agent needs more sensing and compute, so units cost more and fly less.
- Agents hold *inconsistent* world models and therefore make conflicting decisions.
- Human control becomes command-of-intent rather than command-of-action, which is a serious
  problem for regulation and for any lethal application.

## The hybrid middle ground

Most working systems are hybrids, because the two failure modes are complementary:
centralized systems fail all at once but legibly, decentralized ones fail partially but
inscrutably. Common patterns:

- **Centralized planning, decentralized execution.** Offline global optimization plus a
  local reactive safety layer on each agent.
- **Hierarchical clustering.** Cluster heads coordinate their neighborhoods locally and
  exchange summaries globally at low bandwidth.
- **Market and auction methods.** Consensus-based bundle allocation and similar schemes
  reach near-optimal task assignment using only neighbor-to-neighbor messaging.

## How this repo's simulation differs from a real swarm

[`boids.py`](boids.py) is decentralized in its *rules* but centralized in its *execution*,
and that gap is exactly where real swarms get difficult.

- Each boid reads every other boid's exact position and velocity, with zero noise, zero
  latency and no dropped packets.
- `update()` mutates boids in place while iterating, so boids later in the list see the
  already-updated state of earlier ones. A real swarm has no such synchronous consistency:
  every agent acts on a stale, partial, disagreeing view of the world.
- `VISUAL_RANGE` is a metric radius with no cap on neighbor count, so a boid in a dense
  clump effectively talks to everyone. This is the bandwidth wall real systems hit, and why
  they use topological neighborhoods ("nearest k") instead — the same pattern as the
  starling murmuration finding cited in the [README](README.md).
- `has_room_to_land` scans every boid globally. A real drone would have to *sense* whether
  a landing spot was occupied.

Four changes would make the simulation say something about real swarm feasibility:
measurement noise, a communication range separate from `VISUAL_RANGE`, packet loss, and a
neighbor cap. The flocking gains needed afterwards are noticeably different, which is
precisely the finding of the Vásárhelyi work.
