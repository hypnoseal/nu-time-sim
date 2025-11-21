"""
Clock synchronization models for timing simulation.

Implements simplified PTP and NTP synchronization protocols.
"""

import numpy as np
from enum import Enum
from typing import Optional
from .oscillator import Oscillator
from .link import CommunicationLink


class SyncProtocol(Enum):
    """Clock synchronization protocols."""
    NONE = "none"  # Free-running, no sync
    GNSS = "gnss"  # Direct GNSS synchronization
    PTP = "ptp"  # Precision Time Protocol
    NTP = "ntp"  # Network Time Protocol


class Clock:
    """
    Clock with synchronization capabilities.

    Combines an oscillator with network synchronization protocols.
    """

    def __init__(self, oscillator: Oscillator, name: str = "clock"):
        """
        Initialize clock.

        Args:
            oscillator: Underlying oscillator
            name: Clock identifier
        """
        self.oscillator = oscillator
        self.name = name
        self.sync_protocol = SyncProtocol.NONE
        self.reference_clock = None  # Reference for network sync
        self.sync_link = None  # Communication link to reference

        # Sync state
        self.last_sync_time = 0.0
        self.sync_interval = 1.0  # seconds between sync attempts
        self.time_since_sync = 0.0

    def update(self, dt: float, gnss_available: bool, temperature: float):
        """
        Update clock state.

        Args:
            dt: Time step in seconds
            gnss_available: Whether GNSS is available
            temperature: Current temperature in Celsius
        """
        # Update underlying oscillator
        self.oscillator.update(dt, gnss_available, temperature)

        # Track time since last sync
        self.time_since_sync += dt

        # Attempt synchronization if interval elapsed
        if self.time_since_sync >= self.sync_interval:
            self._attempt_sync(gnss_available)
            self.time_since_sync = 0.0

    def _attempt_sync(self, gnss_available: bool):
        """
        Attempt to synchronize clock based on configured protocol.

        Args:
            gnss_available: Whether GNSS is available
        """
        if self.sync_protocol == SyncProtocol.GNSS:
            self._sync_gnss(gnss_available)
        elif self.sync_protocol == SyncProtocol.PTP:
            self._sync_ptp()
        elif self.sync_protocol == SyncProtocol.NTP:
            self._sync_ntp()
        # NONE: no synchronization, free-running

    def _sync_gnss(self, gnss_available: bool):
        """
        Synchronize directly to GNSS.

        GNSS provides direct access to UTC with sub-microsecond accuracy
        when signal is available.

        Args:
            gnss_available: Whether GNSS signal is available
        """
        if not gnss_available:
            return

        # GNSS provides very accurate time reference
        # Assume receiver can discipline oscillator to <100ns when locked
        current_error = self.oscillator.get_time_error()

        # Apply correction with some measurement noise
        measurement_noise = np.random.normal(0, 0.05)  # ~50ns noise
        correction = current_error - measurement_noise

        self.oscillator.discipline(correction)

    def _sync_ptp(self):
        """
        Synchronize using Precision Time Protocol.

        PTP can achieve sub-microsecond accuracy on local networks with
        hardware timestamping support. Accuracy degrades over WAN links.
        """
        if self.reference_clock is None or self.sync_link is None:
            return

        if not self.sync_link.is_available():
            return

        # Get reference time
        reference_error = self.reference_clock.get_time_error()

        # Measure link delay (PTP uses timestamps to account for delay)
        uplink_delay, downlink_delay, rtt = self.sync_link.measure_delay()

        # PTP estimates one-way delay and compensates
        # Assumes symmetric delay (can be wrong with asymmetry!)
        estimated_delay = rtt / 2.0

        # Actual delay (unknown to protocol)
        actual_delay = (uplink_delay + downlink_delay) / 2.0

        # Delay estimation error due to asymmetry
        delay_error = (estimated_delay - actual_delay) * 1000.0  # Convert to μs

        # Get link uncertainty (jitter, etc.)
        link_uncertainty = self.sync_link.get_timing_uncertainty()

        # Calculate correction
        current_error = self.oscillator.get_time_error()

        # For local PTP (low latency), can achieve μs accuracy
        # For WAN PTP, limited by link characteristics
        if rtt < 20.0:  # Local network (< 20ms RTT)
            # Hardware timestamping assumption: ~100ns accuracy
            measurement_noise = np.random.normal(0, 0.1)
        else:
            # WAN: accuracy limited by link uncertainty
            measurement_noise = np.random.normal(0, link_uncertainty / 10.0)

        # Correction includes reference error, delay error, and noise
        correction = current_error - reference_error - delay_error + measurement_noise

        # Apply correction (PTP typically uses PI controller, we simplify)
        self.oscillator.discipline(correction * 0.8)  # Damped correction

    def _sync_ntp(self):
        """
        Synchronize using Network Time Protocol.

        NTP is less accurate than PTP, especially over high-latency links.
        Typical accuracy: 1-50ms over WAN, better on LAN.
        """
        if self.reference_clock is None or self.sync_link is None:
            return

        if not self.sync_link.is_available():
            return

        # Get reference time
        reference_error = self.reference_clock.get_time_error()

        # Measure round-trip time
        uplink_delay, downlink_delay, rtt = self.sync_link.measure_delay()

        # NTP assumes symmetric delay
        estimated_delay = rtt / 2.0
        actual_delay = (uplink_delay + downlink_delay) / 2.0
        delay_error = (estimated_delay - actual_delay) * 1000.0  # to μs

        # NTP has higher uncertainty than PTP
        link_uncertainty = self.sync_link.get_timing_uncertainty()
        measurement_noise = np.random.normal(0, link_uncertainty / 2.0)

        # Additional NTP processing delays and software timestamping
        ntp_overhead = np.random.normal(1000.0, 500.0)  # ~1ms overhead

        # Calculate correction
        current_error = self.oscillator.get_time_error()
        correction = current_error - reference_error - delay_error + measurement_noise + ntp_overhead

        # NTP uses more conservative corrections
        self.oscillator.discipline(correction * 0.5)

    def configure_sync(
        self,
        protocol: SyncProtocol,
        reference_clock: Optional['Clock'] = None,
        sync_link: Optional[CommunicationLink] = None,
        sync_interval: float = 1.0
    ):
        """
        Configure synchronization settings.

        Args:
            protocol: Synchronization protocol to use
            reference_clock: Reference clock for network sync
            sync_link: Communication link to reference
            sync_interval: Seconds between sync attempts
        """
        self.sync_protocol = protocol
        self.reference_clock = reference_clock
        self.sync_link = sync_link
        self.sync_interval = sync_interval

        if protocol in [SyncProtocol.PTP, SyncProtocol.NTP]:
            if reference_clock is None or sync_link is None:
                raise ValueError(f"{protocol} requires reference clock and link")

    def get_time_error(self) -> float:
        """
        Get current time error in microseconds.

        Returns:
            Time error relative to perfect UTC in microseconds
        """
        return self.oscillator.get_time_error()

    def get_status(self) -> dict:
        """Get clock status information."""
        status = {
            "name": self.name,
            "sync_protocol": self.sync_protocol.value,
            "time_error_us": self.get_time_error(),
            "time_error_ms": self.get_time_error() / 1000.0,
            "time_since_sync_s": self.time_since_sync,
            "oscillator": self.oscillator.get_status()
        }

        if self.reference_clock:
            status["reference"] = self.reference_clock.name

        if self.sync_link:
            status["link_available"] = self.sync_link.is_available()

        return status


# Extension points:
# - Full PTP state machine (LISTENING, SLAVE, MASTER, etc.)
# - PTP Boundary Clock and Transparent Clock models
# - NTP pool and multiple reference selection
# - Kalman filtering for optimal time/frequency estimation
# - Holdover mode transitions
# - Detection of time/frequency steps vs. slew adjustments
