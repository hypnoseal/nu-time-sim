"""
Example scenarios for Nunavut timing simulation.

Demonstrates various "what-if" scenarios for timing synchronization
across different strategies and conditions.
"""

import sys
from pathlib import Path
import matplotlib.pyplot as plt
import numpy as np

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from src.simulation.engine import SimulationEngine


def scenario_baseline(engine: SimulationEngine):
    """
    Scenario 1: Baseline GNSS-only operation.

    All sites use direct GNSS synchronization. Shows performance
    under normal conditions and during GNSS outages.
    """
    print("\n=== Scenario 1: Baseline GNSS-Only ===")
    print("All sites use direct GNSS synchronization")

    history = engine.run(strategy="gnss_only")

    # Analyze results
    time_hours = [s['time_hours'] for s in history]
    max_errors = []

    for state in history:
        errors = [abs(s['time_error_ms']) for s in state['sites'].values()]
        max_errors.append(max(errors) if errors else 0)

    print(f"\nMax time error observed: {max(max_errors):.3f} ms")
    print(f"Mean time error: {np.mean(max_errors):.3f} ms")

    return time_hours, max_errors


def scenario_gnss_ptp(engine: SimulationEngine):
    """
    Scenario 2: GNSS + PTP strategy.

    Community hubs use GNSS as grandmasters, local infrastructure
    uses PTP for improved local accuracy.
    """
    print("\n=== Scenario 2: GNSS + PTP ===")
    print("Grandmasters use GNSS, local sites use PTP")

    history = engine.run(strategy="gnss_ptp")

    time_hours = [s['time_hours'] for s in history]
    max_errors = []

    for state in history:
        errors = [abs(s['time_error_ms']) for s in state['sites'].values()]
        max_errors.append(max(errors) if errors else 0)

    print(f"\nMax time error observed: {max(max_errors):.3f} ms")
    print(f"Mean time error: {np.mean(max_errors):.3f} ms")

    return time_hours, max_errors


def scenario_ntp_satellite(engine: SimulationEngine):
    """
    Scenario 3: NTP over satellite links.

    Sites use NTP synchronization over satellite links.
    Shows degraded accuracy compared to GNSS due to link latency.
    """
    print("\n=== Scenario 3: NTP over Satellite ===")
    print("Sites use NTP over satellite links")

    history = engine.run(strategy="ntp_satellite")

    time_hours = [s['time_hours'] for s in history]
    max_errors = []

    for state in history:
        errors = [abs(s['time_error_ms']) for s in state['sites'].values()]
        max_errors.append(max(errors) if errors else 0)

    print(f"\nMax time error observed: {max(max_errors):.3f} ms")
    print(f"Mean time error: {np.mean(max_errors):.3f} ms")

    return time_hours, max_errors


def scenario_comparison():
    """
    Run all scenarios and compare results.

    Generates comparison plots showing time error over time
    for different synchronization strategies.
    """
    print("=== Running Scenario Comparisons ===\n")

    # Setup engine
    base_dir = Path(__file__).parent.parent
    sites_config = str(base_dir / 'config' / 'sites.json')
    params_config = str(base_dir / 'config' / 'parameters.yaml')

    engine = SimulationEngine(sites_config, params_config)

    # Run scenarios
    results = {}
    results['GNSS Only'] = scenario_baseline(engine)
    results['GNSS + PTP'] = scenario_gnss_ptp(engine)
    results['NTP over Satellite'] = scenario_ntp_satellite(engine)

    # Create comparison plot
    plt.figure(figsize=(12, 6))

    for strategy_name, (time_hours, max_errors) in results.items():
        plt.plot(time_hours, max_errors, label=strategy_name, linewidth=2)

    plt.xlabel('Simulation Time (hours)')
    plt.ylabel('Maximum Time Error (ms)')
    plt.title('Timing Synchronization Strategy Comparison - Nunavut Sites')
    plt.legend()
    plt.grid(True, alpha=0.3)

    # Add threshold lines
    plt.axhline(y=1.0, color='green', linestyle='--', alpha=0.5, label='Good (<1ms)')
    plt.axhline(y=10.0, color='orange', linestyle='--', alpha=0.5, label='Moderate (<10ms)')

    plt.tight_layout()
    plt.savefig(base_dir / 'examples' / 'scenario_comparison.png', dpi=150)
    print(f"\nComparison plot saved to examples/scenario_comparison.png")

    plt.show()


def scenario_oscillator_comparison():
    """
    Compare performance of different oscillator types during GNSS outage.

    Shows how oscillator quality affects holdover performance.
    """
    print("\n=== Oscillator Holdover Comparison ===")
    print("Comparing oscillator performance during GNSS outage\n")

    base_dir = Path(__file__).parent.parent
    sites_config = str(base_dir / 'config' / 'sites.json')
    params_config = str(base_dir / 'config' / 'parameters.yaml')

    engine = SimulationEngine(sites_config, params_config)

    # Run simulation
    history = engine.run(strategy="gnss_only")

    # Track specific sites with different oscillators
    sites_to_track = {
        'Iqaluit': 'GNSS-disciplined',
        'Radar Station': 'OCXO',
        'Coastal Buoy': 'TCXO',
        'Power Plant': 'Crystal'
    }

    plt.figure(figsize=(12, 6))

    for site_name, osc_type in sites_to_track.items():
        time_hours = []
        errors = []

        for state in history:
            time_hours.append(state['time_hours'])
            site_status = state['sites'].get(site_name, {})
            errors.append(abs(site_status.get('time_error_ms', 0)))

        plt.plot(time_hours, errors, label=f"{site_name} ({osc_type})", linewidth=2)

    plt.xlabel('Simulation Time (hours)')
    plt.ylabel('Time Error (ms)')
    plt.title('Oscillator Holdover Performance Comparison')
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.yscale('log')

    plt.tight_layout()
    plt.savefig(base_dir / 'examples' / 'oscillator_comparison.png', dpi=150)
    print("Oscillator comparison plot saved to examples/oscillator_comparison.png")

    plt.show()


def main():
    """Run example scenarios."""
    import argparse

    parser = argparse.ArgumentParser(description='Run Nunavut timing simulation scenarios')
    parser.add_argument('--scenario', type=str, choices=['all', 'baseline', 'ptp', 'ntp', 'oscillator'],
                       default='all', help='Which scenario to run')

    args = parser.parse_args()

    if args.scenario == 'all':
        scenario_comparison()
        scenario_oscillator_comparison()
    elif args.scenario == 'baseline':
        base_dir = Path(__file__).parent.parent
        engine = SimulationEngine(
            str(base_dir / 'config' / 'sites.json'),
            str(base_dir / 'config' / 'parameters.yaml')
        )
        scenario_baseline(engine)
    elif args.scenario == 'ptp':
        base_dir = Path(__file__).parent.parent
        engine = SimulationEngine(
            str(base_dir / 'config' / 'sites.json'),
            str(base_dir / 'config' / 'parameters.yaml')
        )
        scenario_gnss_ptp(engine)
    elif args.scenario == 'ntp':
        base_dir = Path(__file__).parent.parent
        engine = SimulationEngine(
            str(base_dir / 'config' / 'sites.json'),
            str(base_dir / 'config' / 'parameters.yaml')
        )
        scenario_ntp_satellite(engine)
    elif args.scenario == 'oscillator':
        scenario_oscillator_comparison()


if __name__ == '__main__':
    main()
