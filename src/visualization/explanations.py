"""
Plain language explanations for timing simulation concepts.

Simple dictionary lookup system (no AI/LLM) providing non-technical
explanations for all metrics, terms, and concepts in the simulation.
"""

# Core timing concepts
TIMING_CONCEPTS = {
    "time_error": {
        "simple": "How far off a clock is from perfect time",
        "analogy": "Like your watch being a few seconds fast or slow",
        "why_matters": "Sensors and systems need accurate timestamps to coordinate properly",
        "typical_values": "<1ms is excellent, 1-10ms is acceptable, >10ms causes problems"
    },

    "time_sync": {
        "simple": "The process of adjusting a clock to match the correct time",
        "analogy": "Like checking your watch against an atomic clock and adjusting it",
        "why_matters": "Without sync, clocks drift apart and systems can't coordinate",
        "typical_values": "Sync happens every few seconds to every few minutes"
    },

    "clock_drift": {
        "simple": "How fast a clock runs too fast or too slow over time",
        "analogy": "Like a cheap watch that gains or loses a minute per day",
        "why_matters": "All clocks drift - the question is how much and how fast",
        "typical_values": "Good clocks drift microseconds per hour, poor ones drift milliseconds"
    },

    "holdover": {
        "simple": "When a clock keeps time on its own without GPS updates",
        "analogy": "Like a ship's clock when out of radio contact - it keeps running but may drift",
        "why_matters": "Shows how long a clock can stay accurate without external help",
        "typical_values": "Good clocks maintain <1ms accuracy for hours, poor ones drift immediately"
    }
}

# Oscillator types
OSCILLATOR_TYPES = {
    "gnss_disciplined": {
        "name": "GPS-Disciplined Clock",
        "simple": "A clock that constantly checks and adjusts itself using GPS satellites",
        "pros": "Extremely accurate when GPS signal is available",
        "cons": "Loses accuracy if GPS signal is blocked or unavailable",
        "typical_accuracy": "<1 microsecond per day when locked, drifts slowly without GPS",
        "analogy": "Like having a direct phone line to an atomic clock"
    },

    "ocxo": {
        "name": "Oven-Controlled Crystal Oscillator",
        "simple": "A high-quality crystal clock kept at constant temperature",
        "pros": "Very stable, works without GPS, good for backup timing",
        "cons": "More expensive, uses more power, slower than GPS",
        "typical_accuracy": "5-50 microseconds per day",
        "analogy": "Like a high-end mechanical watch - very good but not perfect"
    },

    "tcxo": {
        "name": "Temperature-Compensated Crystal",
        "simple": "A crystal clock that adjusts for temperature changes",
        "pros": "Affordable, works in extreme temperatures",
        "cons": "Drifts faster than better clocks, needs frequent updates",
        "typical_accuracy": "1 millisecond per day",
        "analogy": "Like a decent quartz watch - good enough for many uses"
    },

    "crystal": {
        "name": "Basic Crystal Oscillator",
        "simple": "A simple, inexpensive crystal clock",
        "pros": "Very cheap, low power",
        "cons": "Drifts quickly, needs constant updates",
        "typical_accuracy": "10-100 milliseconds per day",
        "analogy": "Like a cheap clock radio - fine if you reset it regularly"
    }
}

# Communication link types
LINK_TYPES = {
    "geo_satellite": {
        "name": "Geostationary Satellite Link",
        "simple": "Communication through a satellite 35,000 km above Earth",
        "pros": "Wide coverage, always available",
        "cons": "High delay (550ms round trip), signal can vary",
        "timing_challenges": "Long delay and asymmetry make precise timing difficult",
        "analogy": "Like calling someone on the moon - long delay but reliable"
    },

    "leo_satellite": {
        "name": "Low Earth Orbit Satellite",
        "simple": "Communication through satellites much closer to Earth",
        "pros": "Lower delay (35ms), better for timing",
        "cons": "Satellites move, need multiple satellites for coverage",
        "timing_challenges": "Moderate delay, some asymmetry",
        "analogy": "Like calling someone in another country - noticeable delay but workable"
    },

    "microwave": {
        "name": "Terrestrial Microwave Link",
        "simple": "Line-of-sight radio communication between towers",
        "pros": "Low delay, symmetric, good for timing",
        "cons": "Weather affects signal, ice can block antennas",
        "timing_challenges": "Usually excellent, but ice buildup in Arctic winter",
        "analogy": "Like talking on walkie-talkies - fast but weather matters"
    },

    "fiber": {
        "name": "Fiber Optic Cable",
        "simple": "Communication through underground glass cables",
        "pros": "Very low delay, symmetric, reliable, excellent for timing",
        "cons": "Expensive to install, can be cut by construction",
        "timing_challenges": "Minimal - best option when available",
        "analogy": "Like a direct wired phone line - fast and reliable"
    }
}

# Timing strategies
TIMING_STRATEGIES = {
    "gnss_only": {
        "name": "GPS Only",
        "simple": "Each site gets time directly from GPS satellites",
        "how_it_works": "Every site has a GPS receiver and synchronizes independently",
        "advantages": "Simple, no network coordination needed, very accurate when working",
        "disadvantages": "Fails if GPS is blocked or unavailable",
        "best_for": "Areas with reliable GPS coverage and good backup clocks"
    },

    "gnss_ptp": {
        "name": "GPS + Precision Time Protocol",
        "simple": "Main sites use GPS, others sync to them over the network",
        "how_it_works": "A few sites with GPS act as timing sources for nearby sites",
        "advantages": "Fewer GPS receivers needed, network provides backup",
        "disadvantages": "Depends on network reliability, can't sync faster than network delay",
        "best_for": "Sites connected by good networks where not all need GPS"
    },

    "ntp_satellite": {
        "name": "Network Time Protocol over Satellite",
        "simple": "Sites exchange time messages over satellite links",
        "how_it_works": "Sites send timing packets back and forth to calculate offset",
        "advantages": "Works without GPS, uses existing satellite links",
        "disadvantages": "Satellite delay makes timing less accurate (usually 1-10ms)",
        "best_for": "Remote sites without GPS but with satellite communication"
    },

    "hybrid": {
        "name": "Hybrid GPS + Network",
        "simple": "Uses GPS primarily, network timing as backup and sanity check",
        "how_it_works": "GPS provides main timing, network confirms it's working correctly",
        "advantages": "Redundancy - if GPS fails, network provides backup",
        "disadvantages": "More complex, requires both GPS and network",
        "best_for": "Critical sites that need maximum reliability"
    }
}

# Events and disasters
EVENT_EXPLANATIONS = {
    "gnss_outage": {
        "what": "GPS signal lost or blocked",
        "causes": "Solar storms, atmospheric conditions, equipment failure, signal blocking",
        "immediate_effect": "Clock must keep time on its own using backup oscillator",
        "recovery": "Accuracy degrades until GPS signal returns",
        "severity": "Depends on oscillator quality and outage duration"
    },

    "power_outage": {
        "what": "Site loses electrical power",
        "causes": "Grid failure, generator failure, weather damage to power lines",
        "immediate_effect": "Site completely offline - no timing, no communication",
        "recovery": "Must resync everything when power restored",
        "severity": "Critical - total loss of function"
    },

    "equipment_failure": {
        "what": "Timing equipment malfunctions",
        "causes": "Component failure, overheating, age, vibration",
        "immediate_effect": "Clock drifts much faster than normal",
        "recovery": "Requires repair or replacement",
        "severity": "Moderate to severe depending on backup systems"
    },

    "link_failure": {
        "what": "Communication link stops working",
        "causes": "Satellite outage, antenna icing, cable cut, equipment failure",
        "immediate_effect": "Can't sync over network, must use local timing",
        "recovery": "Site isolated until link restored",
        "severity": "Moderate if GPS available, severe if GPS also lost"
    },

    "solar_storm": {
        "what": "Burst of energy from the sun disrupts GPS satellites",
        "causes": "Solar flares and coronal mass ejections",
        "immediate_effect": "GPS unavailable across wide area, all sites in holdover",
        "recovery": "Can last hours to days, sites drift during outage",
        "severity": "Severe - affects everyone simultaneously"
    },

    "blizzard": {
        "what": "Severe snowstorm affects multiple systems",
        "causes": "Arctic weather systems",
        "immediate_effect": "GPS signals weakened, ice on antennas, possible power issues",
        "recovery": "Clears when storm passes, may need manual antenna cleaning",
        "severity": "Severe - multiple simultaneous problems"
    }
}

# Metrics explanations
METRICS = {
    "max_time_error": {
        "simple": "The worst timing error across all sites",
        "units": "milliseconds (ms)",
        "good_value": "<1ms",
        "concerning_value": ">10ms",
        "what_to_do": "Values >10ms indicate serious problems - check for outages"
    },

    "mean_time_error": {
        "simple": "Average timing error across all sites",
        "units": "milliseconds (ms)",
        "good_value": "<0.5ms",
        "concerning_value": ">5ms",
        "what_to_do": "Rising average suggests widespread issues"
    },

    "sites_in_spec": {
        "simple": "How many sites meet the accuracy requirement",
        "units": "count and percentage",
        "good_value": "100% (all sites)",
        "concerning_value": "<80%",
        "what_to_do": "Low percentage means timing problems affecting multiple sites"
    },

    "gnss_lock": {
        "simple": "How many sites have GPS signal",
        "units": "percentage",
        "good_value": "100%",
        "concerning_value": "<50%",
        "what_to_do": "Low percentage suggests GPS outage or blocking"
    },

    "link_availability": {
        "simple": "How many communication links are working",
        "units": "percentage",
        "good_value": "100%",
        "concerning_value": "<80%",
        "what_to_do": "Multiple link failures suggest network or weather problems"
    }
}

# Status indicators
STATUS_INDICATORS = {
    "power_icon": {
        "symbol": "⚡",
        "green": "Site has power",
        "red": "Site has lost power - completely offline"
    },

    "gnss_icon": {
        "symbol": "✓/✗",
        "green": "GPS signal available",
        "red": "No GPS signal - clock in holdover mode"
    },

    "equipment_icon": {
        "symbol": "⚙",
        "green": "Equipment operating normally",
        "orange": "Equipment degraded - clock drifting faster than normal"
    }
}

# Color coding
COLOR_MEANINGS = {
    "green_circle": "Timing is good (<1ms error) - site is synchronized properly",
    "orange_circle": "Timing is moderate (1-10ms error) - acceptable but not ideal",
    "red_circle": "Timing is poor (>10ms error) - accuracy problems",
    "black_x": "Power outage - site is completely offline",
    "purple_triangle": "Equipment failure - hardware is malfunctioning"
}

# Education mode
EDUCATION_MODE = {
    "what": "A mode that makes timing problems more visible and dramatic",
    "how": "Increases oscillator drift by 5x and makes outages more frequent and longer",
    "purpose": "Helps demonstrate timing concepts by making failures easier to see",
    "when_to_use": "For learning and presentations - shows what can go wrong",
    "production_vs_education": "Production mode uses realistic parameters, education mode exaggerates problems"
}

# Time multiplier
TIME_MULTIPLIER = {
    "1x": "Real-time simulation - 1 second simulated per 1 second real time",
    "10x": "10 seconds simulated per 1 second real - see hours of operation in minutes",
    "100x": "100 seconds simulated per 1 second real - see days in minutes",
    "1000x": "1000 seconds simulated per 1 second real - see weeks quickly"
}

# Why timing matters
WHY_TIMING_MATTERS = {
    "general": "Accurate timing is critical for coordinating distributed systems",

    "environmental_monitoring": {
        "why": "Sensors at different locations need synchronized timestamps",
        "example": "Tracking animal migration requires knowing exact times animals were detected",
        "consequences": "Bad timing means you can't tell which animal went where or how fast"
    },

    "marine_monitoring": {
        "why": "Buoys and sensors measure ocean conditions over time",
        "example": "Tracking tide changes or ice movement",
        "consequences": "Wrong timestamps make data useless for predictions"
    },

    "radar_systems": {
        "why": "Radar requires precise timing to calculate distances",
        "example": "Determining how far away an aircraft or ship is",
        "consequences": "Poor timing creates errors in distance and speed calculations"
    },

    "power_grids": {
        "why": "Generators must be perfectly synchronized to avoid damage",
        "example": "Multiple power sources feeding the same grid",
        "consequences": "Bad timing can destroy expensive equipment"
    },

    "telecommunications": {
        "why": "Networks need synchronized clocks for data transmission",
        "example": "Coordinating when to send and receive data packets",
        "consequences": "Poor timing causes data loss and communication failures"
    },

    "navigation": {
        "why": "GPS and positioning systems depend on precise timing",
        "example": "Calculating position from satellite signals",
        "consequences": "Timing errors translate directly to position errors"
    }
}

def get_explanation(category: str, key: str, field: str = None) -> str:
    """
    Get plain language explanation.

    Args:
        category: Category of explanation (e.g., 'timing_concepts', 'metrics')
        key: Specific item to explain
        field: Optional specific field (e.g., 'simple', 'analogy')

    Returns:
        Explanation text or "No explanation available"
    """
    # Map category names to dictionaries
    categories = {
        'timing_concepts': TIMING_CONCEPTS,
        'oscillator_types': OSCILLATOR_TYPES,
        'link_types': LINK_TYPES,
        'timing_strategies': TIMING_STRATEGIES,
        'events': EVENT_EXPLANATIONS,
        'metrics': METRICS,
        'status': STATUS_INDICATORS,
        'colors': COLOR_MEANINGS,
        'education_mode': EDUCATION_MODE,
        'time_multiplier': TIME_MULTIPLIER,
        'why_matters': WHY_TIMING_MATTERS
    }

    if category not in categories:
        return "No explanation available"

    cat_dict = categories[category]

    if key not in cat_dict:
        return "No explanation available"

    item = cat_dict[key]

    # If field specified and exists, return that field
    if field and isinstance(item, dict) and field in item:
        return item[field]

    # Otherwise return the whole thing or first field
    if isinstance(item, dict):
        # Return the 'simple' field if it exists, otherwise first field
        if 'simple' in item:
            return item['simple']
        elif 'what' in item:
            return item['what']
        else:
            return str(next(iter(item.values())))

    return str(item)

def get_metric_tooltip(metric_name: str) -> str:
    """Get tooltip text for a metric."""
    if metric_name in METRICS:
        metric = METRICS[metric_name]
        parts = [metric['simple']]
        if 'good_value' in metric:
            parts.append(f"Good: {metric['good_value']}")
        if 'concerning_value' in metric:
            parts.append(f"Concerning: {metric['concerning_value']}")
        return " | ".join(parts)
    return ""

def get_status_narrative(state: dict) -> str:
    """
    Generate plain language narrative about current state.

    Args:
        state: Current simulation state dictionary

    Returns:
        Plain language description of what's happening
    """
    narratives = []

    # Get site and link data
    sites = state.get('sites', {})
    links = state.get('links', {})
    active_events = state.get('active_events', [])

    total_sites = len(sites)
    total_links = len(links)

    # Count site issues by severity
    no_power = sum(1 for s in sites.values() if not s.get('power_available', True))
    no_gnss = sum(1 for s in sites.values() if not s.get('gnss_available', True))
    degraded_equipment = sum(1 for s in sites.values() if s.get('equipment_degradation_factor', 1.0) > 1.5)

    # Count timing issues
    poor_timing = sum(1 for s in sites.values() if s.get('time_error_category') == 'poor')  # >5ms
    moderate_timing = sum(1 for s in sites.values() if s.get('time_error_category') == 'moderate')  # 1-5ms
    good_timing = sum(1 for s in sites.values() if s.get('time_error_category') == 'good')  # <1ms

    # Count link issues
    links_down = sum(1 for link in links.values() if link.get('state') == 'DOWN')
    links_degraded = sum(1 for link in links.values() if link.get('state') == 'DEGRADED')
    links_up = sum(1 for link in links.values() if link.get('state') == 'UP')

    # Count active disasters
    active_disasters = len([e for e in active_events if e.get('type') in [
        'power_outage', 'generator_failure', 'equipment_failure',
        'solar_storm', 'blizzard', 'gps_jamming', 'comms_jamming'
    ]])

    # CRITICAL issues (highest priority)
    if no_power > 0:
        if no_power == 1:
            narratives.append("🔴 CRITICAL: 1 site offline (no power)")
        else:
            narratives.append(f"🔴 CRITICAL: {no_power} sites offline (no power)")

    # SEVERE issues
    if poor_timing > 0:
        narratives.append(f"🔴 SEVERE: {poor_timing}/{total_sites} site(s) with poor timing (>5ms error)")

    if links_down > 0:
        if links_down == total_links:
            narratives.append(f"🔴 SEVERE: All communication links down")
        else:
            narratives.append(f"🔴 {links_down}/{total_links} link(s) down")

    # WARNINGS (moderate issues)
    if no_gnss > 0:
        if no_gnss == total_sites:
            narratives.append("⚠️ WARNING: All sites lost GPS - running on holdover")
        elif no_gnss > total_sites // 2:
            narratives.append(f"⚠️ WARNING: {no_gnss}/{total_sites} sites lost GPS")
        else:
            narratives.append(f"⚠️ {no_gnss}/{total_sites} site(s) without GPS")

    if moderate_timing > 0:
        narratives.append(f"⚠️ {moderate_timing}/{total_sites} site(s) with moderate timing errors (1-5ms)")

    if links_degraded > 0:
        narratives.append(f"⚠️ {links_degraded}/{total_links} link(s) degraded")

    if degraded_equipment > 0:
        narratives.append(f"⚠️ {degraded_equipment}/{total_sites} site(s) with equipment issues")

    # Active disasters
    if active_disasters > 0:
        narratives.append(f"⚠️ {active_disasters} active disaster(s)")

    # If NO issues at all
    if not narratives:
        if good_timing == total_sites and links_up == total_links:
            narratives.append("✅ EXCELLENT: All systems optimal - all sites <1ms, all links up")
        elif good_timing == total_sites:
            narratives.append("✅ GOOD: All sites synchronized <1ms")
        elif moderate_timing == 0 and poor_timing == 0:
            narratives.append("✅ ACCEPTABLE: Timing within acceptable limits")
        else:
            narratives.append("✅ OPERATIONAL: Systems functioning")

    return " • ".join(narratives)
