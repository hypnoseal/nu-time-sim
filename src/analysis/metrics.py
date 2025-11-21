"""
Metrics collection and analysis for timing simulation.

Tracks comprehensive statistics during simulation, including:
- Per-site timing performance
- Network reliability
- Event impacts
- Recovery times
- Overall system health
"""

from typing import Dict, List, Tuple, Optional
import numpy as np
from dataclasses import dataclass, field
from collections import defaultdict


@dataclass
class SiteMetrics:
    """Metrics for a single site."""
    site_name: str
    time_in_spec: float = 0.0  # Percentage of time within 1ms error
    time_moderate: float = 0.0  # Percentage of time 1-10ms error
    time_poor: float = 0.0  # Percentage of time >10ms error
    max_time_error: float = 0.0  # Maximum time error in ms
    mean_time_error: float = 0.0  # Average time error in ms
    gnss_availability: float = 0.0  # Percentage of time GNSS available
    power_uptime: float = 0.0  # Percentage of time with power
    equipment_failures: int = 0  # Number of equipment failures
    total_outages: int = 0  # Total number of outages (GNSS + power)
    longest_outage_hours: float = 0.0  # Longest continuous outage
    recovery_times: List[float] = field(default_factory=list)  # Recovery times in hours


@dataclass
class NetworkMetrics:
    """Metrics for network performance."""
    link_availability: Dict[str, float] = field(default_factory=dict)  # Per-link uptime percentage
    average_rtt: Dict[str, float] = field(default_factory=dict)  # Average RTT per link
    link_failures: Dict[str, int] = field(default_factory=dict)  # Failure count per link


@dataclass
class EventMetrics:
    """Metrics for events and disasters."""
    total_events: int = 0
    events_by_type: Dict[str, int] = field(default_factory=lambda: defaultdict(int))
    event_timeline: List[Dict] = field(default_factory=list)
    event_impacts: Dict[str, float] = field(default_factory=dict)  # Average time error during event


@dataclass
class SimulationMetrics:
    """Comprehensive metrics for entire simulation."""
    strategy: str = ""
    duration_hours: float = 0.0
    education_mode: bool = False
    time_multiplier: float = 1.0

    # Overall statistics
    overall_success_rate: float = 0.0  # % of sites in spec at any time
    mean_time_error: float = 0.0  # Average across all sites and time
    max_time_error: float = 0.0  # Worst error encountered

    # Per-site metrics
    site_metrics: Dict[str, SiteMetrics] = field(default_factory=dict)

    # Network metrics
    network_metrics: NetworkMetrics = field(default_factory=NetworkMetrics)

    # Event metrics
    event_metrics: EventMetrics = field(default_factory=EventMetrics)

    # Key moments
    best_sync_time: float = 0.0  # Time when all sites had best sync
    worst_sync_time: float = 0.0  # Time when sync was worst

    # Recommendations
    recommendations: List[str] = field(default_factory=list)


class MetricsCollector:
    """Collects and analyzes metrics during simulation."""

    def __init__(self):
        """Initialize metrics collector."""
        self.site_states = defaultdict(list)  # site_name -> list of states
        self.link_states = defaultdict(list)  # link_name -> list of states
        self.events = []
        self.timestamps = []

    def collect_timestep(self, state: dict):
        """
        Collect metrics from a single simulation timestep.

        Args:
            state: Current simulation state
        """
        time_hours = state.get('time_hours', 0.0)
        self.timestamps.append(time_hours)

        # Collect site metrics
        for site_name, site_status in state.get('sites', {}).items():
            self.site_states[site_name].append({
                'time': time_hours,
                'time_error_ms': site_status['time_error_ms'],
                'time_error_category': site_status['time_error_category'],
                'gnss_available': site_status['gnss_available'],
                'power_available': site_status.get('power_available', True),
                'equipment_degradation': site_status.get('equipment_degradation_factor', 1.0),
                'temperature': site_status.get('temperature_c', 0.0)
            })

        # Collect link metrics
        for link_name, link_status in state.get('links', {}).items():
            self.link_states[link_name].append({
                'time': time_hours,
                'available': link_status['available'],
                'rtt_ms': link_status.get('rtt_ms', 0.0),
                'state': link_status.get('state', 'unknown')
            })

    def calculate_metrics(self, strategy: str, education_mode: bool = False,
                         time_multiplier: float = 1.0) -> SimulationMetrics:
        """
        Calculate comprehensive metrics from collected data.

        Args:
            strategy: Timing strategy used
            education_mode: Whether education mode was enabled
            time_multiplier: Time multiplier used

        Returns:
            SimulationMetrics object with all calculated metrics
        """
        metrics = SimulationMetrics(
            strategy=strategy,
            education_mode=education_mode,
            time_multiplier=time_multiplier,
            duration_hours=max(self.timestamps) if self.timestamps else 0.0
        )

        # Calculate per-site metrics
        for site_name, states in self.site_states.items():
            site_metrics = self._calculate_site_metrics(site_name, states)
            metrics.site_metrics[site_name] = site_metrics

        # Calculate network metrics
        metrics.network_metrics = self._calculate_network_metrics()

        # Calculate overall statistics
        all_errors = []
        sites_in_spec_counts = []

        for i, timestamp in enumerate(self.timestamps):
            errors_at_time = []
            in_spec_count = 0

            for site_name, states in self.site_states.items():
                if i < len(states):
                    error = abs(states[i]['time_error_ms'])
                    errors_at_time.append(error)
                    all_errors.append(error)

                    if states[i]['time_error_category'] == 'good':
                        in_spec_count += 1

            if errors_at_time:
                sites_in_spec_counts.append(in_spec_count / len(errors_at_time) * 100)

        if all_errors:
            metrics.mean_time_error = float(np.mean(all_errors))
            metrics.max_time_error = float(np.max(all_errors))

        if sites_in_spec_counts:
            metrics.overall_success_rate = float(np.mean(sites_in_spec_counts))

        # Find best and worst sync times
        if sites_in_spec_counts:
            best_idx = int(np.argmax(sites_in_spec_counts))
            worst_idx = int(np.argmin(sites_in_spec_counts))
            metrics.best_sync_time = self.timestamps[best_idx]
            metrics.worst_sync_time = self.timestamps[worst_idx]

        # Generate recommendations
        metrics.recommendations = self._generate_recommendations(metrics)

        return metrics

    def _calculate_site_metrics(self, site_name: str, states: List[dict]) -> SiteMetrics:
        """Calculate metrics for a single site."""
        metrics = SiteMetrics(site_name=site_name)

        if not states:
            return metrics

        # Count time in each category
        good_count = sum(1 for s in states if s['time_error_category'] == 'good')
        moderate_count = sum(1 for s in states if s['time_error_category'] == 'moderate')
        poor_count = sum(1 for s in states if s['time_error_category'] == 'poor')
        total_count = len(states)

        metrics.time_in_spec = (good_count / total_count * 100) if total_count > 0 else 0
        metrics.time_moderate = (moderate_count / total_count * 100) if total_count > 0 else 0
        metrics.time_poor = (poor_count / total_count * 100) if total_count > 0 else 0

        # Time error statistics
        errors = [abs(s['time_error_ms']) for s in states]
        metrics.max_time_error = float(np.max(errors)) if errors else 0
        metrics.mean_time_error = float(np.mean(errors)) if errors else 0

        # GNSS availability
        gnss_available_count = sum(1 for s in states if s['gnss_available'])
        metrics.gnss_availability = (gnss_available_count / total_count * 100) if total_count > 0 else 0

        # Power uptime
        power_available_count = sum(1 for s in states if s['power_available'])
        metrics.power_uptime = (power_available_count / total_count * 100) if total_count > 0 else 0

        # Equipment failures
        metrics.equipment_failures = sum(1 for s in states if s['equipment_degradation'] > 1.5)

        # Outage detection and analysis
        outages = []
        current_outage_start = None

        for i, state in enumerate(states):
            has_outage = not state['gnss_available'] or not state['power_available']

            if has_outage and current_outage_start is None:
                current_outage_start = state['time']
                metrics.total_outages += 1
            elif not has_outage and current_outage_start is not None:
                outage_duration = state['time'] - current_outage_start
                outages.append(outage_duration)
                current_outage_start = None

        # Handle ongoing outage at end
        if current_outage_start is not None and states:
            outage_duration = states[-1]['time'] - current_outage_start
            outages.append(outage_duration)

        if outages:
            metrics.longest_outage_hours = float(np.max(outages))
            metrics.recovery_times = outages

        return metrics

    def _calculate_network_metrics(self) -> NetworkMetrics:
        """Calculate network-wide metrics."""
        metrics = NetworkMetrics()

        for link_name, states in self.link_states.items():
            if not states:
                continue

            # Link availability
            available_count = sum(1 for s in states if s['available'])
            metrics.link_availability[link_name] = (available_count / len(states) * 100) if states else 0

            # Average RTT
            rtt_values = [s['rtt_ms'] for s in states if s['available']]
            metrics.average_rtt[link_name] = float(np.mean(rtt_values)) if rtt_values else 0

            # Failure count
            failures = 0
            for i in range(1, len(states)):
                if states[i-1]['available'] and not states[i]['available']:
                    failures += 1
            metrics.link_failures[link_name] = failures

        return metrics

    def _generate_recommendations(self, metrics: SimulationMetrics) -> List[str]:
        """
        Generate actionable recommendations based on metrics.

        Args:
            metrics: Calculated simulation metrics

        Returns:
            List of recommendation strings
        """
        recommendations = []

        # Analyze each site
        for site_name, site_metrics in metrics.site_metrics.items():
            # Poor timing performance
            if site_metrics.time_in_spec < 70:
                if site_metrics.gnss_availability < 70:
                    recommendations.append(
                        f"⚠️ {site_name}: Poor GNSS availability ({site_metrics.gnss_availability:.0f}%). "
                        f"Consider adding backup timing source or improving antenna placement."
                    )
                elif site_metrics.equipment_failures > 0:
                    recommendations.append(
                        f"⚠️ {site_name}: Equipment degradation detected. "
                        f"Consider upgrading oscillator or improving environmental controls."
                    )
                else:
                    recommendations.append(
                        f"⚠️ {site_name}: Timing performance below target ({site_metrics.time_in_spec:.0f}% in spec). "
                        f"Review timing strategy and oscillator quality."
                    )

            # Power issues
            if site_metrics.power_uptime < 95:
                recommendations.append(
                    f"⚠️ {site_name}: Power reliability concern ({site_metrics.power_uptime:.0f}% uptime). "
                    f"Consider backup power or UPS system."
                )

            # Long outages
            if site_metrics.longest_outage_hours > 2.0:
                recommendations.append(
                    f"⚠️ {site_name}: Extended outage detected ({site_metrics.longest_outage_hours:.1f} hours). "
                    f"Ensure adequate backup systems and monitoring."
                )

        # Network recommendations
        for link_name, availability in metrics.network_metrics.link_availability.items():
            if availability < 90:
                recommendations.append(
                    f"📡 Link '{link_name}': Low reliability ({availability:.0f}% uptime). "
                    f"Consider redundant link or alternative technology."
                )

        # Strategy recommendations
        if metrics.overall_success_rate < 80:
            if metrics.strategy == 'gnss_only':
                recommendations.append(
                    f"🎯 Consider hybrid strategy to improve resilience. "
                    f"Current GNSS-only approach achieved {metrics.overall_success_rate:.0f}% success rate."
                )
            elif metrics.strategy == 'ntp_satellite':
                recommendations.append(
                    f"🎯 Satellite latency limiting performance. "
                    f"Consider fiber links or GNSS where possible."
                )

        # Education mode note
        if metrics.education_mode:
            recommendations.append(
                "ℹ️ This simulation used Education Mode with exaggerated failures. "
                "Real-world performance would typically be better."
            )

        # If everything is good
        if not recommendations:
            recommendations.append(
                f"✅ Excellent performance! {metrics.overall_success_rate:.0f}% success rate. "
                f"Current {metrics.strategy} strategy is working well."
            )

        return recommendations


def format_metrics_summary(metrics: SimulationMetrics) -> str:
    """
    Format metrics as plain text summary.

    Args:
        metrics: Simulation metrics

    Returns:
        Formatted summary string
    """
    lines = []
    lines.append("=" * 60)
    lines.append("SIMULATION SUMMARY REPORT")
    lines.append("=" * 60)
    lines.append("")

    # Overview
    lines.append("OVERVIEW")
    lines.append("-" * 60)
    lines.append(f"Strategy: {metrics.strategy.upper()}")
    lines.append(f"Duration: {metrics.duration_hours:.1f} hours ({metrics.duration_hours/24:.1f} days)")
    lines.append(f"Time Multiplier: {metrics.time_multiplier}x")
    lines.append(f"Education Mode: {'Enabled' if metrics.education_mode else 'Disabled'}")
    lines.append(f"Overall Success Rate: {metrics.overall_success_rate:.1f}%")
    lines.append(f"Mean Time Error: {metrics.mean_time_error:.3f} ms")
    lines.append(f"Max Time Error: {metrics.max_time_error:.3f} ms")
    lines.append("")

    # Per-site summary
    lines.append("PER-SITE PERFORMANCE")
    lines.append("-" * 60)
    for site_name, site_metrics in sorted(metrics.site_metrics.items()):
        lines.append(f"\n{site_name}:")
        lines.append(f"  Time in Spec: {site_metrics.time_in_spec:.1f}%")
        lines.append(f"  Max Error: {site_metrics.max_time_error:.3f} ms")
        lines.append(f"  GNSS Availability: {site_metrics.gnss_availability:.1f}%")
        lines.append(f"  Power Uptime: {site_metrics.power_uptime:.1f}%")
        lines.append(f"  Total Outages: {site_metrics.total_outages}")
        if site_metrics.longest_outage_hours > 0:
            lines.append(f"  Longest Outage: {site_metrics.longest_outage_hours:.1f} hours")
    lines.append("")

    # Network performance
    lines.append("NETWORK PERFORMANCE")
    lines.append("-" * 60)
    for link_name, availability in sorted(metrics.network_metrics.link_availability.items()):
        avg_rtt = metrics.network_metrics.average_rtt.get(link_name, 0)
        failures = metrics.network_metrics.link_failures.get(link_name, 0)
        lines.append(f"{link_name}: {availability:.1f}% uptime, {avg_rtt:.1f}ms avg RTT, {failures} failures")
    lines.append("")

    # Recommendations
    lines.append("RECOMMENDATIONS")
    lines.append("-" * 60)
    for rec in metrics.recommendations:
        lines.append(f"  {rec}")
    lines.append("")

    lines.append("=" * 60)

    return "\n".join(lines)
