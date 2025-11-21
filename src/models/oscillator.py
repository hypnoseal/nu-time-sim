"""
Oscillator models for timing simulation.

Models different oscillator types with realistic drift and holdover characteristics.
Temperature effects and aging can be added for more realistic simulations.
"""

import numpy as np
from enum import Enum
from typing import Optional


class OscillatorType(Enum):
    """Types of oscillators with different stability characteristics."""
    GNSS_DISCIPLINED = "gnss_disciplined"
    OCXO = "ocxo"  # Oven-Controlled Crystal Oscillator
    TCXO = "tcxo"  # Temperature-Compensated Crystal Oscillator
    CRYSTAL = "crystal"  # Basic crystal oscillator


class Oscillator:
    """
    Base oscillator model with drift, holdover, and temperature sensitivity.

    Time error accumulates based on:
    - Base stability (Allan deviation)
    - Temperature variations
    - Time since last discipline/sync
    - GNSS lock status (for GNSS-disciplined oscillators)
    """

    def __init__(
        self,
        osc_type: OscillatorType,
        initial_offset: float = 0.0,
        temperature: float = -20.0,
        education_mode: bool = False,
        war_mode: bool = False,
        quality_factor: float = 1.0
    ):
        """
        Initialize oscillator.

        Args:
            osc_type: Type of oscillator
            initial_offset: Initial time offset in microseconds
            temperature: Initial temperature in Celsius
            education_mode: If True, use more aggressive drift for demonstration
            war_mode: If True, use extremely aggressive drift for stress testing
            quality_factor: Oscillator quality multiplier (0.5-2.0, default 1.0)
        """
        self.osc_type = osc_type
        self.time_offset = initial_offset  # microseconds
        self.temperature = temperature  # Celsius
        self.gnss_locked = False
        self.time_since_discipline = 0.0  # seconds
        self.education_mode = education_mode
        self.war_mode = war_mode
        self.quality_factor = max(0.5, min(2.0, quality_factor))  # Clamp to reasonable range

        # Set oscillator-specific parameters
        self._set_parameters()

    def _set_parameters(self):
        """Set stability parameters based on oscillator type."""
        # Base parameters (production mode)
        if self.osc_type == OscillatorType.GNSS_DISCIPLINED:
            # When locked: <1μs/day, in holdover: 1μs @ 1hr, 10μs @ 1day, 100μs @ 1week
            self.locked_stability = 1e-6  # μs/s when locked to GNSS
            self.holdover_1hr = 1.0  # μs after 1 hour
            self.holdover_1day = 10.0  # μs after 1 day
            self.holdover_1week = 100.0  # μs after 1 week
            self.temp_coefficient = 1e-9  # Very stable, minimal temp dependence

        elif self.osc_type == OscillatorType.OCXO:
            # 5μs @ 1hr, 50μs @ 1day, 500μs @ 1week
            self.locked_stability = 5e-6  # μs/s nominal
            self.holdover_1hr = 5.0
            self.holdover_1day = 50.0
            self.holdover_1week = 500.0
            self.temp_coefficient = 1e-8  # Temperature controlled

        elif self.osc_type == OscillatorType.TCXO:
            # ~1ms/day typical
            self.locked_stability = 1e-2  # μs/s
            self.holdover_1hr = 42.0  # ~1ms/day = 42μs/hr
            self.holdover_1day = 1000.0
            self.holdover_1week = 7000.0
            self.temp_coefficient = 1e-7  # Compensated but still affected

        else:  # CRYSTAL
            # 10-100ms/day drift
            self.locked_stability = 0.5  # μs/s (mid-range)
            self.holdover_1hr = 2100.0  # ~50ms/day = 2.1ms/hr
            self.holdover_1day = 50000.0
            self.holdover_1week = 350000.0
            self.temp_coefficient = 1e-6  # Highly temperature sensitive

        # Apply education mode or war mode multipliers (makes drift more visible)
        if self.war_mode:
            war_multiplier = 10.0  # 10x worse performance for extreme stress testing
            self.locked_stability *= war_multiplier
            self.holdover_1hr *= war_multiplier
            self.holdover_1day *= war_multiplier
            self.holdover_1week *= war_multiplier
            self.temp_coefficient *= war_multiplier
        elif self.education_mode:
            education_multiplier = 5.0  # 5x worse performance for demonstration
            self.locked_stability *= education_multiplier
            self.holdover_1hr *= education_multiplier
            self.holdover_1day *= education_multiplier
            self.holdover_1week *= education_multiplier
            self.temp_coefficient *= education_multiplier

        # Apply quality factor (individual oscillator variation)
        self.locked_stability *= self.quality_factor
        self.holdover_1hr *= self.quality_factor
        self.holdover_1day *= self.quality_factor
        self.holdover_1week *= self.quality_factor
        self.temp_coefficient *= self.quality_factor

    def update(self, dt: float, gnss_available: bool, temperature: float):
        """
        Update oscillator state for time step.

        Args:
            dt: Time step in seconds
            gnss_available: Whether GNSS signal is available (for GNSS-disciplined)
            temperature: Current temperature in Celsius
        """
        self.temperature = temperature

        # Update GNSS lock status
        if self.osc_type == OscillatorType.GNSS_DISCIPLINED:
            if gnss_available:
                self.gnss_locked = True
                self.time_since_discipline = 0.0
            else:
                self.gnss_locked = False
                self.time_since_discipline += dt
        else:
            # Other oscillators are never "locked"
            self.gnss_locked = False
            self.time_since_discipline += dt

        # Calculate drift for this time step
        drift = self._calculate_drift(dt)
        self.time_offset += drift

    def _calculate_drift(self, dt: float) -> float:
        """
        Calculate time drift over interval dt.

        Uses logarithmic interpolation between holdover points for realistic behavior.
        Adds temperature-dependent drift.

        Args:
            dt: Time interval in seconds

        Returns:
            Drift in microseconds
        """
        if self.gnss_locked and self.osc_type == OscillatorType.GNSS_DISCIPLINED:
            # When locked, minimal drift
            base_drift = self.locked_stability * dt
        else:
            # In holdover or free-running: interpolate between holdover points
            hours = self.time_since_discipline / 3600.0

            # Logarithmic interpolation for realistic holdover behavior
            if hours < 1.0:
                # 0 to 1 hour
                drift_rate = self.holdover_1hr / 3600.0  # μs/s
            elif hours < 24.0:
                # 1 to 24 hours: logarithmic interpolation
                t = np.log(hours) / np.log(24.0)
                drift_1hr_to_1day = np.interp(t, [0, 1], [self.holdover_1hr, self.holdover_1day])
                drift_rate = drift_1hr_to_1day / (hours * 3600.0)
            elif hours < 168.0:  # 7 days
                # 1 to 7 days
                t = np.log(hours / 24.0) / np.log(7.0)
                drift_1day_to_1week = np.interp(t, [0, 1], [self.holdover_1day, self.holdover_1week])
                drift_rate = drift_1day_to_1week / (hours * 3600.0)
            else:
                # Beyond 1 week: use 1-week rate
                drift_rate = self.holdover_1week / (168.0 * 3600.0)

            base_drift = drift_rate * dt

        # Add temperature-dependent drift
        # Assume optimal temp is -20°C for cold climate, drift increases with deviation
        temp_deviation = abs(self.temperature - (-20.0))
        temp_drift = self.temp_coefficient * temp_deviation * dt * 1e6  # Convert to μs

        # Add small random component for realism
        noise = np.random.normal(0, 0.01 * base_drift)

        return base_drift + temp_drift + noise

    def discipline(self, correction: float):
        """
        Apply a timing correction (from network sync or GNSS).

        Args:
            correction: Correction to apply in microseconds
        """
        self.time_offset -= correction
        self.time_since_discipline = 0.0

    def get_time_error(self) -> float:
        """
        Get current time error relative to perfect UTC.

        Returns:
            Time error in microseconds
        """
        return self.time_offset

    def get_status(self) -> dict:
        """Get oscillator status information."""
        return {
            "type": self.osc_type.value,
            "time_offset_us": self.time_offset,
            "temperature_c": self.temperature,
            "gnss_locked": self.gnss_locked,
            "time_since_discipline_s": self.time_since_discipline,
            "time_since_discipline_hr": self.time_since_discipline / 3600.0,
            "education_mode": self.education_mode,
            "quality_factor": self.quality_factor
        }


# Extension point: More sophisticated models could include:
# - Aging effects (frequency drift over months/years)
# - Detailed Allan deviation curves
# - Vibration sensitivity
# - More complex temperature response (quadratic, hysteresis)
# - Phase noise characteristics
