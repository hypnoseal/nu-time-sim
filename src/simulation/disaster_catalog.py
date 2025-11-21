"""
Disaster and challenge event catalog for timing simulation.

Defines dramatic, educational events that demonstrate timing failure modes.
Each event has plain language descriptions suitable for non-technical audiences.
"""

from enum import Enum
from dataclasses import dataclass
from typing import Optional, List


class DisasterType(Enum):
    """Types of disaster events."""
    # Space Weather
    SOLAR_STORM = "solar_storm"
    IONOSPHERIC_SCINTILLATION = "ionospheric_scintillation"

    # Infrastructure Failures
    POWER_OUTAGE = "power_outage"
    GENERATOR_FAILURE = "generator_failure"
    EQUIPMENT_FAILURE = "equipment_failure"

    # Communication Failures
    SATELLITE_OUTAGE = "satellite_outage"
    MICROWAVE_ICE_BUILDUP = "microwave_ice_buildup"
    FIBER_CUT = "fiber_cut"

    # Environmental
    BLIZZARD = "blizzard"
    EXTREME_COLD = "extreme_cold"
    EQUIPMENT_OVERHEAT = "equipment_overheat"

    # Cascading Failures
    PRIMARY_SITE_DOWN = "primary_site_down"
    NETWORK_PARTITION = "network_partition"

    # Jamming (Deliberate Interference)
    GPS_JAMMING = "gps_jamming"
    COMMS_JAMMING = "comms_jamming"


class DisasterSeverity(Enum):
    """Severity levels for disasters."""
    MINOR = "minor"
    MODERATE = "moderate"
    SEVERE = "severe"
    CRITICAL = "critical"


@dataclass
class DisasterDefinition:
    """
    Definition of a disaster event.

    Contains all information needed to display, explain, and simulate the disaster.
    """
    disaster_type: DisasterType
    name: str  # User-friendly name
    simple_description: str  # Plain language explanation
    technical_description: str  # Technical details
    why_it_matters: str  # Impact explanation
    typical_duration_hours: float  # Mean duration
    severity: DisasterSeverity
    affects_gnss: bool  # Does it affect GNSS availability?
    affects_links: bool  # Does it affect communication links?
    affects_power: bool  # Does it cause power loss?
    affects_equipment: bool  # Does it cause equipment degradation?
    affects_temperature: bool  # Does it cause temperature changes?
    probability_per_day: float  # Base probability per day
    multi_target: bool = False  # Can affect multiple sites/links simultaneously
    targets_per_event: int = 1  # Number of sites/links affected per event


# Disaster catalog with all defined events
DISASTER_CATALOG = {
    DisasterType.SOLAR_STORM: DisasterDefinition(
        disaster_type=DisasterType.SOLAR_STORM,
        name="Solar Storm",
        simple_description="Powerful burst of energy from the sun disrupts GPS satellites",
        technical_description="Geomagnetic storm (G3-G5) causes GNSS signal degradation and loss of lock",
        why_it_matters="All sites lose GPS timing reference and must rely on their backup clocks",
        typical_duration_hours=12.0,
        severity=DisasterSeverity.SEVERE,
        affects_gnss=True,
        affects_links=False,
        affects_power=False,
        affects_equipment=False,
        affects_temperature=False,
        probability_per_day=0.05  # Rare but significant
    ),

    DisasterType.IONOSPHERIC_SCINTILLATION: DisasterDefinition(
        disaster_type=DisasterType.IONOSPHERIC_SCINTILLATION,
        name="Ionospheric Scintillation",
        simple_description="Atmospheric interference makes GPS signals unreliable",
        technical_description="High-latitude ionospheric scintillation causes GPS signal fading and cycle slips",
        why_it_matters="GPS clocks lose accuracy and may lose lock intermittently",
        typical_duration_hours=4.0,
        severity=DisasterSeverity.MODERATE,
        affects_gnss=True,
        affects_links=False,
        affects_power=False,
        affects_equipment=False,
        affects_temperature=False,
        probability_per_day=0.2  # More common at high latitudes
    ),

    DisasterType.POWER_OUTAGE: DisasterDefinition(
        disaster_type=DisasterType.POWER_OUTAGE,
        name="Power Outage",
        simple_description="Site loses all electrical power",
        technical_description="Total power loss - site goes offline until power restored",
        why_it_matters="Site cannot communicate or maintain timing until power returns",
        typical_duration_hours=6.0,
        severity=DisasterSeverity.CRITICAL,
        affects_gnss=True,  # Can't receive GNSS without power
        affects_links=True,  # Can't communicate
        affects_power=True,
        affects_equipment=True,
        affects_temperature=False,
        probability_per_day=0.1
    ),

    DisasterType.GENERATOR_FAILURE: DisasterDefinition(
        disaster_type=DisasterType.GENERATOR_FAILURE,
        name="Backup Generator Failure",
        simple_description="Emergency generator fails during power outage",
        technical_description="Backup power system failure extends outage duration",
        why_it_matters="Site remains offline longer than expected",
        typical_duration_hours=24.0,
        severity=DisasterSeverity.SEVERE,
        affects_gnss=True,
        affects_links=True,
        affects_power=True,
        affects_equipment=True,
        affects_temperature=False,
        probability_per_day=0.05
    ),

    DisasterType.EQUIPMENT_FAILURE: DisasterDefinition(
        disaster_type=DisasterType.EQUIPMENT_FAILURE,
        name="Equipment Failure",
        simple_description="Timing equipment malfunctions or breaks down",
        technical_description="Oscillator or clock circuit failure causes degraded performance",
        why_it_matters="Clock drifts much faster than normal until equipment is repaired",
        typical_duration_hours=48.0,  # Takes time to repair/replace
        severity=DisasterSeverity.MODERATE,
        affects_gnss=False,
        affects_links=False,
        affects_power=False,
        affects_equipment=True,
        affects_temperature=False,
        probability_per_day=0.02
    ),

    DisasterType.SATELLITE_OUTAGE: DisasterDefinition(
        disaster_type=DisasterType.SATELLITE_OUTAGE,
        name="Satellite Link Outage",
        simple_description="Communication satellite stops working",
        technical_description="GEO or LEO satellite failure or scheduled maintenance",
        why_it_matters="Sites lose network connection for timing synchronization",
        typical_duration_hours=8.0,
        severity=DisasterSeverity.MODERATE,
        affects_gnss=False,
        affects_links=True,
        affects_power=False,
        affects_equipment=False,
        affects_temperature=False,
        probability_per_day=0.1
    ),

    DisasterType.MICROWAVE_ICE_BUILDUP: DisasterDefinition(
        disaster_type=DisasterType.MICROWAVE_ICE_BUILDUP,
        name="Microwave Link Ice Buildup",
        simple_description="Ice forms on antennas, blocking radio signals",
        technical_description="Ice accumulation on microwave dishes causes signal attenuation",
        why_it_matters="Local communication links degrade gradually until dishes are cleared",
        typical_duration_hours=12.0,
        severity=DisasterSeverity.MINOR,
        affects_gnss=False,
        affects_links=True,
        affects_power=False,
        affects_equipment=False,
        affects_temperature=False,
        probability_per_day=0.3  # Common in Arctic winter
    ),

    DisasterType.FIBER_CUT: DisasterDefinition(
        disaster_type=DisasterType.FIBER_CUT,
        name="Fiber Cable Cut",
        simple_description="Underground fiber optic cable is accidentally cut",
        technical_description="Fiber optic cable damage causes total link failure",
        why_it_matters="Sites lose high-speed, low-latency timing connection",
        typical_duration_hours=72.0,  # Takes time to locate and repair
        severity=DisasterSeverity.SEVERE,
        affects_gnss=False,
        affects_links=True,
        affects_power=False,
        affects_equipment=False,
        affects_temperature=False,
        probability_per_day=0.01  # Rare but catastrophic
    ),

    DisasterType.BLIZZARD: DisasterDefinition(
        disaster_type=DisasterType.BLIZZARD,
        name="Blizzard",
        simple_description="Severe snowstorm affects multiple systems",
        technical_description="Blizzard conditions cause GNSS signal degradation and link issues",
        why_it_matters="Multiple sites affected simultaneously, cascading failures possible",
        typical_duration_hours=18.0,
        severity=DisasterSeverity.SEVERE,
        affects_gnss=True,  # Heavy snow affects GPS signals
        affects_links=True,  # Affects satellite and microwave links
        affects_power=False,
        affects_equipment=False,
        affects_temperature=True,  # Extreme cold
        probability_per_day=0.15  # Common in Arctic
    ),

    DisasterType.EXTREME_COLD: DisasterDefinition(
        disaster_type=DisasterType.EXTREME_COLD,
        name="Extreme Cold Snap",
        simple_description="Temperature drops to -45°C to -55°C, stressing equipment",
        technical_description="Extreme low temperatures (near coldest recorded) degrade oscillator performance",
        why_it_matters="Clocks drift faster due to temperature effects on oscillators",
        typical_duration_hours=24.0,
        severity=DisasterSeverity.MODERATE,
        affects_gnss=False,
        affects_links=False,
        affects_power=False,
        affects_equipment=True,  # Temperature affects oscillators
        affects_temperature=True,
        probability_per_day=0.1
    ),

    DisasterType.EQUIPMENT_OVERHEAT: DisasterDefinition(
        disaster_type=DisasterType.EQUIPMENT_OVERHEAT,
        name="Equipment Overheating",
        simple_description="Unusually warm weather causes equipment to overheat",
        technical_description="High temperatures exceed equipment operating specs",
        why_it_matters="Oscillators and electronics perform poorly in heat",
        typical_duration_hours=8.0,
        severity=DisasterSeverity.MINOR,
        affects_gnss=False,
        affects_links=False,
        affects_power=False,
        affects_equipment=True,
        affects_temperature=True,
        probability_per_day=0.05  # Rare in Arctic but possible
    ),

    DisasterType.PRIMARY_SITE_DOWN: DisasterDefinition(
        disaster_type=DisasterType.PRIMARY_SITE_DOWN,
        name="Primary Site Down",
        simple_description="Main timing reference site goes offline",
        technical_description="Grandmaster clock site failure forces failover to secondary",
        why_it_matters="Dependent sites must switch to backup timing sources",
        typical_duration_hours=12.0,
        severity=DisasterSeverity.CRITICAL,
        affects_gnss=True,  # Primary site loses GNSS
        affects_links=True,  # Can't serve other sites
        affects_power=True,
        affects_equipment=False,
        affects_temperature=False,
        probability_per_day=0.05
    ),

    DisasterType.NETWORK_PARTITION: DisasterDefinition(
        disaster_type=DisasterType.NETWORK_PARTITION,
        name="Network Partition",
        simple_description="Communication network splits into isolated groups",
        technical_description="Multiple simultaneous link failures cause network segmentation",
        why_it_matters="Sites in different partitions cannot synchronize with each other",
        typical_duration_hours=16.0,
        severity=DisasterSeverity.CRITICAL,
        affects_gnss=False,
        affects_links=True,  # Multiple links down
        affects_power=False,
        affects_equipment=False,
        affects_temperature=False,
        probability_per_day=0.03
    ),

    DisasterType.GPS_JAMMING: DisasterDefinition(
        disaster_type=DisasterType.GPS_JAMMING,
        name="GPS Jamming",
        simple_description="Deliberate interference blocks GPS signals at multiple sites",
        technical_description="RF jamming disrupts GNSS L1/L2 frequencies, preventing satellite lock",
        why_it_matters="Multiple sites lose GPS timing reference simultaneously in coordinated attack",
        typical_duration_hours=2.0,
        severity=DisasterSeverity.SEVERE,
        affects_gnss=True,
        affects_links=False,
        affects_power=False,
        affects_equipment=False,
        affects_temperature=False,
        probability_per_day=0.02,
        multi_target=True,
        targets_per_event=3
    ),

    DisasterType.COMMS_JAMMING: DisasterDefinition(
        disaster_type=DisasterType.COMMS_JAMMING,
        name="Communications Jamming",
        simple_description="Deliberate interference disrupts radio communication links",
        technical_description="Broadband RF jamming targets satellite and microwave link frequencies",
        why_it_matters="Multiple communication links fail simultaneously, isolating sites",
        typical_duration_hours=1.5,
        severity=DisasterSeverity.SEVERE,
        affects_gnss=False,
        affects_links=True,
        affects_power=False,
        affects_equipment=False,
        affects_temperature=False,
        probability_per_day=0.02,
        multi_target=True,
        targets_per_event=2
    ),
}


def get_disaster_by_type(disaster_type: DisasterType) -> DisasterDefinition:
    """Get disaster definition by type."""
    return DISASTER_CATALOG[disaster_type]


def get_all_disasters() -> List[DisasterDefinition]:
    """Get list of all disaster definitions."""
    return list(DISASTER_CATALOG.values())


def get_disasters_by_severity(severity: DisasterSeverity) -> List[DisasterDefinition]:
    """Get all disasters of a specific severity."""
    return [d for d in DISASTER_CATALOG.values() if d.severity == severity]


def get_enabled_disasters(enabled_types: List[DisasterType]) -> List[DisasterDefinition]:
    """Get disaster definitions for enabled types."""
    return [DISASTER_CATALOG[dt] for dt in enabled_types if dt in DISASTER_CATALOG]


DEFAULT_ENABLED_DISASTERS = [
    DisasterType.IONOSPHERIC_SCINTILLATION,
    DisasterType.BLIZZARD,
    DisasterType.EXTREME_COLD,
    DisasterType.MICROWAVE_ICE_BUILDUP,
    DisasterType.SATELLITE_OUTAGE,
]


EDUCATION_MODE_DISASTERS = [
    DisasterType.SOLAR_STORM,
    DisasterType.IONOSPHERIC_SCINTILLATION,
    DisasterType.POWER_OUTAGE,
    DisasterType.GENERATOR_FAILURE,
    DisasterType.EQUIPMENT_FAILURE,
    DisasterType.SATELLITE_OUTAGE,
    DisasterType.BLIZZARD,
    DisasterType.EXTREME_COLD,
    DisasterType.PRIMARY_SITE_DOWN,
    DisasterType.GPS_JAMMING,
    DisasterType.COMMS_JAMMING,
]
