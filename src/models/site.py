"""
Site model representing a location with timing equipment.

A site has:
- Geographic location
- Local clock with oscillator
- GNSS availability
- Network connectivity via links
- Environmental conditions
"""

from typing import Dict, List, Optional, Tuple
from .oscillator import Oscillator, OscillatorType
from .clock import Clock, SyncProtocol
from .link import CommunicationLink


class Site:
    """
    Represents a site with timing equipment and connectivity.

    Examples: community hub, buoy, radar station, power plant, airport.
    """

    def __init__(
        self,
        name: str,
        site_type: str,
        position: Tuple[float, float],
        oscillator_type: OscillatorType,
        initial_temperature: float = -20.0,
        education_mode: bool = False,
        war_mode: bool = False,
        quality_factor: float = 1.0
    ):
        """
        Initialize site.

        Args:
            name: Site identifier
            site_type: Type of site (hub, buoy, radar, power, airport, etc.)
            position: (x, y) coordinates in schematic space
            oscillator_type: Type of oscillator at this site
            initial_temperature: Initial temperature in Celsius
            education_mode: Enable education mode for more visible drift
            war_mode: Enable war mode for extreme stress testing
            quality_factor: Oscillator quality multiplier (0.5-2.0)
        """
        self.name = name
        self.site_type = site_type
        self.position = position
        self.temperature = initial_temperature

        self.oscillator = Oscillator(
            oscillator_type,
            temperature=initial_temperature,
            education_mode=education_mode,
            war_mode=war_mode,
            quality_factor=quality_factor
        )
        self.clock = Clock(self.oscillator, name=f"{name}_clock")

        self.links: Dict[str, CommunicationLink] = {}

        self.gnss_available = True
        self.gnss_outage_probability = 0.01

        self.power_available = True
        self.equipment_functional = True
        self.equipment_degradation_factor = 1.0

        self.description = ""
        self.is_grandmaster = False

    def add_link(self, link: CommunicationLink):
        """
        Add a communication link from this site to another.

        Args:
            link: Communication link
        """
        dest = link.dest_site if link.source_site == self.name else link.source_site
        self.links[dest] = link

    def update(self, dt: float):
        """
        Update site state for time step.

        Args:
            dt: Time step in seconds
        """
        if not self.power_available:
            self.clock.oscillator.update(dt, False, self.temperature)
            return

        effective_gnss_available = (
            self.gnss_available and
            self.power_available and
            self.equipment_functional
        )

        if not self.equipment_functional or self.equipment_degradation_factor > 1.0:
            original_quality = self.oscillator.quality_factor
            self.oscillator.quality_factor *= self.equipment_degradation_factor

        self.clock.update(dt, effective_gnss_available, self.temperature)

        if not self.equipment_functional or self.equipment_degradation_factor > 1.0:
            self.oscillator.quality_factor = original_quality

        weather_factor = 1.0
        if self.temperature < -40.0 or self.temperature > 20.0:
            weather_factor = 1.5

        for link in self.links.values():
            link.update(dt, weather_factor)

    def configure_timing_strategy(
        self,
        strategy: str,
        reference_site: Optional['Site'] = None,
        link_to_reference: Optional[str] = None
    ):
        """
        Configure timing synchronization strategy for this site.

        Args:
            strategy: Strategy name (gnss_only, gnss_ptp, ntp_satellite, hybrid)
            reference_site: Reference site for network sync
            link_to_reference: Name of link to use for sync
        """
        if strategy == "gnss_only":
            self.clock.configure_sync(SyncProtocol.GNSS)

        elif strategy == "gnss_ptp":
            if self.is_grandmaster:
                self.clock.configure_sync(SyncProtocol.GNSS)
            else:
                if reference_site and link_to_reference:
                    link = self.links.get(link_to_reference)
                    if link:
                        self.clock.configure_sync(
                            SyncProtocol.PTP,
                            reference_clock=reference_site.clock,
                            sync_link=link,
                            sync_interval=1.0
                        )

        elif strategy == "ntp_satellite":
            if reference_site and link_to_reference:
                link = self.links.get(link_to_reference)
                if link:
                    self.clock.configure_sync(
                        SyncProtocol.NTP,
                        reference_clock=reference_site.clock,
                        sync_link=link,
                        sync_interval=10.0
                    )

        elif strategy == "hybrid":
            self.clock.configure_sync(SyncProtocol.GNSS)

        else:
            self.clock.configure_sync(SyncProtocol.NONE)

    def set_gnss_availability(self, available: bool):
        """
        Set GNSS availability at this site.

        Args:
            available: Whether GNSS is available
        """
        self.gnss_available = available

    def set_temperature(self, temperature: float):
        """
        Set environmental temperature with realistic Nunavut bounds.

        Args:
            temperature: Temperature in Celsius

        Note:
            Temperature is clamped to realistic Nunavut range:
            - Minimum: -55°C (extreme Arctic cold snap)
            - Maximum: +30°C (warmest summer day)
        """
        self.temperature = max(-55.0, min(30.0, temperature))

    def set_power_status(self, available: bool):
        """
        Set power availability at this site.

        Args:
            available: Whether power is available
        """
        self.power_available = available
        if not available:
            self.gnss_available = False

    def set_equipment_status(self, functional: bool, degradation_factor: float = 1.0):
        """
        Set equipment functionality and degradation level.

        Args:
            functional: Whether equipment is working
            degradation_factor: Degradation multiplier (1.0 = normal, >1.0 = worse)
        """
        self.equipment_functional = functional
        self.equipment_degradation_factor = max(1.0, degradation_factor)

    def get_time_error(self) -> float:
        """
        Get current time error in microseconds.

        Returns:
            Time error relative to perfect UTC
        """
        return self.clock.get_time_error()

    def get_time_error_category(self) -> str:
        """
        Categorize time error for visualization.

        Returns:
            Category: 'good' (<1ms), 'moderate' (1-10ms), 'poor' (>10ms)
        """
        error_ms = abs(self.get_time_error()) / 1000.0
        if error_ms < 1.0:
            return "good"
        elif error_ms < 10.0:
            return "moderate"
        else:
            return "poor"

    def get_status(self) -> dict:
        """Get comprehensive site status."""
        time_error_us = self.get_time_error()
        time_error_ms = time_error_us / 1000.0

        links_status = {}
        for dest, link in self.links.items():
            links_status[dest] = link.get_status()

        status = {
            "name": self.name,
            "type": self.site_type,
            "position": self.position,
            "temperature_c": self.temperature,
            "gnss_available": self.gnss_available,
            "power_available": self.power_available,
            "equipment_functional": self.equipment_functional,
            "equipment_degradation_factor": self.equipment_degradation_factor,
            "time_error_us": time_error_us,
            "time_error_ms": time_error_ms,
            "time_error_category": self.get_time_error_category(),
            "is_grandmaster": self.is_grandmaster,
            "clock": self.clock.get_status(),
            "links": links_status
        }

        return status

    def __repr__(self) -> str:
        error_ms = self.get_time_error() / 1000.0
        return (f"Site(name={self.name}, type={self.site_type}, "
                f"error={error_ms:.3f}ms, gnss={self.gnss_available})")


# Extension points:
# - Power consumption modeling
# - Equipment redundancy and failover
# - Antenna visibility and multipath for GNSS
# - Local sensor/actuator loads requiring precise timing
# - Cost modeling for different equipment configurations
