# Nunavut Timing Synchronization Simulator - Technical Overview

## Executive Summary

The Nunavut Timing Synchronization Simulator is a **discrete-event simulation system** that models precise timing distribution across geographically dispersed sites in the Canadian Arctic. It combines realistic physical models of oscillators, communication links, and synchronization protocols with comprehensive failure scenario modeling to evaluate timing infrastructure resilience under various conditions.

The simulation answers critical questions about timing accuracy, infrastructure resilience, and strategy effectiveness in remote environments with challenging conditions: extreme temperatures, satellite-dependent communications, and frequent environmental disruptions.

---

## 1. Simulation Architecture

### 1.1 Time-Stepped Discrete Event Simulation

The simulation operates as a **fixed time-step discrete event simulator** with the following characteristics:

**Core Loop (src/simulation/engine.py):**
```
For each timestep (default 10 seconds):
  1. Generate probabilistic events (outages, failures, disasters)
  2. Process event start/end actions
  3. Update all site states (oscillators, clocks, synchronization)
  4. Update all communication links (delays, availability, degradation)
  5. Collect metrics and performance data
  6. Store complete state snapshot
  7. Advance simulation time
```

**Key Parameters:**
- **Time step**: 10 seconds (configurable)
- **Simulation duration**: 48-96+ hours (configurable)
- **Time multiplier**: 1x-1000x for accelerated simulation
- **State snapshots**: Complete system state captured every timestep

**State Management:**
Each timestep produces a comprehensive state snapshot containing:
- Current simulation time (seconds and hours)
- Per-site status: time error, GNSS lock, power, temperature, equipment state
- Per-link status: availability, RTT, jitter, asymmetry, degradation
- Active events and disasters
- Active storms and environmental conditions

This architecture enables:
- **Time-series analysis** of timing performance
- **Event correlation** with timing degradation
- **Strategy comparison** across identical event sequences
- **Video export** by rendering state history

---

## 2. Physical Models

### 2.1 Oscillator Physics (src/models/oscillator.py)

The simulation implements **four distinct oscillator types** with different stability characteristics and use cases.

#### GNSS-Disciplined Oscillator (GNSS-DO)

**Characteristics:**
- Locked stability: <1 μs/day when receiving GNSS signals
- Holdover performance:
  - 1 hour: 1 μs drift
  - 1 day: 10 μs drift
  - 1 week: 100 μs drift
- Temperature coefficient: 1×10⁻⁹ (very stable)

**Physical Behavior:**
- When locked to GNSS: Continuously disciplines internal oscillator to minimize drift
- During GNSS outage: Enters holdover mode with logarithmic drift curve
- Correction noise: ~50 ns measurement uncertainty
- Lock acquisition: Immediate when GNSS becomes available

**Use Cases:**
- Hub sites (Iqaluit)
- Community timing references (Rankin Inlet, Cambridge Bay)
- Critical infrastructure requiring UTC traceability

#### Oven-Controlled Crystal Oscillator (OCXO)

**Characteristics:**
- Holdover performance:
  - 1 hour: 5 μs drift
  - 1 day: 50 μs drift
  - 1 week: 500 μs drift
- Temperature coefficient: 1×10⁻⁸ (oven-stabilized)

**Physical Behavior:**
- No GNSS discipline capability (free-running or network-synced)
- Temperature-controlled environment maintains stability
- Better than TCXO but worse than GNSS-disciplined
- Suitable for PTP grandmaster role when coupled with GNSS receiver

**Use Cases:**
- Infrastructure sites (radar stations, airports)
- PTP grandmasters in communities
- Sites requiring good holdover without constant GNSS

#### Temperature-Compensated Crystal Oscillator (TCXO)

**Characteristics:**
- Drift: ~1 ms/day (42 μs/hour)
- Holdover performance:
  - 1 hour: 42 μs drift
  - 1 day: 1 ms drift
  - 1 week: 7 ms drift
- Temperature coefficient: 1×10⁻⁷ (compensated)

**Physical Behavior:**
- Temperature compensation reduces but doesn't eliminate thermal drift
- Moderate cost and power consumption
- Acceptable for less critical timing applications

**Use Cases:**
- Remote buoys and sensors
- Mobile equipment
- Cost-sensitive deployments

#### Basic Crystal Oscillator

**Characteristics:**
- Drift: 10-100 ms/day (typical 50 ms/day = 2.1 ms/hour)
- Holdover performance:
  - 1 hour: 2.1 ms drift
  - 1 day: 50 ms drift
  - 1 week: 350 ms drift
- Temperature coefficient: 1×10⁻⁶ (highly temperature sensitive)

**Physical Behavior:**
- Significant drift even at constant temperature
- Extreme sensitivity to temperature changes
- Requires frequent synchronization to maintain accuracy

**Use Cases:**
- Utility sites (power plants) with relaxed timing requirements
- Sites with reliable network sync
- Legacy equipment

### 2.2 Drift Modeling

The simulation implements **realistic drift behavior** using logarithmic interpolation between holdover points:

**Drift Calculation:**
```
For time t since last discipline:
  - If t < 1 hour: Interpolate between 0 and holdover_1hr
  - If 1hr < t < 1day: Log interpolate between holdover_1hr and holdover_1day
  - If 1day < t < 1week: Log interpolate between holdover_1day and holdover_1week
  - If t > 1week: Linear extrapolation from 1week point
```

**Temperature Effects:**
- Optimal temperature: -20°C (Arctic climate baseline)
- Temperature drift: (T - T_optimal) × temp_coefficient × time
- Nunavut temperature range: -55°C to +30°C
- Temperature clamping to realistic bounds

**Noise and Variation:**
- Small Gaussian noise added each timestep for realism
- Quality factor: Individual oscillators vary ±30% from nominal specs
- Random seed control for reproducible simulations

**Mode Multipliers:**
- Education mode: 5× worse drift (more visible)
- War mode: 10× worse drift (stress testing)

---

### 2.3 Communication Link Models (src/models/link.py)

The simulation models **four communication link types** with realistic telecom parameters.

#### Link Type Specifications

| Parameter | GEO Satellite | LEO Satellite | Microwave | Fiber |
|-----------|---------------|---------------|-----------|-------|
| **Base RTT** | 550 ms | 35 ms | 7 ms | 10 ms |
| **Jitter (σ)** | 20 ms | 10 ms | 1 ms | 0.5 ms |
| **Asymmetry** | ±50 ms | ±10 ms | ±0.5 ms | ±0.1 ms |
| **Base Availability** | 98% | 95% | 99% | 99.9% |

**Physical Basis:**
- **GEO RTT**: 2 × (36,000 km / speed_of_light) ≈ 240 ms + processing ≈ 550 ms total
- **LEO RTT**: 2 × (1,200 km / speed_of_light) ≈ 8 ms + handoff/processing ≈ 35 ms
- **Microwave**: Line-of-sight terrestrial, minimal processing
- **Fiber**: Speed of light in glass (~200,000 km/s), straight-line distance

#### Link State Machine

**States:**
- **UP**: Fully operational, normal RTT and jitter
- **DOWN**: No connectivity, cannot pass traffic
- **DEGRADED**: Operational but with increased delays (1.5× normal)

**Failure Tracking:**
The simulation uses a **multi-cause failure model**:
- Links track multiple simultaneous failure reasons (set data structure)
- Failure causes: link_failure_event, power_outage_site1_source, power_outage_site2_dest, comms_jamming, etc.
- Link returns to UP only when ALL failure reasons are cleared
- This accurately models cascading failures (e.g., power outage + link failure)

#### Dynamic Delay Modeling

**Jitter Implementation:**
```python
jitter = np.random.normal(0, jitter_std)
current_rtt = base_rtt + jitter
```

**Asymmetry Modeling:**
```python
asymmetry = np.random.uniform(-asymmetry_range, +asymmetry_range)
uplink_delay = rtt/2 + asymmetry/2
downlink_delay = rtt/2 - asymmetry/2
```

**Weather Degradation:**
- Storm active: 2× jitter, 1.5× delays
- Affects GEO and LEO satellite links primarily
- Microwave links slightly affected (rain fade)
- Fiber links minimally affected

**Timing Uncertainty:**
```
timing_uncertainty = sqrt(jitter² + asymmetry²)
```
Used by synchronization protocols to estimate achievable accuracy.

---

### 2.4 Clock Synchronization Protocols (src/models/clock.py)

The simulation implements **three synchronization protocols** with realistic accuracy models.

#### GNSS Synchronization

**Principle:**
Direct UTC reference from GNSS satellites (GPS, GLONASS, Galileo, BeiDou).

**Accuracy Model:**
- Locked accuracy: <100 ns (assumes good receiver and antenna)
- Measurement noise: ~50 ns Gaussian
- Correction applied: error × 0.8 (damped correction)
- Time to lock: Immediate (simplified, no acquisition delay)

**Implementation:**
```python
if gnss_available:
    current_error = oscillator.get_time_error()
    noise = random.normal(0, 50e-3)  # 50 ns
    correction = -(current_error + noise) * 0.8
    oscillator.apply_correction(correction)
```

**Limitations:**
- Requires clear sky view
- Vulnerable to jamming and atmospheric effects
- ~10 satellites needed for full accuracy (not modeled individually)

#### Precision Time Protocol (PTP)

**Principle:**
Hardware-timestamped packet exchange for microsecond-level sync over networks.

**Accuracy Model:**

**For local networks (RTT < 20 ms):**
- Assumes hardware timestamping (NIC-level)
- Achievable accuracy: ~100 ns
- Jitter: Minimal on local links

**For WAN links:**
- Limited by link uncertainty: sqrt(jitter² + asymmetry²)
- Asymmetry is the dominant error source
- Example: GEO satellite asymmetry ±50 ms → ±50 ms PTP error

**Implementation:**
```python
# Measure delay to reference clock
link_uncertainty = link.get_timing_uncertainty()

# Asymmetry error (PTP assumes symmetric delay)
asymmetry_error = link.get_asymmetry()

# Estimated offset (with asymmetry error)
estimated_offset = reference_error - local_error + asymmetry_error

# Apply damped correction
correction = -estimated_offset * 0.8
```

**Key Insight:**
PTP over satellite links is fundamentally limited by delay asymmetry. A GEO satellite with ±50 ms asymmetry cannot provide better than ±50 ms timing accuracy via PTP, regardless of packet exchange sophistication.

#### Network Time Protocol (NTP)

**Principle:**
Software-timestamped packet exchange for millisecond-level sync.

**Accuracy Model:**
- Software timestamping overhead: ~1 ms ± 500 μs
- Measurement noise: 50% of link uncertainty
- Less accurate than PTP due to software processing delays
- Longer sync interval: 10 seconds (vs. 1 second for PTP)

**Implementation:**
```python
# Software timestamping adds overhead
sw_overhead = random.normal(1000, 500)  # 1 ms ± 500 μs

# Measurement noise is larger than PTP
measurement_noise = link.get_timing_uncertainty() * 0.5

# Conservative correction gain
correction = -estimated_offset * 0.5
```

**Use Cases:**
- Less critical timing applications
- Compatibility with standard IT equipment
- Cost-effective solution for moderate accuracy needs

---

### 2.5 Site Modeling (src/models/site.py)

Each site represents a **physical location with timing equipment** and network connectivity.

#### Site Components

**Core Elements:**
- **Oscillator**: One of four types (GNSS-DO, OCXO, TCXO, Crystal)
- **Clock**: Synchronization logic (GNSS/PTP/NTP)
- **Links**: Dictionary of communication links to other sites
- **Environment**: Temperature (affects oscillator)
- **Status**: Power, equipment health, GNSS availability

**Site Types in Configuration:**
1. **Hub (Iqaluit)**: GNSS-DO, multiple link types, PTP grandmaster, fiber + satellite + microwave
2. **Community (Rankin Inlet, Cambridge Bay)**: GNSS-DO + OCXO, PTP grandmaster, GEO + LEO links
3. **Marine (Coastal Buoy)**: TCXO, LEO satellite only, PTP client
4. **Infrastructure (Radar Station)**: OCXO, multiple links, dual-use facility
5. **Infrastructure (Airport)**: OCXO, local PTP client, community network
6. **Utility (Power Plant)**: Crystal oscillator, local PTP client, relaxed requirements

#### Update Logic

**Per-timestep update (dt = 10 seconds):**

```python
def update(dt):
    # 1. Check power status
    if not power_available:
        # No power → only oscillator drift, no sync
        oscillator.update(dt, gnss_available=False, temperature)
        return

    # 2. Determine effective GNSS availability
    effective_gnss = gnss_available and power_available and equipment_functional

    # 3. Apply equipment degradation (if present)
    if equipment_degradation_factor > 1.0:
        # Temporarily worsen oscillator quality
        oscillator.quality_factor *= equipment_degradation_factor

    # 4. Update clock (which updates oscillator and applies sync)
    clock.update(dt, effective_gnss, temperature)

    # 5. Restore oscillator quality
    if equipment_degradation_factor > 1.0:
        oscillator.quality_factor = original_quality

    # 6. Update connected links
    for link in links:
        weather_factor = 1.5 if temperature extreme else 1.0
        link.update(dt, weather_factor)
```

#### Grandmaster Concept

**Hierarchical Timing:**
- Sites marked `is_grandmaster: true` serve as timing references for their region
- Grandmasters typically use GNSS as primary reference
- Non-grandmaster sites can sync via PTP/NTP to grandmasters
- Enables community-based timing hierarchies (e.g., Rankin Inlet serves local infrastructure)

**Benefits:**
- Reduces GNSS dependency for local sites
- Better performance on low-latency local links
- Resilience: Local sites maintain sync even if own GNSS is unavailable

---

## 3. Event Generation and Failure Modeling

### 3.1 Event System Architecture (src/simulation/events.py)

The simulation uses a **probabilistic event generation system** to model realistic failure patterns.

#### Event Types

**Basic Events:**
- **GNSS outages**: Per-site GNSS signal loss (storms, scintillation, jamming)
- **Link failures**: Per-link communication loss (equipment, weather, interference)
- **Temperature changes**: Cold snaps and warm spells affecting oscillator performance
- **Weather storms**: Global satellite link degradation

**Disaster Events:**
- Complex multi-system failures (power, equipment, cascading)
- Defined in disaster catalog (15 types)
- Can affect single or multiple sites/links simultaneously

#### Event Lifecycle

**Start Event:**
```python
# Check probability for this timestep
prob = probability_per_hour * (dt / 3600.0)
if random() < prob:
    # Generate event
    duration = random.exponential(mean_duration)
    end_time = current_time + duration

    # Create START event
    event = Event(
        time=current_time,
        type=GNSS_OUTAGE_START,
        target=site_name,
        data={'duration': duration}
    )

    # Track active event
    active_events[(GNSS_OUTAGE_START, site_name)] = end_time
```

**End Event:**
```python
# Check if event should end
if current_time >= end_time:
    # Create END event
    event = Event(
        time=current_time,
        type=GNSS_OUTAGE_END,
        target=site_name
    )

    # Remove from active tracking
    del active_events[(GNSS_OUTAGE_START, site_name)]
```

**Key Design:**
- No overlapping events of same type on same target
- Automatic end event generation
- Event data preserved for end events (critical for disaster restoration)

#### Probabilistic Parameters

**GNSS Outages:**
| Mode | Probability/hour | Mean Duration | Expected Events/48h/site |
|------|------------------|---------------|--------------------------|
| Production | 10% | 15 min | ~5 |
| Education | 20% | 30 min | ~10 |
| War | 75% | 20 min | ~36 |

**Link Failures:**
| Mode | Probability/hour | Mean Duration | Expected Events/48h/link |
|------|------------------|---------------|--------------------------|
| Production | 5% | 30 min | ~2 |
| Education | 15% | 45 min | ~7 |
| War | 25% | 30 min | ~12 |

**Temperature Variations:**
| Mode | Cold/Warm Probability/hour | Temperature Change |
|------|----------------------------|-------------------|
| Production | 5%/2% | -5 to -15°C / +5 to +15°C |
| Education | 15%/8% | -5 to -15°C / +5 to +15°C |
| War | 20%/10% | -5 to -15°C / +5 to +15°C |

**Weather Storms:**
| Mode | Probability/hour | Duration | Affects |
|------|------------------|----------|---------|
| Production | 3% | 4 hours | All satellite links |
| Education | 8% | 8 hours | All satellite links |
| War | 10% | 6 hours | All satellite links |

---

### 3.2 Disaster Catalog (src/simulation/disaster_catalog.py)

The simulation includes **15 distinct disaster types** spanning multiple failure categories.

#### Space Weather

**Solar Storm:**
- **Description**: Geomagnetic storm (G3-G5) causes GNSS signal degradation
- **Effects**: All sites lose GNSS lock simultaneously
- **Duration**: 12 hours (mean)
- **Probability**: Production 5%/day, Education 15%/day, War 40%/day
- **Severity**: Severe
- **Why it matters**: Entire network must rely on oscillator holdover

**Ionospheric Scintillation:**
- **Description**: High-latitude ionospheric turbulence causes GPS signal fading
- **Effects**: GNSS signal quality degradation, intermittent lock loss
- **Duration**: 4 hours (mean)
- **Probability**: Production 20%/day, Education 60%/day, War 160%/day
- **Severity**: Moderate
- **Common in Arctic**: High occurrence rate even in production mode

#### Infrastructure Failures

**Power Outage:**
- **Description**: Total power loss at site
- **Effects**:
  - Site goes offline (power_available = false)
  - GNSS receiver unpowered
  - All links from this site go DOWN (both ends must have power)
  - Oscillator drifts without correction
- **Duration**: Production 6h, Education 8h, War 4h
- **Probability**: Production 10%/day, Education 25%/day, War 40%/day
- **Severity**: Critical
- **Cascading impact**: Affects all connected systems

**Generator Failure:**
- **Description**: Backup generator fails to start or runs out of fuel
- **Effects**: Same as power outage but extended duration
- **Duration**: Production 24h, Education 30h, War 18h
- **Probability**: Production 5%/day, Education 15%/day, War 25%/day
- **Severity**: Severe
- **Why it matters**: Tests resilience of backup systems

**Equipment Failure:**
- **Description**: Oscillator or clock circuit malfunction
- **Effects**: Equipment degradation factor 2-5× worse drift
- **Duration**: Production 48h, Education 60h, War 24h (expedited repairs in stress scenarios)
- **Probability**: Production 2%/day, Education 8%/day, War 35%/day
- **Severity**: Moderate
- **Why it matters**: Tests graceful degradation and monitoring

**Primary Site Down:**
- **Description**: PTP grandmaster site experiences total failure
- **Effects**:
  - Grandmaster site loses power and GNSS
  - Dependent sites must failover to GNSS or alternate reference
- **Duration**: 12 hours (mean)
- **Probability**: Production 5%/day, Education 15%/day, War 35%/day
- **Severity**: Critical
- **Why it matters**: Tests failover and redundancy strategies

#### Communication Failures

**Satellite Outage:**
- **Description**: GEO or LEO satellite failure or scheduled maintenance
- **Effects**: 1-2 specific links go DOWN
- **Duration**: 8 hours (mean)
- **Probability**: Production 10%/day, Education 30%/day, War 80%/day
- **Severity**: Moderate

**Microwave Ice Buildup:**
- **Description**: Ice accumulation on microwave antennas (common in Arctic)
- **Effects**: Gradual signal degradation on microwave links
- **Duration**: 12 hours (until cleared)
- **Probability**: Production 30%/day, Education 90%/day, War 240%/day
- **Severity**: Minor
- **Arctic-specific**: Frequent occurrence

**Fiber Cut:**
- **Description**: Underground fiber cable damaged (construction, permafrost shift)
- **Effects**: Fiber link DOWN
- **Duration**: 72 hours (locate and repair)
- **Probability**: Production 1%/day, Education 3%/day, War 8%/day
- **Severity**: Severe
- **Why it matters**: Long repair time tests holdover capability

**Network Partition:**
- **Description**: Multiple simultaneous link failures segment network
- **Effects**: Multiple links DOWN, sites isolated into groups
- **Duration**: 16 hours (mean)
- **Probability**: Production 3%/day, Education 9%/day, War 24%/day
- **Severity**: Critical

#### Environmental Disasters

**Blizzard:**
- **Description**: Severe snowstorm affects multiple systems simultaneously
- **Effects**:
  - GNSS signal degradation (heavy snow attenuates L-band signals)
  - Satellite and microwave link degradation
  - Temperature drop (extreme cold)
  - Affects ALL sites in region
- **Duration**: 18 hours (mean)
- **Probability**: Production 15%/day, Education 45%/day, War 120%/day
- **Severity**: Severe
- **Multi-system impact**: Cascading effects on timing, communications, environment

**Extreme Cold:**
- **Description**: Temperature drops to -45°C to -55°C (near Nunavut record minimums)
- **Effects**:
  - Oscillator performance degradation (increased drift)
  - Equipment stress
  - Temperature set to -45°C to -55°C range
- **Duration**: 24 hours (mean)
- **Probability**: Production 10%/day, Education 30%/day, War 80%/day
- **Severity**: Moderate
- **Arctic-specific**: Tests equipment cold tolerance

**Equipment Overheat:**
- **Description**: Unusually warm weather (rare but possible in Arctic summer)
- **Effects**:
  - Oscillator performance degradation
  - Electronics thermal stress
  - Temperature set to high range
- **Duration**: 8 hours (mean)
- **Probability**: Production 5%/day, Education 15%/day, War 40%/day
- **Severity**: Minor

#### Adversarial Scenarios (Jamming)

**GPS Jamming:**
- **Description**: Deliberate RF interference targeting GNSS L1/L2 frequencies
- **Effects**: 3 sites lose GNSS simultaneously (multi-target attack)
- **Duration**: Production 2h, Education 4h, War 1h
- **Probability**: Production 2%/day, Education 30%/day, War 150%/day (1.5 events/day)
- **Severity**: Severe
- **Configurable targets**: Number of affected sites configurable in parameters.yaml
- **Why it matters**: Tests resilience to coordinated attacks

**Communications Jamming:**
- **Description**: Broadband RF jamming targeting satellite and microwave frequencies
- **Effects**: 2 communication links fail simultaneously (multi-target attack)
- **Duration**: Production 1.5h, Education 3h, War 0.75h
- **Probability**: Production 2%/day, Education 30%/day, War 120%/day (1.2 events/day)
- **Severity**: Severe
- **Configurable targets**: Number of affected links configurable in parameters.yaml
- **Why it matters**: Tests communication resilience under interference

#### Disaster Implementation Details

**Multi-Target Capability:**
```python
# GPS Jamming affects multiple sites
if disaster_type == GPS_JAMMING:
    num_sites = config.get('gps_jamming_sites_affected', 3)
    affected_sites = random.choice(site_names, num_sites, replace=False)

    for site in affected_sites:
        site.set_gnss_availability(False)
```

**Cascading Effects:**
```python
# Power outage affects GNSS, links, and equipment
if affects_power:
    site.set_power_status(False)  # Also sets gnss_available = False

    # All links from this site also go down
    for link in site.links:
        link.add_failure_reason(f'power_outage_{site.name}')
```

**Duration Variation:**
- Base duration from disaster definition or configuration
- Random variation: ±30% (0.7× to 1.3× base duration)
- Example: 12-hour disaster → actual 8.4h to 15.6h

**Event Data Preservation:**
Critical bug fix: Disaster end events must carry event data to properly restore sites.
```python
# Store event data when disaster starts
active_disaster_data[event_key] = {
    'targets': affected_sites,
    'affects_gnss': True,
    'affects_power': True,
    ...
}

# Pass data to end event
end_event = Event(
    type=DISASTER_EVENT_END,
    target=event_key,
    data=active_disaster_data[event_key]  # Critical for restoration
)
```

---

## 4. Timing Synchronization Strategies

The simulation implements **four distinct strategies** with different accuracy, resilience, and dependency profiles.

### 4.1 Strategy: GNSS-Only

**Architecture:**
```
Site1 ←→ GNSS Satellites
Site2 ←→ GNSS Satellites
Site3 ←→ GNSS Satellites
...
```

**Implementation:**
- Every site independently locks to GNSS
- No inter-site network synchronization
- Each site runs in GNSS discipline mode

**Performance:**
- **Best case**: <1 μs accuracy (GNSS locked)
- **GNSS outage**: Drift depends on oscillator quality
  - GNSS-DO: 1 μs/hour, 10 μs/day
  - OCXO: 5 μs/hour, 50 μs/day
  - TCXO: 42 μs/hour, 1 ms/day
  - Crystal: 2.1 ms/hour, 50 ms/day

**Advantages:**
- Highest accuracy when GNSS available
- Simple architecture
- UTC-traceable (GNSS provides UTC)
- No network dependencies

**Disadvantages:**
- Vulnerable to GNSS outages
- No resilience for sites with poor GNSS visibility
- All sites fail together during solar storms
- Arctic scintillation affects all sites simultaneously

**Use Cases:**
- Sites with good GNSS visibility
- High-value sites justifying GNSS-disciplined oscillators
- Applications requiring UTC traceability

---

### 4.2 Strategy: GNSS + PTP

**Architecture:**
```
Grandmaster (Iqaluit)     ←→ GNSS
   ├─ PTP ─→ Site1 (local infrastructure)
   ├─ PTP ─→ Site2 (local infrastructure)
   └─ PTP ─→ Site3 (local infrastructure)

Grandmaster (Rankin Inlet) ←→ GNSS
   ├─ PTP ─→ Site4 (local infrastructure)
   └─ PTP ─→ Site5 (local infrastructure)
```

**Implementation:**
- Grandmaster sites use GNSS as primary reference
- Local infrastructure sites use PTP to sync from grandmaster
- Community-based hierarchical architecture

**Performance:**
- **Grandmasters**: <1 μs (GNSS locked)
- **PTP clients on low-latency links** (microwave, fiber): <1 μs
- **PTP clients on satellite links**: Limited by asymmetry
  - GEO: ±50 ms error
  - LEO: ±10 ms error

**Advantages:**
- Reduces GNSS dependency for local sites (only grandmasters need GNSS)
- Excellent accuracy on low-latency local links
- Local sites maintain sync even if own GNSS unavailable
- Supports community timing hierarchy

**Disadvantages:**
- Grandmaster becomes single point of failure for local sites
- Satellite PTP accuracy limited by asymmetry
- Requires PTP-capable equipment
- Client sites vulnerable to link failures

**Use Cases:**
- Community networks with central hub
- Local infrastructure (airports, power plants) near community
- Reducing GNSS dependency for non-critical sites

---

### 4.3 Strategy: NTP over Satellite

**Architecture:**
```
Grandmaster (Iqaluit)     ←→ GNSS
   ├─ NTP/GEO ─→ Site1
   ├─ NTP/LEO ─→ Site2
   └─ NTP/LEO ─→ Site3
```

**Implementation:**
- Grandmasters use GNSS
- Remote sites use NTP over satellite links
- Standard NTP protocol (software timestamping)

**Performance:**
- **Grandmasters**: <1 μs (GNSS locked)
- **NTP clients**:
  - Over GEO: 10-100 ms (high latency + asymmetry + software overhead)
  - Over LEO: 5-50 ms
  - Over terrestrial: 1-10 ms

**Advantages:**
- Works with standard IT equipment (no PTP hardware required)
- Widely supported protocol
- Cost-effective for moderate accuracy needs
- Better than free-running oscillators

**Disadvantages:**
- Poor accuracy over satellite links (ms-level at best)
- Software timestamping overhead
- Not suitable for precision timing applications
- Variable performance based on network load

**Use Cases:**
- IT infrastructure requiring time synchronization
- Sites with relaxed timing requirements
- Legacy equipment without PTP support
- Cost-sensitive deployments

---

### 4.4 Strategy: Hybrid

**Architecture:**
```
Site1 ←→ GNSS + Network backup
Site2 ←→ GNSS + Network backup
Site3 ←→ GNSS + Network backup
```

**Current Implementation:**
- All sites use GNSS as primary reference
- Network synchronization for sanity checking (future extension point)

**Intended Design:**
- Primary: GNSS discipline
- Secondary: Network sync for cross-checking
- Conflict resolution: Favor GNSS if both available
- Automatic failover if GNSS unhealthy

**Performance:**
- Best of both worlds (in theory)
- GNSS accuracy with network resilience
- Detects GNSS spoofing or oscillator failures

**Advantages:**
- Highest resilience (multiple timing sources)
- Spoofing detection capability
- Oscillator health monitoring via cross-check
- Graceful degradation

**Disadvantages:**
- More complex implementation
- Requires multiple timing sources
- Higher cost (GNSS + network + algorithms)
- Currently simplified in simulation

**Use Cases:**
- Critical infrastructure requiring maximum resilience
- High-security environments (spoofing concerns)
- Sites with both GNSS and reliable network access

---

## 5. Metrics and Analysis

### 5.1 Performance Metrics (src/analysis/metrics.py)

The simulation collects comprehensive **timing performance metrics** for detailed analysis.

#### Per-Site Metrics

**Time in Specification:**
- **In spec** (<1 ms): Percentage of simulation time
- **Moderate** (1-10 ms): Percentage of simulation time
- **Poor** (>10 ms): Percentage of simulation time
- Histogram of time error distribution

**Time Error Statistics:**
- Max time error (worst case)
- Mean time error (average performance)
- 95th percentile time error
- Standard deviation

**Availability Metrics:**
- GNSS availability: Percentage of time
- Power uptime: Percentage of time
- Total outage count
- Longest continuous outage duration
- Mean time between failures (MTBF)
- Mean time to recovery (MTTR)

**Event Correlation:**
- Time error during GNSS outages
- Time error during link failures
- Time error during disasters
- Recovery time after events

#### Network Metrics

**Per-Link Performance:**
- Uptime percentage
- Downtime percentage
- Average RTT when available
- Failure count
- Mean downtime duration

**Overall Network Health:**
- Total link availability (across all links)
- Network partition events
- Cascading failure incidents

#### Strategy Comparison Metrics

**Comparative Performance:**
- Mean time error by strategy
- Sites in spec by strategy
- Resilience to GNSS outages by strategy
- Resilience to link failures by strategy

**Cost-Benefit Analysis:**
- Accuracy vs. equipment cost
- Resilience vs. complexity
- Performance under specific scenarios

---

### 5.2 Intelligent Recommendations

The simulation generates **actionable recommendations** based on observed patterns:

**Poor GNSS Availability (<90%):**
```
"GNSS availability at Site X is only 75%. Consider:
 - Upgrading to better GNSS receiver with anti-jamming
 - Improving antenna placement for better sky visibility
 - Adding backup timing via network synchronization"
```

**Extended Outages:**
```
"Site X experienced 8 hours without synchronization. Consider:
 - Upgrading to better oscillator (OCXO or GNSS-disciplined)
 - Adding redundant timing sources
 - Implementing monitoring and alerting"
```

**Equipment Degradation:**
```
"Site X shows equipment degradation. Recommend:
 - Oscillator calibration or replacement
 - Environmental controls (temperature, vibration)
 - Preventive maintenance schedule"
```

**Power Reliability Issues:**
```
"Site X lost power 3 times for total of 18 hours. Consider:
 - UPS or battery backup system
 - Dual power feeds
 - Generator capacity upgrade"
```

**Poor Link Reliability:**
```
"Link Site1-Site2 was down 40% of the time. Consider:
 - Redundant communication links
 - Link diversity (different paths/technologies)
 - Upgrading to more reliable link type (LEO → fiber)"
```

**Strategy Performance:**
```
"GNSS-only strategy achieved only 60% in-spec time. Consider:
 - Hybrid strategy for better resilience
 - GNSS+PTP for local infrastructure
 - Upgrading oscillators at critical sites"
```

---

### 5.3 Summary Report Generation

**Comprehensive Report Sections:**

1. **Executive Summary**
   - Overall success rate
   - Total events encountered
   - Best/worst performing sites
   - Strategy effectiveness

2. **Timing Performance**
   - Per-site time error statistics
   - Color-coded performance table
   - Time-in-spec percentages
   - Error distribution histograms

3. **Availability Analysis**
   - GNSS availability by site
   - Link availability by link
   - Outage frequency and duration
   - MTBF/MTTR statistics

4. **Event Log**
   - Chronological event timeline
   - Event impact analysis
   - Cascading failure detection
   - Recovery time analysis

5. **Recommendations**
   - Prioritized action items
   - Cost-benefit considerations
   - Risk mitigation strategies
   - Infrastructure improvements

6. **Comparative Analysis** (if multiple strategies run)
   - Side-by-side performance comparison
   - Best strategy for each scenario
   - Trade-off analysis

**Report Formats:**
- Plain text for CLI output
- Markdown for documentation
- JSON for programmatic analysis
- HTML for interactive viewing (future)

---

## 6. Operational Modes

The simulation supports **three operational modes** with different parameter sets.

### 6.1 Production Mode (Default)

**Purpose**: Realistic modeling of expected operational conditions

**Parameters:**
- **GNSS outages**: 10%/hour (~5 per 48h per site)
- **Link failures**: 5%/hour (~2 per 48h per link)
- **Disasters**: Low probability (2-10% per day depending on type)
- **Oscillator drift**: Nominal specifications
- **Total events** (48h): ~50 (35 GNSS, 12 link, ~3 disasters)

**Use Cases:**
- Realistic performance assessment
- Infrastructure planning
- Budget estimates for reliability
- Operational planning

### 6.2 Education Mode

**Purpose**: Make timing failures more visible for demonstrations and training

**Multipliers:**
- **Event frequency**: 2-5× higher
- **Oscillator drift**: 5× worse
- **Disaster probability**: 3× higher
- **Event durations**: Slightly longer for visibility

**Parameters:**
- **GNSS outages**: 20%/hour (~10 per 48h per site)
- **Link failures**: 15%/hour (~7 per 48h per link)
- **Disasters**: Higher probability (8-30% per day)
- **Total events** (48h): ~120 (70 GNSS, 42 link, ~8 disasters)

**Disaster Catalog:**
- Expanded to 11 disaster types
- Includes GPS jamming and communications jamming
- More dramatic events (solar storms, blizzards, primary site down)

**Use Cases:**
- Training and education
- Demonstrations and presentations
- Making failure modes visible on short timescales
- Testing monitoring and alerting systems

### 6.3 War Mode

**Purpose**: Extreme stress testing under adversarial conditions

**Multipliers:**
- **Event frequency**: 5-10× higher
- **Oscillator drift**: 10× worse (severe stress)
- **Disaster probability**: 8× higher
- **Jamming events**: Very frequent

**Parameters:**
- **GNSS outages**: 75%/hour (~36 per 48h per site)
- **Link failures**: 25%/hour (~12 per 48h per link)
- **Disasters**: Very high probability (25-150% per day)
  - GPS jamming: 150%/day (1.5 events per day)
  - Communications jamming: 120%/day (1.2 events per day)
  - Power outages: 40%/day
  - Equipment failures: 35%/day
- **Total events** (48h): ~280-290 (98 GNSS, 72 link, ~110 disasters)

**96-Hour Simulation:**
- ~560-580 total events
- Multiple simultaneous disasters common
- Cascading failures frequent
- Tests absolute limits of timing resilience

**Use Cases:**
- Adversarial scenario planning
- Maximum stress testing
- Identifying single points of failure
- Testing degraded operations
- Security and resilience assessment

**Wargames Theme:**
- Retro 80s terminal aesthetic for video export
- Green monochrome display
- Scan line effects
- Aligns with threat modeling narrative

---

## 7. Visualization and Export

### 7.1 Interactive Dashboard (src/visualization/dashboard.py)

**Web-based Interface (Plotly Dash):**
- Real-time simulation playback
- Interactive map with site and link visualization
- Hover tooltips for detailed status
- Color-coded timing accuracy (green/yellow/red)

**Controls:**
- **Strategy Selector**: Switch between GNSS/PTP/NTP/Hybrid
- **Simulation Mode**: Production/Education/War
- **Play/Pause/Reset**: Playback controls
- **Time Slider**: Scrub through simulation timeline
- **Speed Control**: 1x to 1000x simulation speed
- **Disaster Toggles**: Enable/disable specific disaster types

**Panels:**
1. **Map View**: Geographic representation with sites and links
2. **Status Narrative**: Plain-English status summary
3. **Metrics Panel**: Real-time statistics
4. **Site Status Table**: Per-site time error and health
5. **Event Banner**: Active events and disasters
6. **Glossary**: Timing terminology and thresholds
7. **Event Log**: Chronological event history

### 7.2 Video Export (src/visualization/video_export.py, scripts/export_video.py)

**Professional Video Generation:**
- Frame-by-frame rendering of simulation state
- Contextual overlays (status, metrics, events, legend)
- Multiple export formats (MP4, WebM, GIF)
- Quality presets (low, medium, high, ultra)
- Resolution control (1080p, 4K, custom)

**Video Controls:**
- **Target length**: Specify desired video duration (e.g., 5 minutes)
- **Speed multiplier**: Compress time (10x = 48h → 4.8h video)
- **Frame skip**: Time-lapse effect (every Nth frame)
- **Context toggles**: Show/hide overlays for different presentations

**Themes:**
- **Default**: Clean professional appearance
- **Wargames**: 80s retro terminal aesthetic

**Use Cases:**
- Presentations and demonstrations
- Documentation and reporting
- Social media and marketing
- Training materials
- Stakeholder communication

**Export Example:**
```bash
# 5-minute education demo with all disasters
python scripts/export_video.py \
    --education-mode \
    --disasters all \
    --target-length 300 \
    --output presentation.mp4
```

---

## 8. Configuration System

### 8.1 Sites Configuration (config/sites.json)

**Topology Definition:**
- 7 Nunavut sites with geographic positions
- Oscillator type per site
- Initial conditions (temperature)
- Grandmaster designation
- Communication links between sites

**Example Site:**
```json
{
  "name": "Iqaluit",
  "type": "hub",
  "position": [400, 500],
  "oscillator_type": "gnss_disciplined",
  "initial_temperature": -25.0,
  "is_grandmaster": true,
  "description": "Main hub with multiple link types"
}
```

**Link Definition:**
```json
{
  "source": "Iqaluit",
  "destination": "Rankin Inlet",
  "link_type": "geo_satellite"
}
```

### 8.2 Parameters Configuration (config/parameters.yaml)

**Comprehensive Parameter Control:**

**Simulation Settings:**
```yaml
simulation:
  duration_hours: 48
  time_step_seconds: 10
  time_multiplier: 1.0
  education_mode: false
  war_mode: false
  oscillator_quality_variation: true
```

**Event Probabilities:**
```yaml
events:
  gnss_outages:
    enabled: true
    probability_per_hour: 0.1
    probability_per_hour_education: 0.2
    probability_per_hour_war: 0.75
    mean_duration_minutes: 15
    mean_duration_minutes_education: 30
    mean_duration_minutes_war: 20
```

**Disaster Configuration:**
```yaml
events:
  disasters:
    enabled: true

    # Power Outage
    power_outage_probability_per_day: 0.1
    power_outage_probability_per_day_education: 0.25
    power_outage_probability_per_day_war: 0.4
    power_outage_duration_hours: 6.0
    power_outage_duration_hours_education: 8.0
    power_outage_duration_hours_war: 4.0

    # GPS Jamming (multi-site)
    gps_jamming_probability_per_day: 0.02
    gps_jamming_probability_per_day_education: 0.3
    gps_jamming_probability_per_day_war: 1.5
    gps_jamming_duration_hours: 2.0
    gps_jamming_sites_affected: 3
```

**Visualization Settings:**
```yaml
visualization:
  good_threshold_ms: 1.0
  moderate_threshold_ms: 5.0
  map_width: 800
  map_height: 800
```

---

## 9. Technical Design Decisions

### 9.1 Modularity and Extensibility

**Clear Separation of Concerns:**
- **Models** (oscillator, link, clock, site): Physical behavior
- **Simulation** (engine, events): Time stepping and event generation
- **Visualization** (dashboard, video): Presentation layer
- **Analysis** (metrics): Post-processing and reporting

**Extension Points (documented in code):**
- More sophisticated oscillator models (aging, vibration, Allan deviation)
- Advanced link models (rain fade, Doppler, link budgets)
- Full PTP state machine (BMCA, slave/master negotiation)
- Kalman filtering for clock discipline
- Real geographic coordinates and line-of-sight checks
- Solar weather models and seasonal patterns

**Configuration-Driven:**
- No hardcoded magic numbers
- All parameters in YAML/JSON
- Easy scenario exploration without code changes

### 9.2 Physical Realism

**Based on Real Specifications:**
- Oscillator holdover curves from manufacturer datasheets
- Satellite RTT from orbital mechanics
- Temperature ranges from Nunavut climate data
- Link asymmetry from telecom measurements
- PTP/NTP accuracy from IEEE 1588 and RFC 5905

**Arctic Environment:**
- Temperature range: -55°C to +30°C (realistic Nunavut)
- Blizzard frequency: Common winter occurrence
- Ice buildup on antennas: Documented Arctic challenge
- Ionospheric scintillation: High-latitude phenomenon

**Telecom Parameters:**
- GEO RTT ~550ms: 2 × 36,000km / c + processing
- LEO RTT ~35ms: 2 × 1,200km / c + handoff overhead
- Jitter and asymmetry from satellite communication literature

### 9.3 Performance vs. Complexity Trade-offs

**Simplified Models:**
- No individual GNSS satellite modeling (abstracted as "GNSS available")
- Simplified PTP (no BMCA, transparent clock, or boundary clock)
- Basic NTP (no complex filtering algorithms)
- 2D schematic geography (not real lat/lon)

**Rationale:**
- Focus on timing distribution, not GNSS internals
- Sufficient for strategy comparison
- Enables fast simulation (thousands of timesteps)
- Clear pedagogical value

**Where Complexity Matters:**
- Oscillator drift curves (realistic holdover)
- Link asymmetry (critical for timing accuracy)
- Event generation (realistic failure patterns)
- Multi-cause failure tracking (cascading effects)

### 9.4 State vs. Calculation

**Maintained State:**
- Oscillator time offset (integrated over time)
- Link availability and delays (current values)
- Active events (with end times)
- Environmental conditions (temperature)

**Calculated Per-Step:**
- Synchronization corrections (based on protocol and link)
- Oscillator drift (based on time since discipline and temperature)
- Link jitter and asymmetry (random per timestep)
- Event probabilities (random per timestep)

**Benefits:**
- Clear causality (state changes drive behavior)
- Reproducible with same random seed
- Easy to checkpoint and restore

---

## 10. What the Simulation Models

### 10.1 Timing Performance

✅ **Time Error Evolution**
- Microsecond-level accuracy tracking
- Drift accumulation during holdover
- Synchronization correction effectiveness
- Temperature effects on stability

✅ **Oscillator Behavior**
- GNSS discipline vs. free-running modes
- Holdover performance (hours to weeks)
- Quality variation between units
- Temperature sensitivity

✅ **Synchronization Accuracy**
- GNSS: Sub-microsecond
- PTP over local links: Microsecond-level
- PTP over satellite: Limited by asymmetry (ms-level)
- NTP: Millisecond-level

### 10.2 Failure Scenarios

✅ **GNSS Outages**
- Per-site random outages (storms, scintillation)
- Global outages (solar storms)
- Multi-site coordinated jamming
- Realistic duration distributions

✅ **Communication Failures**
- Per-link random failures
- Satellite outages
- Multi-link coordinated jamming
- Network partitions
- Link degradation (weather, ice)

✅ **Infrastructure Failures**
- Power outages (with cascading link failures)
- Generator failures (extended outages)
- Equipment degradation (oscillator malfunction)
- Primary site down (grandmaster failure)

✅ **Environmental Stress**
- Temperature extremes (-55°C to +30°C)
- Blizzards (multi-system impact)
- Ice buildup on antennas

### 10.3 Strategy Comparison

✅ **Performance Under Normal Conditions**
- Accuracy comparison
- Holdover capability
- Network dependency

✅ **Resilience to Failures**
- GNSS outage response
- Link failure response
- Disaster recovery

✅ **Cost-Benefit Analysis**
- Equipment requirements
- Complexity vs. reliability
- Operational considerations

### 10.4 What Is NOT Modeled

❌ **Individual GNSS Satellites**
- Constellation geometry
- Dilution of precision (DOP)
- Multipath effects
- Receiver acquisition time

❌ **Advanced PTP Features**
- Best Master Clock Algorithm (BMCA)
- Transparent/boundary clocks
- Peer-to-peer delay mechanism
- Servo filter tuning

❌ **Real Geography**
- Actual latitude/longitude
- Line-of-sight checks
- Earth curvature
- Terrain effects

❌ **Hardware Details**
- CPU processing delays
- Interrupt latency
- NIC timestamping accuracy
- Clock distribution within sites

❌ **Economic Factors**
- Equipment costs
- Operational expenses
- Lifecycle costs
- ROI calculations

**Rationale**: These simplifications focus the simulation on timing distribution strategies while keeping complexity manageable.

---

## 11. Simulation Capabilities

### 11.1 Analysis Capabilities

✅ **Performance Analysis**
- Time error statistics (max, mean, 95th percentile)
- Sites in specification percentage
- Accuracy vs. time plots
- Error distribution histograms

✅ **Availability Analysis**
- GNSS availability per site
- Link availability per link
- Outage frequency and duration
- Mean time between failures (MTBF)

✅ **Event Correlation**
- Time error during specific events
- Cascading failure detection
- Recovery time measurement
- Failure pattern identification

✅ **Comparative Studies**
- Strategy comparison (GNSS/PTP/NTP/Hybrid)
- Oscillator type comparison
- Link type comparison
- Mode comparison (production/education/war)

### 11.2 Scenario Exploration

✅ **What-If Analysis**
- Disable GNSS at specific sites
- Remove specific communication links
- Add future fiber infrastructure
- Change oscillator types
- Adjust disaster probabilities

✅ **Stress Testing**
- War mode: 5-10× failure rates
- Coordinated attacks (jamming)
- Cascading disasters
- Extended outage scenarios

✅ **Infrastructure Planning**
- Fiber deployment scenarios
- LEO constellation benefits
- Backup timing system value
- Redundancy effectiveness

### 11.3 Export and Presentation

✅ **Interactive Dashboard**
- Real-time playback
- Strategy switching
- Event injection
- Live metrics

✅ **Video Export**
- Professional presentations
- Training materials
- Documentation
- Social media

✅ **Reports**
- Executive summaries
- Technical analysis
- Recommendations
- Comparative tables

✅ **Data Export**
- Time-series CSV
- Metrics JSON
- Event logs
- State history

---

## 12. Key Insights from the Simulation

### 12.1 Oscillator Holdover Matters

**Critical Insight**: During GNSS outages, oscillator quality determines timing accuracy.

**Quantification**:
- **GNSS-DO**: 1 μs/hour → Excellent resilience to short outages
- **OCXO**: 5 μs/hour → Good for local timing distribution
- **TCXO**: 42 μs/hour → Requires frequent sync
- **Crystal**: 2.1 ms/hour → Unsuitable for precision timing without constant sync

**Implication**: Sites without reliable GNSS need high-quality oscillators. TCXOs and crystal oscillators cannot maintain millisecond-level accuracy during even short outages.

### 12.2 Satellite Link Asymmetry Limits Timing

**Critical Insight**: PTP accuracy over satellite links is fundamentally limited by delay asymmetry.

**Quantification**:
- **GEO satellite**: ±50ms asymmetry → PTP accuracy limited to ±50ms
- **LEO satellite**: ±10ms asymmetry → PTP accuracy limited to ±10ms
- **Microwave/fiber**: ~0ms asymmetry → PTP can achieve μs-level accuracy

**Implication**: PTP is excellent for local networks but cannot provide microsecond accuracy over satellite links. GNSS discipline remains necessary for sites connected only via satellite.

### 12.3 Cascading Failures Are Common

**Critical Insight**: Power outages trigger cascading failures across multiple systems.

**Cascade Sequence**:
```
Power outage → GNSS receiver offline → Links from site DOWN →
Dependent sites lose sync → Network partition possible
```

**Implication**: Backup power is critical infrastructure. A single power outage can affect an entire region's timing.

### 12.4 Jamming is a Significant Threat

**Critical Insight**: Coordinated GPS/communications jamming can rapidly degrade network timing.

**War Mode Observations**:
- GPS jamming: 1.5 events/day affecting 3 sites each
- Communications jamming: 1.2 events/day affecting 2 links each
- Combined effect: Multiple sites without GNSS or network sync

**Implication**: Adversarial scenarios require diverse timing sources, good oscillators, and resilient network topology.

### 12.5 Temperature Matters in the Arctic

**Critical Insight**: Extreme temperatures significantly affect oscillator performance.

**Effect Magnitude**:
- At -55°C (35°C deviation from optimal -20°C):
  - GNSS-DO: Minimal degradation (1e-9 coefficient)
  - OCXO: Slight degradation (1e-8 coefficient)
  - TCXO: Noticeable degradation (1e-7 coefficient)
  - Crystal: Severe degradation (1e-6 coefficient)

**Implication**: Arctic deployments need temperature-stable oscillators or environmental controls.

---

## 13. Conclusion

The Nunavut Timing Synchronization Simulator is a **comprehensive, technically rigorous tool** for analyzing timing distribution strategies across geographically dispersed sites in challenging environments.

### Core Strengths

1. **Physical Realism**: Models based on actual oscillator specs, telecom parameters, and Arctic conditions
2. **Comprehensive Failure Modeling**: 15 disaster types plus basic events
3. **Multiple Strategies**: GNSS, PTP, NTP, Hybrid implementations
4. **Operational Modes**: Production, Education, War for different use cases
5. **Detailed Metrics**: Per-site statistics, recommendations, comparative analysis
6. **Visualization**: Interactive dashboard and professional video export

### Primary Use Cases

1. **Infrastructure Planning**: Evaluate timing distribution strategies before deployment
2. **Resilience Testing**: Assess performance under various failure scenarios
3. **Strategy Comparison**: Quantitative comparison of GNSS/PTP/NTP/Hybrid
4. **Education and Training**: Visible demonstrations of timing failure modes
5. **Adversarial Analysis**: War mode for security and resilience assessment

### Technical Contribution

The simulator demonstrates that:
- **Oscillator quality matters** during GNSS outages
- **Satellite asymmetry limits** network-based timing accuracy
- **Cascading failures** are common and must be planned for
- **Adversarial scenarios** require diverse, resilient architectures
- **Arctic conditions** impose additional challenges on timing systems

By combining realistic physical models with comprehensive failure scenarios, the simulation enables informed decision-making about timing infrastructure in remote, challenging environments.
