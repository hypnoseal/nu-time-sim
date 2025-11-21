"""
Event system for simulation.

Manages random and scheduled events like GNSS outages, link failures,
temperature variations, weather effects, and disaster events.
"""

import numpy as np
from typing import Dict, List, Optional, Tuple, Set
from dataclasses import dataclass
from enum import Enum

try:
    from .disaster_catalog import (
        DisasterType, DisasterDefinition, DISASTER_CATALOG,
        DEFAULT_ENABLED_DISASTERS, EDUCATION_MODE_DISASTERS
    )
    DISASTERS_AVAILABLE = True
except ImportError:
    DISASTERS_AVAILABLE = False
    DEFAULT_ENABLED_DISASTERS = []
    EDUCATION_MODE_DISASTERS = []


class EventType(Enum):
    """Types of simulation events."""
    GNSS_OUTAGE_START = "gnss_outage_start"
    GNSS_OUTAGE_END = "gnss_outage_end"
    LINK_FAILURE_START = "link_failure_start"
    LINK_FAILURE_END = "link_failure_end"
    TEMPERATURE_CHANGE = "temperature_change"
    WEATHER_STORM_START = "weather_storm_start"
    WEATHER_STORM_END = "weather_storm_end"
    POWER_OUTAGE_START = "power_outage_start"
    POWER_OUTAGE_END = "power_outage_end"
    EQUIPMENT_FAILURE_START = "equipment_failure_start"
    EQUIPMENT_FAILURE_END = "equipment_failure_end"
    DISASTER_EVENT_START = "disaster_event_start"
    DISASTER_EVENT_END = "disaster_event_end"


@dataclass
class Event:
    """Simulation event."""
    time: float
    event_type: EventType
    target: str
    data: Optional[dict] = None


class EventGenerator:
    """
    Generates random events based on probability parameters.

    Events include:
    - GNSS outages at sites
    - Communication link failures
    - Temperature variations
    - Weather effects (storms affecting satellite links)
    """

    def __init__(
        self,
        config: dict,
        education_mode: bool = False,
        war_mode: bool = False,
        enabled_disasters: Optional[List] = None
    ):
        """
        Initialize event generator.

        Args:
            config: Event configuration from parameters.yaml
            education_mode: If True, use more aggressive event parameters
            war_mode: If True, use extremely aggressive event parameters (overrides education_mode)
            enabled_disasters: List of DisasterType to enable (None = use defaults)
        """
        self.config = config
        self.education_mode = education_mode
        self.war_mode = war_mode
        self.active_events: Dict[Tuple[EventType, str], float] = {}

        if DISASTERS_AVAILABLE:
            if enabled_disasters is None:
                self.enabled_disasters = (
                    EDUCATION_MODE_DISASTERS if (education_mode or war_mode)
                    else DEFAULT_ENABLED_DISASTERS
                )
            else:
                self.enabled_disasters = enabled_disasters
        else:
            self.enabled_disasters = []

        self.active_disasters: Dict[str, DisasterType] = {}
        self.active_disaster_data: Dict[str, dict] = {}

    def generate_events(
        self,
        current_time: float,
        dt: float,
        site_names: List[str],
        link_names: List[str]
    ) -> List[Event]:
        """
        Generate events for current time step.

        Args:
            current_time: Current simulation time in seconds
            dt: Time step in seconds
            site_names: List of site names
            link_names: List of link identifiers

        Returns:
            List of events occurring in this time step
        """
        events = []

        events.extend(self._check_event_endings(current_time))

        if self.config.get('gnss_outages', {}).get('enabled', False):
            events.extend(self._generate_gnss_outages(current_time, dt, site_names))

        if self.config.get('link_failures', {}).get('enabled', False):
            events.extend(self._generate_link_failures(current_time, dt, link_names))

        if self.config.get('temperature_variations', {}).get('enabled', False):
            events.extend(self._generate_temperature_changes(current_time, dt, site_names))

        if self.config.get('weather_degradation', {}).get('enabled', False):
            events.extend(self._generate_weather_events(current_time, dt))

        disasters_config = self.config.get('disasters', {})
        disasters_enabled = disasters_config.get('enabled', True)
        if DISASTERS_AVAILABLE and self.enabled_disasters and disasters_enabled:
            events.extend(self._generate_disaster_events(current_time, dt, site_names, link_names))

        return events

    def _check_event_endings(self, current_time: float) -> List[Event]:
        """Check if any active events should end."""
        events = []
        ended_events = []

        for (event_type, target), end_time in self.active_events.items():
            if current_time >= end_time:
                if event_type == EventType.GNSS_OUTAGE_START:
                    events.append(Event(
                        time=current_time,
                        event_type=EventType.GNSS_OUTAGE_END,
                        target=target
                    ))
                elif event_type == EventType.LINK_FAILURE_START:
                    events.append(Event(
                        time=current_time,
                        event_type=EventType.LINK_FAILURE_END,
                        target=target
                    ))
                elif event_type == EventType.WEATHER_STORM_START:
                    events.append(Event(
                        time=current_time,
                        event_type=EventType.WEATHER_STORM_END,
                        target=target
                    ))
                elif event_type == EventType.DISASTER_EVENT_START:
                    event_data = self.active_disaster_data.get(target, {})
                    events.append(Event(
                        time=current_time,
                        event_type=EventType.DISASTER_EVENT_END,
                        target=target,
                        data=event_data
                    ))
                    if target in self.active_disasters:
                        del self.active_disasters[target]
                    if target in self.active_disaster_data:
                        del self.active_disaster_data[target]

                ended_events.append((event_type, target))

        for key in ended_events:
            del self.active_events[key]

        return events

    def _generate_gnss_outages(
        self,
        current_time: float,
        dt: float,
        site_names: List[str]
    ) -> List[Event]:
        """Generate GNSS outage events."""
        events = []
        config = self.config['gnss_outages']

        if self.war_mode:
            prob_per_hour = config.get('probability_per_hour_war', 0.50)
            mean_duration_min = config.get('mean_duration_minutes_war', 90)
        elif self.education_mode:
            prob_per_hour = config.get('probability_per_hour_education', 0.25)
            mean_duration_min = config.get('mean_duration_minutes_education', 45)
        else:
            prob_per_hour = config.get('probability_per_hour', 0.1)
            mean_duration_min = config.get('mean_duration_minutes', 15)

        for site in site_names:
            if (EventType.GNSS_OUTAGE_START, site) in self.active_events:
                continue

            prob = prob_per_hour * (dt / 3600.0)

            if np.random.random() < prob:
                duration = np.random.exponential(mean_duration_min * 60.0)
                end_time = current_time + duration

                events.append(Event(
                    time=current_time,
                    event_type=EventType.GNSS_OUTAGE_START,
                    target=site,
                    data={'duration_s': duration}
                ))

                self.active_events[(EventType.GNSS_OUTAGE_START, site)] = end_time

        return events

    def _generate_link_failures(
        self,
        current_time: float,
        dt: float,
        link_names: List[str]
    ) -> List[Event]:
        """Generate communication link failure events."""
        events = []
        config = self.config['link_failures']

        if self.war_mode:
            prob_per_hour = config.get('probability_per_hour_war', 0.40)
            mean_duration_min = config.get('mean_duration_minutes_war', 120)
        elif self.education_mode:
            prob_per_hour = config.get('probability_per_hour_education', 0.20)
            mean_duration_min = config.get('mean_duration_minutes_education', 60)
        else:
            prob_per_hour = config.get('probability_per_hour', 0.05)
            mean_duration_min = config.get('mean_duration_minutes', 30)

        for link in link_names:
            if (EventType.LINK_FAILURE_START, link) in self.active_events:
                continue

            prob = prob_per_hour * (dt / 3600.0)

            if np.random.random() < prob:
                duration = np.random.exponential(mean_duration_min * 60.0)
                end_time = current_time + duration

                events.append(Event(
                    time=current_time,
                    event_type=EventType.LINK_FAILURE_START,
                    target=link,
                    data={'duration_s': duration}
                ))

                self.active_events[(EventType.LINK_FAILURE_START, link)] = end_time

        return events

    def _generate_temperature_changes(
        self,
        current_time: float,
        dt: float,
        site_names: List[str]
    ) -> List[Event]:
        """Generate temperature variation events."""
        events = []
        config = self.config['temperature_variations']

        if self.war_mode:
            cold_prob = config.get('cold_snap_probability_war', 0.15)
            warm_prob = config.get('warm_spell_probability_war', 0.08)
        elif self.education_mode:
            cold_prob = config.get('cold_snap_probability_education', 0.15)
            warm_prob = config.get('warm_spell_probability_education', 0.08)
        else:
            cold_prob = config.get('cold_snap_probability', 0.05)
            warm_prob = config.get('warm_spell_probability', 0.02)

        for site in site_names:
            prob = (cold_prob + warm_prob) * (dt / 3600.0)

            if np.random.random() < prob:
                if np.random.random() < cold_prob / (cold_prob + warm_prob):
                    temp_change = np.random.uniform(-15, -5)
                else:
                    temp_change = np.random.uniform(5, 15)

                events.append(Event(
                    time=current_time,
                    event_type=EventType.TEMPERATURE_CHANGE,
                    target=site,
                    data={'temperature_change': temp_change}
                ))

        return events

    def _generate_weather_events(
        self,
        current_time: float,
        dt: float
    ) -> List[Event]:
        """Generate weather storm events that affect all satellite links."""
        events = []
        config = self.config['weather_degradation']

        if self.war_mode:
            storm_prob = config.get('storm_probability_per_hour_war', 0.08)
            duration_hours = config.get('storm_duration_hours_war', 8)
        elif self.education_mode:
            storm_prob = config.get('storm_probability_per_hour_education', 0.08)
            duration_hours = config.get('storm_duration_hours_education', 8)
        else:
            storm_prob = config.get('storm_probability_per_hour', 0.03)
            duration_hours = config.get('storm_duration_hours', 4)

        if (EventType.WEATHER_STORM_START, "global") not in self.active_events:
            prob = storm_prob * (dt / 3600.0)

            if np.random.random() < prob:
                duration = duration_hours * 3600.0
                end_time = current_time + duration

                events.append(Event(
                    time=current_time,
                    event_type=EventType.WEATHER_STORM_START,
                    target="global",
                    data={'duration_s': duration}
                ))

                self.active_events[(EventType.WEATHER_STORM_START, "global")] = end_time

        return events

    def is_storm_active(self) -> bool:
        """Check if a weather storm is currently active."""
        return (EventType.WEATHER_STORM_START, "global") in self.active_events

    def _generate_disaster_events(
        self,
        current_time: float,
        dt: float,
        site_names: List[str],
        link_names: List[str]
    ) -> List[Event]:
        """Generate disaster events from enabled disaster catalog."""
        events = []

        if not DISASTERS_AVAILABLE:
            return events

        for disaster_type in self.enabled_disasters:
            if disaster_type not in DISASTER_CATALOG:
                continue

            disaster_def = DISASTER_CATALOG[disaster_type]

            event_key = (EventType.DISASTER_EVENT_START, f"disaster_{disaster_type.value}")
            if event_key in self.active_events:
                continue

            disaster_config_key = disaster_type.value.replace('-', '_')
            disasters_config = self.config.get('disasters', {})

            if self.war_mode:
                prob_key = f"{disaster_config_key}_probability_per_day_war"
                base_prob_per_day = disasters_config.get(prob_key, None)
            elif self.education_mode:
                prob_key = f"{disaster_config_key}_probability_per_day_education"
                base_prob_per_day = disasters_config.get(prob_key, None)
            else:
                prob_key = f"{disaster_config_key}_probability_per_day"
                base_prob_per_day = disasters_config.get(prob_key, None)

            if base_prob_per_day is None:
                base_prob_per_day = disaster_def.probability_per_day
                if self.war_mode:
                    multiplier = disasters_config.get('probability_multiplier_war', 5.0)
                    base_prob_per_day *= multiplier
                elif self.education_mode:
                    multiplier = disasters_config.get('probability_multiplier_education', 2.0)
                    base_prob_per_day *= multiplier

            prob_per_second = base_prob_per_day / (24 * 3600)
            prob = prob_per_second * dt

            if np.random.random() < prob:
                duration_key_base = f"{disaster_config_key}_duration_hours"

                if self.war_mode:
                    duration_key = f"{duration_key_base}_war"
                    base_duration_hours = disasters_config.get(duration_key, None)
                elif self.education_mode:
                    duration_key = f"{duration_key_base}_education"
                    base_duration_hours = disasters_config.get(duration_key, None)
                else:
                    base_duration_hours = disasters_config.get(duration_key_base, None)

                if base_duration_hours is None:
                    base_duration_hours = disaster_def.typical_duration_hours

                duration_variation = np.random.uniform(0.7, 1.3)
                duration = base_duration_hours * 3600.0 * duration_variation
                end_time = current_time + duration

                event_data = {
                    'duration_s': duration,
                    'disaster_type': disaster_type.value,
                    'disaster_name': disaster_def.name,
                    'description': disaster_def.simple_description,
                    'severity': disaster_def.severity.value,
                    'affects_gnss': disaster_def.affects_gnss,
                    'affects_links': disaster_def.affects_links,
                    'affects_power': disaster_def.affects_power,
                    'affects_equipment': disaster_def.affects_equipment,
                    'affects_temperature': disaster_def.affects_temperature,
                }

                targets = []
                if disaster_def.affects_gnss or disaster_def.affects_power or disaster_def.affects_equipment:
                    if disaster_type in [DisasterType.SOLAR_STORM, DisasterType.BLIZZARD]:
                        targets = site_names
                    elif disaster_type == DisasterType.GPS_JAMMING:
                        sites_affected_key = f"{disaster_config_key}_sites_affected"
                        num_affected = disasters_config.get(sites_affected_key, disaster_def.targets_per_event)
                        num_affected = min(num_affected, len(site_names))
                        targets = list(np.random.choice(site_names, num_affected, replace=False))
                    else:
                        num_affected = min(np.random.randint(1, 4), len(site_names))
                        targets = list(np.random.choice(site_names, num_affected, replace=False))

                if disaster_def.affects_links:
                    if disaster_type == DisasterType.COMMS_JAMMING:
                        links_affected_key = f"{disaster_config_key}_links_affected"
                        num_affected = disasters_config.get(links_affected_key, disaster_def.targets_per_event)
                        num_affected = min(num_affected, len(link_names))
                        targets = list(np.random.choice(link_names, num_affected, replace=False))
                    elif not targets:
                        num_affected = min(np.random.randint(1, 3), len(link_names))
                        targets = list(np.random.choice(link_names, num_affected, replace=False))

                event_data['targets'] = targets

                events.append(Event(
                    time=current_time,
                    event_type=EventType.DISASTER_EVENT_START,
                    target=f"disaster_{disaster_type.value}",
                    data=event_data
                ))

                self.active_events[event_key] = end_time
                self.active_disasters[event_key[1]] = disaster_type
                self.active_disaster_data[event_key[1]] = event_data

        return events

    def get_active_disasters(self) -> List[dict]:
        """Get list of currently active disasters."""
        active = []
        for event_key, disaster_type in self.active_disasters.items():
            if disaster_type in DISASTER_CATALOG:
                disaster_def = DISASTER_CATALOG[disaster_type]
                active.append({
                    'type': disaster_type.value,
                    'name': disaster_def.name,
                    'description': disaster_def.simple_description,
                    'severity': disaster_def.severity.value
                })
        return active


# Extension points:
# - Scheduled events from configuration
# - Event correlation (outages tend to cluster)
# - Geographic patterns (storms affect regions)
# - Solar weather effects (geomagnetic storms)
# - Seasonal variations in event probability
