"""
Communication link models for timing simulation.

Models different link types (GEO, LEO, microwave, fiber) with realistic
latency, jitter, and asymmetry characteristics.
"""

import numpy as np
from enum import Enum
from typing import Tuple, Optional


class LinkType(Enum):
    """Types of communication links."""
    GEO_SATELLITE = "geo_satellite"
    LEO_SATELLITE = "leo_satellite"
    MICROWAVE = "microwave"
    FIBER = "fiber"


class LinkState(Enum):
    """Link operational states."""
    UP = "up"
    DOWN = "down"
    DEGRADED = "degraded"


class CommunicationLink:
    """
    Models a communication link between two sites.

    Includes realistic latency, jitter, asymmetry, and availability modeling.
    """

    def __init__(
        self,
        link_type: LinkType,
        source_site: str,
        dest_site: str,
        initial_state: LinkState = LinkState.UP
    ):
        """
        Initialize communication link.

        Args:
            link_type: Type of link (GEO, LEO, microwave, fiber)
            source_site: Source site name
            dest_site: Destination site name
            initial_state: Initial link state
        """
        self.link_type = link_type
        self.source_site = source_site
        self.dest_site = dest_site
        self.state = initial_state

        # Track multiple failure reasons (power outage, link failure event, etc.)
        self.failure_reasons: set = set()

        # Set link-specific parameters based on type
        self._set_parameters()

        # Current measured values
        self.current_uplink_delay = self.base_rtt / 2.0
        self.current_downlink_delay = self.base_rtt / 2.0
        self.current_rtt = self.base_rtt

    def _set_parameters(self):
        """Set link parameters based on type."""
        if self.link_type == LinkType.GEO_SATELLITE:
            self.base_rtt = 550.0  # ms
            self.jitter_std = 20.0  # ms standard deviation
            self.asymmetry_range = 50.0  # ms ± range
            self.base_availability = 0.98  # 98% uptime

        elif self.link_type == LinkType.LEO_SATELLITE:
            self.base_rtt = 35.0  # ms
            self.jitter_std = 10.0  # ms
            self.asymmetry_range = 10.0  # ms ± range
            self.base_availability = 0.95  # 95% uptime (handoffs, weather)

        elif self.link_type == LinkType.MICROWAVE:
            self.base_rtt = 7.0  # ms
            self.jitter_std = 1.0  # ms
            self.asymmetry_range = 0.5  # ms ± range (minimal)
            self.base_availability = 0.99  # 99% uptime

        elif self.link_type == LinkType.FIBER:
            self.base_rtt = 10.0  # ms (depends on distance)
            self.jitter_std = 0.5  # ms
            self.asymmetry_range = 0.1  # ms (nearly symmetric)
            self.base_availability = 0.999  # 99.9% uptime

    def update(self, dt: float, weather_factor: float = 1.0):
        """
        Update link state for time step.

        Args:
            dt: Time step in seconds
            weather_factor: Weather degradation factor (1.0 = normal, >1.0 = degraded)
        """
        # Check for random failures/recovery using failure_reasons system
        # This ensures power outages and other explicit failures are respected

        has_random_failure = 'random_failure' in self.failure_reasons
        has_weather_degradation = 'weather_degradation' in self.failure_reasons

        if has_random_failure:
            # Chance to recover from random failure
            if np.random.random() < 0.01:  # 1% chance per update
                self.remove_failure_reason('random_failure')
        else:
            # Chance to fail based on availability (only if no explicit failures)
            failure_prob = (1.0 - self.base_availability) * weather_factor * (dt / 3600.0)
            if np.random.random() < failure_prob:
                self.add_failure_reason('random_failure')
                return

        # Handle weather degradation (only if link is not already down)
        # Weather degradation changes state to DEGRADED (not DOWN)
        if self.state != LinkState.DOWN:
            if weather_factor > 1.5:
                if np.random.random() < 0.1:
                    self.state = LinkState.DEGRADED
            elif self.state == LinkState.DEGRADED:
                if np.random.random() < 0.2:
                    # Only recover if no failure reasons are keeping it down
                    if not self.failure_reasons:
                        self.state = LinkState.UP

        # Update delays with jitter and asymmetry
        if self.state != LinkState.DOWN:
            self._update_delays(weather_factor)

    def _update_delays(self, weather_factor: float = 1.0):
        """
        Update current delay values with jitter and asymmetry.

        Args:
            weather_factor: Multiplier for degraded conditions
        """
        # Add jitter (Gaussian noise)
        jitter = np.random.normal(0, self.jitter_std * weather_factor)

        # Add asymmetry (uplink/downlink difference)
        asymmetry = np.random.uniform(-self.asymmetry_range, self.asymmetry_range)

        # Calculate one-way delays
        half_rtt = (self.base_rtt + jitter) / 2.0
        self.current_uplink_delay = max(0.1, half_rtt + asymmetry / 2.0)
        self.current_downlink_delay = max(0.1, half_rtt - asymmetry / 2.0)
        self.current_rtt = self.current_uplink_delay + self.current_downlink_delay

        # Degraded state increases delays
        if self.state == LinkState.DEGRADED:
            self.current_uplink_delay *= 1.5
            self.current_downlink_delay *= 1.5
            self.current_rtt *= 1.5

    def measure_delay(self) -> Tuple[float, float, float]:
        """
        Measure current link delays.

        Returns:
            Tuple of (uplink_delay_ms, downlink_delay_ms, rtt_ms)
            Returns (0, 0, 0) if link is down
        """
        if self.state == LinkState.DOWN:
            return (0.0, 0.0, 0.0)
        return (self.current_uplink_delay, self.current_downlink_delay, self.current_rtt)

    def get_timing_uncertainty(self) -> float:
        """
        Get timing uncertainty for this link type.

        Uncertainty affects how well we can synchronize over this link.
        Includes jitter, asymmetry uncertainty, and queuing delays.

        Returns:
            Uncertainty in microseconds
        """
        if self.state == LinkState.DOWN:
            return float('inf')

        # Convert to microseconds and add components
        jitter_us = self.jitter_std * 1000.0
        asymmetry_us = self.asymmetry_range * 1000.0

        # Total uncertainty (RSS - root sum square)
        uncertainty = np.sqrt(jitter_us**2 + asymmetry_us**2)

        if self.state == LinkState.DEGRADED:
            uncertainty *= 2.0

        return uncertainty

    def is_available(self) -> bool:
        """Check if link is currently available."""
        return self.state != LinkState.DOWN

    def set_state(self, state: LinkState):
        """
        Manually set link state (for event injection).

        DEPRECATED: Use add_failure_reason() / remove_failure_reason() instead.
        This method is kept for backward compatibility but should not bypass
        the failure_reasons system.
        """
        # If setting to DOWN, add a generic failure reason
        if state == LinkState.DOWN:
            self.add_failure_reason('manual_failure')
        # If setting to UP, only allow if no failure reasons exist
        elif state == LinkState.UP and not self.failure_reasons:
            self.state = LinkState.UP
        # DEGRADED can be set directly (doesn't conflict with failure system)
        elif state == LinkState.DEGRADED:
            self.state = LinkState.DEGRADED

    def add_failure_reason(self, reason: str):
        """
        Add a reason for link failure.

        Args:
            reason: Failure reason (e.g., 'power_outage_source', 'link_failure_event')
        """
        self.failure_reasons.add(reason)
        if self.failure_reasons:
            self.state = LinkState.DOWN

    def remove_failure_reason(self, reason: str):
        """
        Remove a failure reason and restore link if no other failures exist.

        Args:
            reason: Failure reason to remove
        """
        self.failure_reasons.discard(reason)
        if not self.failure_reasons:
            self.state = LinkState.UP

    def has_failure_reason(self, reason: str) -> bool:
        """Check if link has a specific failure reason."""
        return reason in self.failure_reasons

    def get_status(self) -> dict:
        """Get link status information."""
        uplink, downlink, rtt = self.measure_delay()
        return {
            "type": self.link_type.value,
            "source": self.source_site,
            "destination": self.dest_site,
            "state": self.state.value,
            "available": self.is_available(),
            "uplink_delay_ms": uplink,
            "downlink_delay_ms": downlink,
            "rtt_ms": rtt,
            "timing_uncertainty_us": self.get_timing_uncertainty()
        }


# Extension points for more realistic models:
# - Detailed atmospheric modeling (rain fade, scintillation for satellite links)
# - Link budget calculations with fade margins
# - Multipath effects for microwave links
# - Congestion and queuing delay modeling
# - Seasonal and diurnal variations
# - Doppler effects for LEO satellites
