# Nunavut Timing Synchronization Simulator

Interactive 2D visualization showing how local clocks at Nunavut sites drift or stay aligned over time under different timing strategies and network conditions.

## Overview

This simulator models precise timing synchronization challenges across Nunavut's mixed GEO satellite, LEO satellite, microwave, and potential future fiber infrastructure. It demonstrates timing accuracy for:

- Marine monitoring and environmental sensors
- Community infrastructure (power plants, airports)
- Long-range sensing and surveillance stations
- Dual-use infrastructure requiring high timing precision

## Features

- **7 Nunavut Sites**: Communities, marine buoys, infrastructure nodes with different oscillator types
- **4 Link Types**: GEO satellite, LEO satellite, microwave, and future fiber
- **4 Timing Strategies**: GNSS-only, GNSS+PTP, NTP over satellite, and hybrid approaches
- **Realistic Models**: Oscillator drift, holdover, link latency/jitter, asymmetry
- **Interactive Dashboard**: Web-based interface with playback controls
- **Video Export**: Export simulations as MP4, WebM, or GIF with professional overlays
- **Event Simulation**: GNSS outages, link failures, temperature variations, weather effects
- **Disaster Scenarios**: Power outages, equipment failures, solar storms, blizzards
- **Multiple Modes**: Production (realistic), Education (visible failures), War (stress testing)
- **Themes**: Default (clean professional) and Wargames (80s retro terminal)

## Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager
- FFmpeg (for video export)

### Setup

1. Clone or download this repository

2. Create a virtual environment:
```bash
python -m venv venv
```

3. Activate the virtual environment:
```bash
# On macOS/Linux:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

4. Install dependencies:
```bash
pip install -r requirements.txt
```

5. Install FFmpeg (for video export):
```bash
# macOS:
brew install ffmpeg

# Linux (Ubuntu/Debian):
sudo apt-get install ffmpeg

# Windows:
# Download from https://ffmpeg.org
```

## Usage

### Interactive Dashboard

Launch the interactive web dashboard:

```bash
python src/visualization/dashboard.py
```

Then open your browser to: `http://localhost:8050`

**Dashboard Controls:**
- **Timing Strategy**: Select GNSS-only, GNSS+PTP, NTP over satellite, or Hybrid
- **Play/Pause/Reset**: Control simulation playback
- **Time Slider**: Scrub through simulation timeline
- **Map**: Hover over sites and links for detailed status
- **Metrics Panel**: Real-time timing accuracy statistics
- **Site Status**: Individual site time errors and GNSS lock status
- **Event Banner**: Active events (GNSS outages, link failures, disasters)

### Video Export

Export simulations as high-quality videos for presentations, documentation, and demonstrations.

#### Basic Usage

```bash
# Simple export (48-hour simulation)
python scripts/export_video.py --output demo.mp4

# Custom strategy and duration
python scripts/export_video.py \
    --strategy hybrid \
    --duration 96 \
    --output hybrid_96h.mp4

# 5-minute video (300 seconds)
python scripts/export_video.py \
    --target-length 300 \
    --output short_demo.mp4
```

#### Education Mode

Education mode increases event frequency for clearer demonstrations:

```bash
# Education mode with all disasters (5-minute video)
python scripts/export_video.py \
    --education-mode \
    --disasters all \
    --target-length 300 \
    --output education_demo.mp4
```

**Education Mode Features:**
- ~120 events in 48 hours (vs 50 in production mode)
- More visible GNSS outages and link failures
- Extended disaster durations for better visibility
- Ideal for presentations and training

#### War Mode

War mode provides extreme stress testing with very frequent failures:

```bash
# War mode with 96-hour simulation (5-minute video)
python scripts/export_video.py \
    --war-mode \
    --duration 96 \
    --disasters all \
    --target-length 300 \
    --theme wargames \
    --output war_stress_test.mp4
```

**War Mode Features:**
- ~280-290 events in 48 hours (5-6x production mode)
- High probability of disasters (power outages, equipment failures)
- Rapid event cycling with shorter durations
- Perfect for stress testing and dramatic demonstrations
- 96-hour simulation shows ~560-580 events

#### Video Quality Options

```bash
# 4K ultra-quality export
python scripts/export_video.py \
    --resolution 3840x2160 \
    --quality ultra \
    --fps 30 \
    --output 4k_demo.mp4

# Fast export (lower quality)
python scripts/export_video.py \
    --quality low \
    --fps 10 \
    --output quick_demo.mp4

# GIF export (for web/social media)
python scripts/export_video.py \
    --format gif \
    --target-length 30 \
    --output demo.gif
```

#### Speed and Timing Control

```bash
# 10x speed (compress 48h simulation into shorter video)
python scripts/export_video.py \
    --speed 10.0 \
    --output fast_demo.mp4

# Time-lapse (show every 10th frame)
python scripts/export_video.py \
    --frame-skip 10 \
    --fps 30 \
    --output timelapse.mp4
```

#### Themes

```bash
# Wargames theme (80s retro terminal aesthetic)
python scripts/export_video.py \
    --war-mode \
    --theme wargames \
    --output wargames_demo.mp4

# Default theme (clean professional)
python scripts/export_video.py \
    --theme default \
    --output professional_demo.mp4
```

#### All Export Options

```
Simulation Settings:
  --strategy {gnss_only,gnss_ptp,ntp_satellite,hybrid}
                        Timing strategy (default: gnss_only)
  --duration HOURS      Simulation duration in hours (default: 48)
  --education-mode      Enable education mode (more visible failures)
  --war-mode            Enable war mode (extreme stress testing)
  --disasters LIST      Comma-separated disasters or "all"
                        (e.g., solar_storm,blizzard)

Video Output Settings:
  --output PATH         Output file path (default: simulation.mp4)
  --format {mp4,gif,webm}
                        Output format (default: mp4)
  --resolution WxH      Resolution like "1920x1080" (default: 1920x1080)
  --fps N               Frames per second (default: 10)
  --quality {low,medium,high,ultra}
                        Video quality preset (default: high)
  --speed MULTIPLIER    Playback speed (e.g., 2.0 = 2x speed)
  --target-length SEC   Target video length in seconds

Advanced Options:
  --frame-skip N        Export every Nth frame (default: 1)
  --start-frame N       Starting frame index (default: 0)
  --end-frame N         Ending frame index
  --no-context          Disable contextual overlays
  --theme {default,wargames}
                        Visual theme (default: default)
  --codec CODEC         Video codec (default: libx264)
```

### Example Scenarios

Run pre-configured comparison scenarios:

```bash
# Run all scenarios and generate comparison plots
python examples/scenarios.py --scenario all

# Run individual scenarios
python examples/scenarios.py --scenario baseline
python examples/scenarios.py --scenario ptp
python examples/scenarios.py --scenario ntp
python examples/scenarios.py --scenario oscillator
```

## Configuration

### Sites Configuration (`config/sites.json`)

Defines the 7 Nunavut sites with their equipment and connectivity:

- **Iqaluit**: Hub with GNSS-disciplined oscillator, multiple link types
- **Rankin Inlet**: Community with GNSS+OCXO
- **Cambridge Bay**: Northwest community with GNSS+OCXO
- **Coastal Buoy**: Marine monitoring with TCXO, LEO-only
- **Radar Station**: Infrastructure with OCXO, multi-link
- **Power Plant**: Utility with basic crystal oscillator
- **Airport**: Transport infrastructure with OCXO

Each site has:
- Geographic position (schematic 2D coordinates)
- Oscillator type (GNSS-disciplined, OCXO, TCXO, or crystal)
- Initial temperature
- Grandmaster status for PTP

### Parameters Configuration (`config/parameters.yaml`)

Comprehensive simulation parameters including:

#### Simulation Settings
- `duration_hours`: Total simulation duration (default: 48)
- `time_step_seconds`: Simulation time step (default: 10)
- `education_mode`: Enable education mode (default: false)
- `war_mode`: Enable war mode (default: false)

#### Event Probabilities

All events support three modes with different probabilities:

**GNSS Outages:**
- Production: 10%/hour (~5 per 48h per site)
- Education: 20%/hour (~10 per 48h per site)
- War: 75%/hour (~36 per 48h per site)

**Link Failures:**
- Production: 5%/hour (~2 per 48h per link)
- Education: 15%/hour (~7 per 48h per link)
- War: 25%/hour (~12 per 48h per link)

**Temperature Variations:**
- Production: 5%/hour cold, 2%/hour warm
- Education: 15%/hour cold, 8%/hour warm
- War: 20%/hour cold, 10%/hour warm

**Weather Storms:**
- Production: 3%/hour, 4-hour duration
- Education: 8%/hour, 8-hour duration
- War: 10%/hour, 6-hour duration

#### Disaster Scenarios

**Power Outages:**
- Production: 10%/day, 6-hour duration
- Education: 25%/day, 8-hour duration
- War: 40%/day, 4-hour duration

**Generator Failures:**
- Production: 5%/day, 24-hour duration
- Education: 15%/day, 30-hour duration
- War: 25%/day, 18-hour duration

**Equipment Failures:**
- Production: 2%/day, 48-hour duration
- Education: 8%/day, 60-hour duration
- War: 35%/day, 24-hour duration

**GPS Jamming (multi-site):**
- Production: 2%/day, 2-hour duration, affects 3 sites
- Education: 30%/day, 4-hour duration, affects 3 sites
- War: 150%/day, 1-hour duration, affects 3 sites

**Communications Jamming (multi-link):**
- Production: 2%/day, 1.5-hour duration, affects 2 links
- Education: 30%/day, 3-hour duration, affects 2 links
- War: 120%/day, 0.75-hour duration, affects 2 links

**Other Disasters:** Solar storms, ionospheric scintillation, satellite outages, blizzards, extreme cold, primary site down (configurable with multipliers)

#### Visualization Settings
- `good_threshold_ms`: Green color threshold (<1ms)
- `moderate_threshold_ms`: Yellow color threshold (1-5ms)
- Red color for >5ms time error

## Technical Models

### Oscillator Types and Holdover Performance

| Type | When Locked | Holdover @ 1hr | Holdover @ 1day | Holdover @ 1week |
|------|-------------|----------------|-----------------|------------------|
| GNSS-disciplined | <1μs/day | 1μs | 10μs | 100μs |
| OCXO | - | 5μs | 50μs | 500μs |
| TCXO | - | 42μs | 1ms | 7ms |
| Crystal | - | 2.1ms | 50ms | 350ms |

Temperature effects: -55°C to +30°C range (realistic Nunavut conditions)

### Communication Link Parameters

| Link Type | RTT | Jitter | Asymmetry | Notes |
|-----------|-----|--------|-----------|-------|
| GEO Satellite | 550ms | 20ms | ±50ms | High latency, significant asymmetry |
| LEO Satellite | 35ms | 10ms | ±10ms | Lower latency, moderate asymmetry |
| Microwave | 7ms | 1ms | ~0ms | Low latency, minimal asymmetry |
| Fiber (future) | 10ms | <1ms | ~0ms | Symmetric, very low jitter |

### Timing Strategies

1. **GNSS Only**: Each site independently locks to GNSS
   - Best accuracy when GNSS available
   - Degrades to oscillator holdover during outages

2. **GNSS + PTP**: Grandmasters use GNSS, local infrastructure uses PTP
   - Microsecond-level local accuracy
   - Resilient to individual GNSS outages

3. **NTP over Satellite**: Packet-based sync over satellite links
   - 1-50ms typical accuracy
   - Degraded by link latency and asymmetry

4. **Hybrid**: GNSS primary with network sanity checks
   - Best overall resilience
   - Network provides backup and validation

## Event Simulation

### Expected Events by Mode (48-hour simulation)

| Mode | Total Events | GNSS Outages | Link Failures | Disasters |
|------|--------------|--------------|---------------|-----------|
| **Production** | ~50 | ~35 | ~12 | ~3 |
| **Education** | ~120 | ~70 | ~42 | ~8 |
| **War** | ~280-290 | ~98 | ~72 | ~110+ |

### Disaster Types

- **Power Outages**: Site loses all power, cannot communicate
- **Generator Failures**: Backup power fails, extended outage
- **Equipment Failures**: Oscillator malfunction, severe drift
- **Primary Site Down**: Grandmaster timing site fails
- **GPS Jamming**: Deliberate interference blocks GPS at multiple sites simultaneously
- **Communications Jamming**: Deliberate interference disrupts multiple communication links
- **Solar Storms**: Affects all GNSS signals globally
- **Ionospheric Scintillation**: GNSS signal degradation
- **Satellite Outages**: Communication satellite failures
- **Blizzards**: Affects all sites simultaneously
- **Extreme Cold**: Temperature stress on oscillators

## Visualization Color Coding

- **Green**: <1ms time error (good synchronization)
- **Yellow**: 1-5ms error (moderate)
- **Red**: >5ms error (poor synchronization)

## Project Structure

```
nunavut-timing-sim/
├── config/
│   ├── sites.json              # Site definitions
│   └── parameters.yaml         # Simulation parameters
├── src/
│   ├── models/
│   │   ├── oscillator.py       # Oscillator drift models
│   │   ├── link.py             # Communication link models
│   │   ├── clock.py            # Synchronization protocols
│   │   └── site.py             # Site with clock and links
│   ├── simulation/
│   │   ├── engine.py           # Main simulation loop
│   │   ├── events.py           # Event generation
│   │   └── disaster_catalog.py # Disaster definitions
│   ├── visualization/
│   │   ├── dashboard.py        # Dash web interface
│   │   └── video_export.py     # Video export functionality
│   └── utils/
│       └── geography.py        # Coordinate utilities
├── scripts/
│   └── export_video.py         # Video export CLI
├── examples/
│   └── scenarios.py            # Pre-configured scenarios
├── requirements.txt            # Python dependencies
├── README.md                   # This file
└── CLAUDE.md                   # Developer guide
```

## Use Cases

### 1. Presentations and Demonstrations

```bash
# 5-minute education demo with disasters
python scripts/export_video.py \
    --education-mode \
    --disasters all \
    --target-length 300 \
    --output presentation.mp4
```

### 2. Stress Testing

```bash
# 96-hour war mode stress test
python scripts/export_video.py \
    --war-mode \
    --duration 96 \
    --target-length 600 \
    --output stress_test.mp4
```

### 3. Strategy Comparison

```bash
# Export each strategy
for strategy in gnss_only gnss_ptp ntp_satellite hybrid; do
    python scripts/export_video.py \
        --strategy $strategy \
        --target-length 180 \
        --output ${strategy}_demo.mp4
done
```

### 4. Social Media / Marketing

```bash
# 30-second GIF with wargames theme
python scripts/export_video.py \
    --war-mode \
    --format gif \
    --theme wargames \
    --target-length 30 \
    --output social_demo.gif
```

## Key Assumptions and Simplifications

1. **Schematic Geography**: 2D coordinates, not actual lat/lon
2. **Simplified Physics**: Basic atmospheric and environmental effects
3. **Idealized Hardware**: Assumes good PTP hardware timestamping support
4. **Statistical Events**: Random event generation vs. correlated real-world patterns
5. **Link Models**: Simplified latency/jitter distributions

## Extension Points

The code includes comments indicating where more realistic models can be added:

- **Oscillator Models** (`src/models/oscillator.py`): Aging, detailed Allan deviation, vibration
- **Link Models** (`src/models/link.py`): Rain fade, link budgets, Doppler effects
- **Clock Sync** (`src/models/clock.py`): Full PTP state machine, Kalman filtering
- **Geography** (`src/utils/geography.py`): Actual coordinates, line-of-sight checks
- **Events** (`src/simulation/events.py`): Solar weather, seasonal patterns

## Troubleshooting

### FFmpeg Not Found

If video export fails with "FFmpeg not found":
```bash
# macOS:
brew install ffmpeg

# Linux:
sudo apt-get install ffmpeg

# Windows: Download from https://ffmpeg.org
```

### Kaleido Not Found

If video export fails with "Kaleido not found":
```bash
pip install kaleido
```

### Dashboard Not Loading

If the dashboard doesn't load:
1. Check that port 8050 is not in use
2. Ensure all dependencies are installed: `pip install -r requirements.txt`
3. Try accessing `http://127.0.0.1:8050` instead of `localhost`
