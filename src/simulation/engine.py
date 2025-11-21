"""
Simulation engine for Nunavut timing synchronization.

Manages time-stepped simulation of sites, links, and timing strategies.
"""

import json
import yaml
import numpy as np
from typing import Dict, List, Optional, Tuple
from pathlib import Path

from ..models.site import Site
from ..models.oscillator import OscillatorType
from ..models.link import CommunicationLink, LinkType, LinkState
from .events import EventGenerator, Event, EventType
from ..analysis.metrics import MetricsCollector, SimulationMetrics


class SimulationEngine:
    """
    Main simulation engine.

    Loads configuration, creates sites and links, and runs time-stepped
    simulation with event handling.
    """

    def __init__(self, sites_config_path: str, params_config_path: str):
        """
        Initialize simulation engine.

        Args:
            sites_config_path: Path to sites.json
            params_config_path: Path to parameters.yaml
        """
        with open(sites_config_path, 'r') as f:
            self.sites_config = json.load(f)

        with open(params_config_path, 'r') as f:
            self.params_config = yaml.safe_load(f)

        self.current_time = 0.0
        self.time_step = self.params_config['simulation']['time_step_seconds']
        self.duration = self.params_config['simulation']['duration_hours'] * 3600.0
        self.time_multiplier = self.params_config['simulation'].get('time_multiplier', 1.0)

        self.education_mode = self.params_config['simulation'].get('education_mode', False)
        self.war_mode = self.params_config['simulation'].get('war_mode', False)
        self.oscillator_quality_variation = self.params_config['simulation'].get('oscillator_quality_variation', False)

        self.sites: Dict[str, Site] = {}
        self.links: Dict[str, CommunicationLink] = {}
        self._initialize_sites()
        self._initialize_links()

        self.event_generator = EventGenerator(
            self.params_config.get('events', {}),
            education_mode=self.education_mode,
            war_mode=self.war_mode
        )

        self.history: List[dict] = []
        self.current_strategy = "gnss_only"
        self.metrics_collector = MetricsCollector()
        self.simulation_metrics: Optional[SimulationMetrics] = None

    def _initialize_sites(self):
        """Create site objects from configuration."""
        for site_cfg in self.sites_config['sites']:
            osc_type_str = site_cfg['oscillator_type']
            osc_type = OscillatorType(osc_type_str)

            quality_factor = 1.0
            if self.oscillator_quality_variation:
                quality_factor = np.random.uniform(0.7, 1.3)  # ±30% variation

            site = Site(
                name=site_cfg['name'],
                site_type=site_cfg['type'],
                position=tuple(site_cfg['position']),
                oscillator_type=osc_type,
                initial_temperature=site_cfg.get('initial_temperature', -20.0),
                education_mode=self.education_mode,
                war_mode=self.war_mode,
                quality_factor=quality_factor
            )

            site.description = site_cfg.get('description', '')
            site.is_grandmaster = site_cfg.get('is_grandmaster', False)

            self.sites[site.name] = site

    def _initialize_links(self):
        """Create link objects from configuration."""
        for link_cfg in self.sites_config['links']:
            source = link_cfg['source']
            dest = link_cfg['destination']
            link_type_str = link_cfg['link_type']
            link_type = LinkType(link_type_str)

            link = CommunicationLink(
                link_type=link_type,
                source_site=source,
                dest_site=dest
            )

            if source in self.sites:
                self.sites[source].add_link(link)
            if dest in self.sites:
                self.sites[dest].add_link(link)

            link_key = f"{source}-{dest}"
            self.links[link_key] = link

    def set_timing_strategy(self, strategy: str):
        """
        Configure all sites with the specified timing strategy.

        Args:
            strategy: Strategy name (gnss_only, gnss_ptp, ntp_satellite, hybrid)
        """
        self.current_strategy = strategy

        if strategy == "gnss_only":
            for site in self.sites.values():
                site.configure_timing_strategy("gnss_only")

        elif strategy == "gnss_ptp":
            for site in self.sites.values():
                if site.is_grandmaster:
                    site.configure_timing_strategy("gnss_ptp")
                else:
                    grandmaster = self._find_reference_site(site, is_grandmaster=True)
                    if grandmaster:
                        link_key = self._find_link_key(site.name, grandmaster.name)
                        if link_key:
                            site.configure_timing_strategy(
                                "gnss_ptp",
                                reference_site=grandmaster,
                                link_to_reference=grandmaster.name
                            )
                    else:
                        site.configure_timing_strategy("gnss_only")

        elif strategy == "ntp_satellite":
            for site in self.sites.values():
                if site.is_grandmaster:
                    site.configure_timing_strategy("gnss_only")
                else:
                    reference = self._find_reference_site(site, is_grandmaster=True)
                    if reference:
                        link_key = self._find_link_key(site.name, reference.name)
                        if link_key:
                            site.configure_timing_strategy(
                                "ntp_satellite",
                                reference_site=reference,
                                link_to_reference=reference.name
                            )

        elif strategy == "hybrid":
            for site in self.sites.values():
                site.configure_timing_strategy("hybrid")

    def _find_reference_site(self, site: Site, is_grandmaster: bool = True) -> Optional[Site]:
        """Find a suitable reference site (with link connection)."""
        for other_name in site.links.keys():
            other_site = self.sites.get(other_name)
            if other_site and other_site.is_grandmaster == is_grandmaster:
                return other_site
        return None

    def _get_links_for_site(self, site_name: str) -> List[CommunicationLink]:
        """
        Get all links connected to a site.

        Args:
            site_name: Name of the site

        Returns:
            List of links where site is either source or destination
        """
        connected_links = []
        for link_key, link in self.links.items():
            if link.source_site == site_name or link.dest_site == site_name:
                connected_links.append(link)
        return connected_links

    def _find_link_key(self, site1: str, site2: str) -> Optional[str]:
        """Find link key for two sites (direction agnostic)."""
        key1 = f"{site1}-{site2}"
        key2 = f"{site2}-{site1}"

        if key1 in self.links:
            return site2  # Reference from site1's perspective
        elif key2 in self.links:
            return site2

        return None

    def step(self) -> dict:
        """
        Execute one simulation time step.

        Returns:
            Current simulation state
        """
        site_names = list(self.sites.keys())
        link_names = list(self.links.keys())

        events = self.event_generator.generate_events(
            self.current_time,
            self.time_step,
            site_names,
            link_names
        )

        self._process_events(events)

        for site in self.sites.values():
            site.update(self.time_step)

        weather_factor = 2.0 if self.event_generator.is_storm_active() else 1.0
        for link in self.links.values():
            link.update(self.time_step, weather_factor)

        self.current_time += self.time_step

        state = self.get_state()
        self.history.append(state)

        self.metrics_collector.collect_timestep(state)

        return state

    def _process_events(self, events: List[Event]):
        """Process simulation events."""
        for event in events:
            if event.event_type == EventType.GNSS_OUTAGE_START:
                if event.target in self.sites:
                    self.sites[event.target].set_gnss_availability(False)

            elif event.event_type == EventType.GNSS_OUTAGE_END:
                if event.target in self.sites:
                    self.sites[event.target].set_gnss_availability(True)

            elif event.event_type == EventType.LINK_FAILURE_START:
                if event.target in self.links:
                    self.links[event.target].add_failure_reason('link_failure_event')

            elif event.event_type == EventType.LINK_FAILURE_END:
                if event.target in self.links:
                    self.links[event.target].remove_failure_reason('link_failure_event')

            elif event.event_type == EventType.TEMPERATURE_CHANGE:
                if event.target in self.sites:
                    site = self.sites[event.target]
                    new_temp = site.temperature + event.data['temperature_change']
                    site.set_temperature(new_temp)

            elif event.event_type == EventType.DISASTER_EVENT_START:
                self._process_disaster_start(event)

            elif event.event_type == EventType.DISASTER_EVENT_END:
                self._process_disaster_end(event)

    def _process_disaster_start(self, event: Event):
        """Process disaster event start."""
        if not event.data:
            return

        targets = event.data.get('targets', [])
        affects_gnss = event.data.get('affects_gnss', False)
        affects_power = event.data.get('affects_power', False)
        affects_equipment = event.data.get('affects_equipment', False)
        affects_temperature = event.data.get('affects_temperature', False)

        for target in targets:
            if target not in self.sites:
                continue

            site = self.sites[target]

            if affects_power:
                site.set_power_status(False)

                connected_links = self._get_links_for_site(target)
                for link in connected_links:
                    if link.source_site == target:
                        link.add_failure_reason(f'power_outage_{target}_source')
                    if link.dest_site == target:
                        link.add_failure_reason(f'power_outage_{target}_dest')

            if affects_gnss and not affects_power:
                site.set_gnss_availability(False)

            if affects_equipment:
                degradation = np.random.uniform(2.0, 5.0)
                site.set_equipment_status(functional=True, degradation_factor=degradation)

            if affects_temperature:
                if 'extreme_cold' in event.data.get('disaster_type', ''):
                    new_temp = np.random.uniform(-55, -45)
                else:
                    new_temp = np.random.uniform(-10, 5)
                site.set_temperature(new_temp)

    def _process_disaster_end(self, event: Event):
        """Process disaster event end."""
        if not event.data:
            return

        targets = event.data.get('targets', [])

        for target in targets:
            if target not in self.sites:
                continue

            site = self.sites[target]

            site.set_power_status(True)
            site.set_gnss_availability(True)
            site.set_equipment_status(functional=True, degradation_factor=1.0)

            connected_links = self._get_links_for_site(target)
            for link in connected_links:
                link.remove_failure_reason(f'power_outage_{target}_source')
                link.remove_failure_reason(f'power_outage_{target}_dest')

    def run(self, strategy: str = "gnss_only") -> List[dict]:
        """
        Run complete simulation.

        Args:
            strategy: Timing strategy to use

        Returns:
            Complete simulation history
        """
        self.current_time = 0.0
        self.history = []
        self.metrics_collector = MetricsCollector()

        self.set_timing_strategy(strategy)

        num_steps = int(self.duration / self.time_step)

        for _ in range(num_steps):
            self.step()

        self.simulation_metrics = self.metrics_collector.calculate_metrics(
            strategy=strategy,
            education_mode=self.education_mode,
            time_multiplier=self.time_multiplier
        )

        return self.history

    def get_state(self) -> dict:
        """Get current simulation state."""
        sites_status = {name: site.get_status() for name, site in self.sites.items()}
        links_status = {name: link.get_status() for name, link in self.links.items()}

        return {
            'time': self.current_time,
            'time_hours': self.current_time / 3600.0,
            'strategy': self.current_strategy,
            'sites': sites_status,
            'links': links_status,
            'storm_active': self.event_generator.is_storm_active()
        }

    def get_metrics(self) -> dict:
        """Calculate summary metrics from current state."""
        if not self.sites:
            return {}

        time_errors = [abs(site.get_time_error()) for site in self.sites.values()]
        time_errors_ms = [e / 1000.0 for e in time_errors]

        gnss_locked = sum(1 for site in self.sites.values() if site.gnss_available)
        links_up = sum(1 for link in self.links.values() if link.is_available())

        threshold_ms = 1.0
        sites_in_spec = sum(1 for e in time_errors_ms if e < threshold_ms)

        return {
            'max_time_error_ms': max(time_errors_ms) if time_errors_ms else 0,
            'mean_time_error_ms': np.mean(time_errors_ms) if time_errors_ms else 0,
            'sites_in_spec': sites_in_spec,
            'sites_in_spec_percent': (sites_in_spec / len(self.sites)) * 100,
            'gnss_lock_percent': (gnss_locked / len(self.sites)) * 100,
            'link_availability_percent': (links_up / len(self.links)) * 100 if self.links else 100
        }


# Extension points:
# - Save/load simulation state for checkpointing
# - Parallel execution for parameter sweeps
# - Real-time mode for live demonstrations
# - Integration with external data sources
