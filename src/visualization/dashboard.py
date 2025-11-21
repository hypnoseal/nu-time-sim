"""
Interactive Dash dashboard for Nunavut timing simulation.

Provides 2D map visualization with playback controls and metrics display.
"""

import dash
from dash import dcc, html, Input, Output, State
import plotly.graph_objects as go
import numpy as np
from pathlib import Path
import sys

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent.parent))

from src.simulation.engine import SimulationEngine
from src.utils.geography import interpolate_path
from src.visualization.explanations import (
    get_explanation, get_metric_tooltip, get_status_narrative, METRICS,
    TIMING_CONCEPTS, OSCILLATOR_TYPES, LINK_TYPES, TIMING_STRATEGIES,
    EVENT_EXPLANATIONS, WHY_TIMING_MATTERS
)


class Dashboard:
    """Interactive dashboard for timing simulation."""

    def __init__(self, sites_config: str, params_config: str):
        """
        Initialize dashboard.

        Args:
            sites_config: Path to sites.json
            params_config: Path to parameters.yaml
        """
        # Store config paths for reinitialization
        self.sites_config_path = sites_config
        self.params_config_path = params_config

        self.engine = SimulationEngine(sites_config, params_config)

        # Run initial simulation
        self.run_simulation("gnss_only")

        # Create Dash app
        self.app = dash.Dash(__name__)
        self.app.title = "Nunavut Timing Simulator"

        # Setup layout
        self._create_layout()

        # Setup callbacks
        self._setup_callbacks()

    def run_simulation(self, strategy: str):
        """Run simulation with given strategy."""
        self.engine.run(strategy)
        self.current_step = 0
        self.max_steps = len(self.engine.history) - 1

        # Build event log from history
        self.event_log = self._build_event_log()

    def _build_event_log(self):
        """Build event log from simulation history."""
        events = []

        # Scan through history looking for changes that indicate events
        for i, state in enumerate(self.engine.history):
            time_hours = state['time_hours']

            # Check for GNSS outages
            for site_name, site_status in state['sites'].items():
                if not site_status['gnss_available']:
                    # Check if this is a new outage
                    if i == 0 or self.engine.history[i-1]['sites'][site_name]['gnss_available']:
                        events.append({
                            'time': time_hours,
                            'type': 'gnss_outage',
                            'severity': 'warning',
                            'message': f"GNSS outage at {site_name}"
                        })

            # Check for power outages
            for site_name, site_status in state['sites'].items():
                if not site_status.get('power_available', True):
                    if i == 0 or self.engine.history[i-1]['sites'][site_name].get('power_available', True):
                        events.append({
                            'time': time_hours,
                            'type': 'power_outage',
                            'severity': 'critical',
                            'message': f"Power outage at {site_name}"
                        })

            # Check for link failures
            for link_name, link_status in state['links'].items():
                if not link_status['available']:
                    if i == 0 or self.engine.history[i-1]['links'][link_name]['available']:
                        events.append({
                            'time': time_hours,
                            'type': 'link_failure',
                            'severity': 'warning',
                            'message': f"Link failure: {link_name}"
                        })

        return events

    def _create_layout(self):
        """Create dashboard layout."""
        self.app.layout = html.Div([
            html.H1("Nunavut Timing Synchronization Simulator",
                   style={'textAlign': 'center', 'marginBottom': 20}),

            html.Div([
                # Left panel: Map
                html.Div([
                    dcc.Graph(
                        id='map-graph',
                        style={'height': '700px'},
                        config={'displayModeBar': False}
                    )
                ], style={'width': '65%', 'display': 'inline-block', 'verticalAlign': 'top'}),

                # Right panel: Controls and metrics
                html.Div([
                    # Simulation mode controls
                    html.Div([
                        html.H3("Simulation Settings"),
                        html.Div([
                            html.Div([
                                html.Label("Education Mode (More Visible Failures)",
                                         style={'fontWeight': 'bold'}),
                                html.Span(" ℹ️", title=get_explanation('education_mode', 'what'),
                                        style={'cursor': 'help', 'marginLeft': '5px'})
                            ]),
                            dcc.Checklist(
                                id='education-mode-toggle',
                                options=[{'label': ' Enable', 'value': 'enabled'}],
                                value=[],
                                style={'marginBottom': 10}
                            ),
                            html.P(get_explanation('education_mode', 'purpose'),
                                 style={'fontSize': '11px', 'color': '#666', 'marginTop': '5px', 'marginBottom': '10px'}),

                            html.Div([
                                html.Label("War Mode (Extreme Stress Testing)",
                                         style={'fontWeight': 'bold'}),
                                html.Span(" ⚠️", title="Extreme failure mode: 50% GNSS outages, 40% link failures, 10x worse oscillator drift",
                                        style={'cursor': 'help', 'marginLeft': '5px', 'color': '#dc3545'})
                            ]),
                            dcc.Checklist(
                                id='war-mode-toggle',
                                options=[{'label': ' Enable', 'value': 'enabled'}],
                                value=[],
                                style={'marginBottom': 10}
                            ),
                            html.P("Turns up the heat with very frequent connection failures, power outages, equipment issues, and GPS failures for extreme stress testing.",
                                 style={'fontSize': '11px', 'color': '#dc3545', 'marginTop': '5px', 'marginBottom': '10px'}),
                            html.Label("Simulation Speed", style={'fontWeight': 'bold'}),
                            dcc.Dropdown(
                                id='time-speed-dropdown',
                                options=[
                                    {'label': '1x (Real-time)', 'value': 1.0},
                                    {'label': '10x (Fast)', 'value': 10.0},
                                    {'label': '100x (Very Fast)', 'value': 100.0},
                                    {'label': '1000x (Ultra Fast)', 'value': 1000.0}
                                ],
                                value=1.0,
                                style={'marginBottom': 10}
                            ),
                            html.Div(id='speed-indicator',
                                   style={'fontSize': '12px', 'color': '#666', 'marginBottom': 15})
                        ])
                    ], style={'marginBottom': 20, 'padding': '10px',
                             'backgroundColor': '#f9f9f9', 'borderRadius': '5px'}),

                    # Disaster event selection
                    html.Div([
                        html.H3("Challenge Events", style={'marginBottom': 10}),
                        html.P("Select which disaster scenarios can occur during simulation:",
                              style={'fontSize': '12px', 'color': '#666', 'marginBottom': 10}),
                        dcc.Checklist(
                            id='disaster-selection',
                            options=[
                                {'label': ' Solar Storm (Severe)', 'value': 'solar_storm'},
                                {'label': ' Ionospheric Scintillation (Moderate)', 'value': 'ionospheric_scintillation'},
                                {'label': ' Power Outage (Critical)', 'value': 'power_outage'},
                                {'label': ' Equipment Failure (Moderate)', 'value': 'equipment_failure'},
                                {'label': ' Satellite Link Outage (Moderate)', 'value': 'satellite_outage'},
                                {'label': ' Blizzard (Severe)', 'value': 'blizzard'},
                                {'label': ' Extreme Cold (Moderate)', 'value': 'extreme_cold'},
                                {'label': ' Microwave Ice Buildup (Minor)', 'value': 'microwave_ice_buildup'},
                            ],
                            value=['ionospheric_scintillation', 'blizzard', 'extreme_cold', 'satellite_outage'],
                            style={'fontSize': '13px'},
                            labelStyle={'display': 'block', 'marginBottom': '5px'}
                        ),
                    ], style={'marginBottom': 20, 'padding': '10px',
                             'backgroundColor': '#fff3cd', 'borderRadius': '5px',
                             'border': '1px solid #ffc107'}),

                    # Timing strategy selector
                    html.Div([
                        html.H3("Timing Strategy"),
                        dcc.Dropdown(
                            id='strategy-dropdown',
                            options=[
                                {'label': 'GNSS Only', 'value': 'gnss_only'},
                                {'label': 'GNSS + PTP', 'value': 'gnss_ptp'},
                                {'label': 'NTP over Satellite', 'value': 'ntp_satellite'},
                                {'label': 'Hybrid', 'value': 'hybrid'}
                            ],
                            value='gnss_only',
                            style={'marginBottom': 20}
                        )
                    ]),

                    # Playback controls
                    html.Div([
                        html.H3("Playback"),
                        html.Button('Play', id='play-button', n_clicks=0,
                                  style={'marginRight': 10}),
                        html.Button('Pause', id='pause-button', n_clicks=0,
                                  style={'marginRight': 10}),
                        html.Button('Reset', id='reset-button', n_clicks=0),
                        html.Div(id='play-state', style={'display': 'none'}, children='paused'),
                        dcc.Interval(id='interval-component', interval=200, n_intervals=0,
                                   disabled=True),
                    ], style={'marginTop': 20, 'marginBottom': 20}),

                    # Time slider
                    html.Div([
                        html.Label("Simulation Time"),
                        dcc.Slider(
                            id='time-slider',
                            min=0,
                            max=100,
                            value=0,
                            marks={},
                            tooltip={"placement": "bottom", "always_visible": False}
                        ),
                        html.Div(id='time-display', style={'textAlign': 'center',
                                                          'marginTop': 10})
                    ], style={'marginBottom': 30}),

                    # Status narrative
                    html.Div([
                        html.H3("Status Summary"),
                        html.Div(
                            id='status-narrative',
                            style={
                                'padding': '10px',
                                'backgroundColor': '#e7f3ff',
                                'borderRadius': '5px',
                                'fontSize': '13px',
                                'lineHeight': '1.6'
                            }
                        )
                    ], style={'marginTop': 20}),

                    # Metrics panel
                    html.Div([
                        html.Div([
                            html.H3("Metrics", style={'display': 'inline-block'}),
                            html.Span(" ℹ️", title="Hover over metrics for explanations",
                                    style={'cursor': 'help', 'marginLeft': '5px'})
                        ]),
                        html.Div(id='metrics-panel')
                    ], style={'marginTop': 20}),

                    # Site details
                    html.Div([
                        html.H3("Site Status"),
                        html.Div(id='site-details')
                    ], style={'marginTop': 20}),

                    # Event log
                    html.Div([
                        html.H3("Event Log", style={'marginBottom': 10}),
                        html.Div(
                            id='event-log',
                            style={
                                'maxHeight': '200px',
                                'overflowY': 'auto',
                                'fontSize': '12px',
                                'backgroundColor': '#f8f9fa',
                                'padding': '10px',
                                'borderRadius': '5px',
                                'border': '1px solid #dee2e6'
                            }
                        )
                    ], style={'marginTop': 20}),

                    # Glossary panel
                    html.Div([
                        html.Div([
                            html.H3("Glossary & Reference", style={'display': 'inline-block', 'marginBottom': 10}),
                            html.Span(" 📖", style={'fontSize': '18px', 'marginLeft': '5px'})
                        ]),
                        html.Button(
                            'Show/Hide Glossary',
                            id='glossary-toggle-button',
                            n_clicks=0,
                            style={
                                'marginBottom': '10px',
                                'padding': '8px 15px',
                                'backgroundColor': '#007bff',
                                'color': 'white',
                                'border': 'none',
                                'borderRadius': '4px',
                                'cursor': 'pointer'
                            }
                        ),
                        html.Div(
                            id='glossary-panel',
                            children=self._create_glossary_content(),
                            style={
                                'display': 'none',  # Hidden by default
                                'maxHeight': '400px',
                                'overflowY': 'auto',
                                'fontSize': '12px',
                                'backgroundColor': '#f8f9fa',
                                'padding': '15px',
                                'borderRadius': '5px',
                                'border': '1px solid #dee2e6',
                                'marginTop': '10px'
                            }
                        )
                    ], style={'marginTop': 20}),

                    # Summary Report panel
                    html.Div([
                        html.Div([
                            html.H3("Simulation Report", style={'display': 'inline-block', 'marginBottom': 10}),
                            html.Span(" 📊", style={'fontSize': '18px', 'marginLeft': '5px'})
                        ]),
                        html.Button(
                            'Generate Summary Report',
                            id='report-button',
                            n_clicks=0,
                            style={
                                'marginBottom': '10px',
                                'padding': '8px 15px',
                                'backgroundColor': '#28a745',
                                'color': 'white',
                                'border': 'none',
                                'borderRadius': '4px',
                                'cursor': 'pointer',
                                'fontWeight': 'bold'
                            }
                        ),
                        html.Div(
                            id='report-panel',
                            style={'marginTop': '10px'}
                        ),
                        html.Div(
                            id='report-charts',
                            style={'marginTop': '10px'}
                        )
                    ], style={'marginTop': 20})

                ], style={'width': '33%', 'display': 'inline-block',
                         'verticalAlign': 'top', 'padding': '20px'})
            ]),

            # Legend
            html.Div([
                html.H4("Status Legend"),
                html.Div([
                    html.Div([
                        html.Strong("Timing Accuracy: "),
                        html.Span("● ", style={'color': 'green', 'fontSize': 16}),
                        html.Span("Good (<1ms) "),
                        html.Span("● ", style={'color': 'orange', 'fontSize': 16}),
                        html.Span("Moderate (1-10ms) "),
                        html.Span("● ", style={'color': 'red', 'fontSize': 16}),
                        html.Span("Poor (>10ms)")
                    ], style={'marginBottom': '8px'}),
                    html.Div([
                        html.Strong("Failures: "),
                        html.Span("✕ ", style={'color': 'black', 'fontSize': 16, 'fontWeight': 'bold'}),
                        html.Span("Power Outage "),
                        html.Span("▲ ", style={'color': 'purple', 'fontSize': 16}),
                        html.Span("Equipment Degraded")
                    ], style={'marginBottom': '8px'}),
                    html.Div([
                        html.Strong("Site Indicators: "),
                        html.Span("⚡Power "),
                        html.Span("✓/✗ GNSS "),
                        html.Span("⚙Equipment")
                    ])
                ])
            ], style={'textAlign': 'center', 'marginTop': 20, 'padding': '15px',
                     'backgroundColor': '#f8f9fa', 'borderRadius': '5px'})
        ])

    def _create_glossary_content(self):
        """Create glossary panel content with organized explanations."""
        sections = []

        # Timing Concepts section
        sections.append(html.Div([
            html.H4("⏱️ Core Timing Concepts", style={'color': '#007bff', 'marginTop': '10px'}),
            html.Div([
                self._create_glossary_item(key, data)
                for key, data in TIMING_CONCEPTS.items()
            ])
        ]))

        # Oscillator Types section
        sections.append(html.Div([
            html.H4("🔧 Oscillator Types", style={'color': '#28a745', 'marginTop': '15px'}),
            html.Div([
                self._create_glossary_item(key, data, show_field='name')
                for key, data in OSCILLATOR_TYPES.items()
            ])
        ]))

        # Link Types section
        sections.append(html.Div([
            html.H4("📡 Communication Links", style={'color': '#17a2b8', 'marginTop': '15px'}),
            html.Div([
                self._create_glossary_item(key, data, show_field='name')
                for key, data in LINK_TYPES.items()
            ])
        ]))

        # Timing Strategies section
        sections.append(html.Div([
            html.H4("🎯 Timing Strategies", style={'color': '#6f42c1', 'marginTop': '15px'}),
            html.Div([
                self._create_glossary_item(key, data, show_field='name')
                for key, data in TIMING_STRATEGIES.items()
            ])
        ]))

        # Disaster Events section
        sections.append(html.Div([
            html.H4("⚠️ Challenge Events", style={'color': '#dc3545', 'marginTop': '15px'}),
            html.Div([
                self._create_glossary_item(key, data)
                for key, data in EVENT_EXPLANATIONS.items()
            ])
        ]))

        # Why Timing Matters section
        sections.append(html.Div([
            html.H4("💡 Why Timing Matters", style={'color': '#fd7e14', 'marginTop': '15px'}),
            html.Div([
                self._create_glossary_item(key, data, is_why_matters=True)
                for key, data in WHY_TIMING_MATTERS.items() if key != 'general'
            ])
        ]))

        return html.Div(sections)

    def _create_glossary_item(self, key: str, data: dict, show_field: str = None, is_why_matters: bool = False):
        """Create a single glossary entry."""
        # Format the key as a title
        title = key.replace('_', ' ').title()

        # Use specific field as title if provided
        if show_field and show_field in data:
            title = data[show_field]

        # Build content based on data structure
        content_parts = []

        if isinstance(data, dict):
            # For 'why_matters' entries, show different fields
            if is_why_matters:
                if 'why' in data:
                    content_parts.append(html.Div([
                        html.Strong("Why: "),
                        html.Span(data['why'])
                    ], style={'marginBottom': '3px'}))
                if 'example' in data:
                    content_parts.append(html.Div([
                        html.Strong("Example: "),
                        html.Span(data['example'])
                    ], style={'marginBottom': '3px'}))
                if 'consequences' in data:
                    content_parts.append(html.Div([
                        html.Strong("Consequences: "),
                        html.Span(data['consequences'])
                    ], style={'marginBottom': '3px'}))
            else:
                # For other entries, show simple/what field first
                if 'simple' in data:
                    content_parts.append(html.Div(data['simple'],
                                                  style={'fontWeight': '500', 'marginBottom': '5px'}))
                elif 'what' in data:
                    content_parts.append(html.Div(data['what'],
                                                  style={'fontWeight': '500', 'marginBottom': '5px'}))

                # Add other relevant fields
                field_order = ['analogy', 'pros', 'cons', 'why_matters', 'typical_values',
                              'typical_accuracy', 'causes', 'immediate_effect', 'recovery',
                              'severity', 'how_it_works', 'advantages', 'disadvantages']

                for field in field_order:
                    if field in data and field not in ['simple', 'what', 'name']:
                        content_parts.append(html.Div([
                            html.Strong(f"{field.replace('_', ' ').title()}: "),
                            html.Span(str(data[field]))
                        ], style={'fontSize': '11px', 'color': '#555', 'marginBottom': '3px'}))
        else:
            content_parts.append(html.Div(str(data)))

        return html.Div([
            html.Div(title, style={'fontWeight': 'bold', 'color': '#333', 'marginTop': '8px'}),
            html.Div(content_parts, style={'marginLeft': '10px', 'marginBottom': '8px'})
        ])

    def _setup_callbacks(self):
        """Setup Dash callbacks."""

        # Glossary toggle callback
        @self.app.callback(
            Output('glossary-panel', 'style'),
            Input('glossary-toggle-button', 'n_clicks'),
            State('glossary-panel', 'style')
        )
        def toggle_glossary(n_clicks, current_style):
            if n_clicks is None or n_clicks == 0:
                # Keep hidden initially
                current_style['display'] = 'none'
                return current_style

            # Toggle visibility
            if current_style['display'] == 'none':
                current_style['display'] = 'block'
            else:
                current_style['display'] = 'none'
            return current_style

        # Summary report generation callback
        @self.app.callback(
            [Output('report-panel', 'children'),
             Output('report-charts', 'children')],
            Input('report-button', 'n_clicks')
        )
        def generate_summary_report(n_clicks):
            if n_clicks is None or n_clicks == 0:
                return "", ""

            # Get metrics from engine
            if not hasattr(self.engine, 'simulation_metrics') or self.engine.simulation_metrics is None:
                return html.Div("No metrics available. Run simulation first.",
                               style={'color': '#dc3545', 'fontStyle': 'italic'}), ""

            metrics = self.engine.simulation_metrics

            # Create summary text
            from src.analysis.metrics import format_metrics_summary
            summary_text = format_metrics_summary(metrics)

            # Create summary display
            summary_div = html.Div([
                html.H4("Summary Report", style={'color': '#007bff', 'marginBottom': '10px'}),
                html.Pre(
                    summary_text,
                    style={
                        'backgroundColor': '#f8f9fa',
                        'padding': '15px',
                        'borderRadius': '5px',
                        'fontSize': '11px',
                        'whiteSpace': 'pre-wrap',
                        'maxHeight': '400px',
                        'overflowY': 'auto',
                        'border': '1px solid #dee2e6'
                    }
                ),
                html.Div([
                    html.Button(
                        'Export as Text',
                        id='export-text-button',
                        n_clicks=0,
                        style={
                            'marginTop': '10px',
                            'marginRight': '10px',
                            'padding': '5px 12px',
                            'backgroundColor': '#6c757d',
                            'color': 'white',
                            'border': 'none',
                            'borderRadius': '3px',
                            'cursor': 'pointer',
                            'fontSize': '12px'
                        }
                    ),
                    html.A(
                        'Export as HTML',
                        id='export-html-link',
                        download=f"simulation_report_{metrics.strategy}.html",
                        href="",
                        style={
                            'display': 'inline-block',
                            'marginTop': '10px',
                            'padding': '5px 12px',
                            'backgroundColor': '#17a2b8',
                            'color': 'white',
                            'border': 'none',
                            'borderRadius': '3px',
                            'cursor': 'pointer',
                            'fontSize': '12px',
                            'textDecoration': 'none'
                        }
                    )
                ])
            ])

            # Create charts
            from src.visualization.summary_report import create_summary_charts, create_timeline_chart

            summary_chart = create_summary_charts(metrics)
            timeline_chart = create_timeline_chart(self.engine.metrics_collector)

            charts_div = html.Div([
                html.H4("Performance Charts", style={'color': '#007bff', 'marginTop': '20px', 'marginBottom': '10px'}),
                dcc.Graph(figure=summary_chart, config={'displayModeBar': True}),
                dcc.Graph(figure=timeline_chart, config={'displayModeBar': True}) if timeline_chart else html.Div()
            ])

            return summary_div, charts_div

        # Education mode, speed, and disaster selection callback
        @self.app.callback(
            Output('speed-indicator', 'children'),
            [Input('education-mode-toggle', 'value'),
             Input('war-mode-toggle', 'value'),
             Input('time-speed-dropdown', 'value'),
             Input('disaster-selection', 'value')]
        )
        def update_simulation_settings(education_mode, war_mode, time_speed, selected_disasters):
            # Update parameters in current engine
            education_enabled = 'enabled' in education_mode if education_mode else False
            war_enabled = 'enabled' in war_mode if war_mode else False

            # Convert disaster strings to DisasterType enums
            from src.simulation.disaster_catalog import DisasterType
            enabled_disasters = []
            if selected_disasters:
                for disaster_str in selected_disasters:
                    try:
                        disaster_type = DisasterType(disaster_str)
                        enabled_disasters.append(disaster_type)
                    except (ValueError, KeyError):
                        pass  # Skip invalid disaster types

            # Reinitialize engine with new settings
            import yaml, json, tempfile, os

            with open(self.params_config_path, 'r') as f:
                params = yaml.safe_load(f)

            # Override with UI selections
            params['simulation']['education_mode'] = education_enabled
            params['simulation']['war_mode'] = war_enabled
            params['simulation']['time_multiplier'] = time_speed

            # Save temp config
            with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
                yaml.dump(params, f)
                temp_params_path = f.name

            # Create new engine with selected disasters
            from src.simulation.engine import SimulationEngine
            self.engine = SimulationEngine(self.sites_config_path, temp_params_path)

            # Update event generator with selected disasters
            if enabled_disasters:
                self.engine.event_generator.enabled_disasters = enabled_disasters

            # Clean up temp file
            os.unlink(temp_params_path)

            # Re-run simulation with current strategy
            strategy = self.engine.current_strategy if hasattr(self, 'engine') else "gnss_only"
            self.run_simulation(strategy)

            # Return speed indicator text
            mode_text = "Education Mode ON" if education_enabled else "Production Mode"
            disaster_count = len(enabled_disasters)
            return f"{mode_text} | Speed: {time_speed}x | Disasters: {disaster_count} enabled"

        # Strategy change callback
        @self.app.callback(
            [Output('time-slider', 'max'),
             Output('time-slider', 'value'),
             Output('time-slider', 'marks')],
            Input('strategy-dropdown', 'value')
        )
        def update_strategy(strategy):
            self.run_simulation(strategy)
            marks = {
                0: '0h',
                self.max_steps // 4: f'{self.engine.history[self.max_steps // 4]["time_hours"]:.0f}h',
                self.max_steps // 2: f'{self.engine.history[self.max_steps // 2]["time_hours"]:.0f}h',
                3 * self.max_steps // 4: f'{self.engine.history[3 * self.max_steps // 4]["time_hours"]:.0f}h',
                self.max_steps: f'{self.engine.history[-1]["time_hours"]:.0f}h'
            }
            return self.max_steps, 0, marks

        # Play/pause callbacks
        @self.app.callback(
            Output('play-state', 'children'),
            [Input('play-button', 'n_clicks'),
             Input('pause-button', 'n_clicks')],
            State('play-state', 'children')
        )
        def update_play_state(play_clicks, pause_clicks, current_state):
            ctx = dash.callback_context
            if not ctx.triggered:
                return 'paused'
            button_id = ctx.triggered[0]['prop_id'].split('.')[0]
            if button_id == 'play-button':
                return 'playing'
            else:
                return 'paused'

        @self.app.callback(
            Output('interval-component', 'disabled'),
            Input('play-state', 'children')
        )
        def toggle_interval(state):
            return state == 'paused'

        # Time slider update from interval
        @self.app.callback(
            Output('time-slider', 'value', allow_duplicate=True),
            [Input('interval-component', 'n_intervals'),
             Input('reset-button', 'n_clicks')],
            [State('time-slider', 'value'),
             State('time-slider', 'max'),
             State('play-state', 'children')],
            prevent_initial_call=True
        )
        def update_time_slider(n_intervals, reset_clicks, current_value, max_value, play_state):
            ctx = dash.callback_context
            if not ctx.triggered:
                return current_value

            trigger_id = ctx.triggered[0]['prop_id'].split('.')[0]

            if trigger_id == 'reset-button':
                return 0

            if trigger_id == 'interval-component' and play_state == 'playing':
                new_value = current_value + 1
                if new_value > max_value:
                    return 0  # Loop back
                return new_value

            return current_value

        # Main visualization update
        @self.app.callback(
            [Output('map-graph', 'figure'),
             Output('time-display', 'children'),
             Output('status-narrative', 'children'),
             Output('metrics-panel', 'children'),
             Output('site-details', 'children'),
             Output('event-log', 'children')],
            Input('time-slider', 'value')
        )
        def update_visualization(step):
            if step is None:
                step = 0
            if step >= len(self.engine.history):
                step = len(self.engine.history) - 1
            if step < 0:
                step = 0

            state = self.engine.history[step]
            current_time = state['time_hours']

            # Create map figure
            fig = self._create_map_figure(state)

            # Time display
            time_display = f"Time: {current_time:.1f} hours ({current_time/24:.1f} days)"

            # Status narrative (plain language summary)
            narrative = get_status_narrative(state)

            # Metrics
            metrics = self._create_metrics_display(state)

            # Site details
            site_details = self._create_site_details(state)

            # Event log (show events up to current time)
            event_log = self._create_event_log(current_time)

            return fig, time_display, narrative, metrics, site_details, event_log

    def _create_map_figure(self, state: dict) -> go.Figure:
        """Create map visualization figure."""
        fig = go.Figure()

        # Draw links first (so they're behind sites)
        for link_name, link_status in state['links'].items():
            source = link_status['source']
            dest = link_status['destination']

            if source in state['sites'] and dest in state['sites']:
                pos1_raw = state['sites'][source]['position']
                pos2_raw = state['sites'][dest]['position']

                # Convert to tuples if needed
                if isinstance(pos1_raw, (list, tuple)) and len(pos1_raw) >= 2:
                    pos1 = (float(pos1_raw[0]), float(pos1_raw[1]))
                else:
                    continue

                if isinstance(pos2_raw, (list, tuple)) and len(pos2_raw) >= 2:
                    pos2 = (float(pos2_raw[0]), float(pos2_raw[1]))
                else:
                    continue

                # Draw link as curved line
                path = interpolate_path(pos1, pos2, 30)
                xs = [p[0] for p in path]
                ys = [p[1] for p in path]

                # Link color based on state
                if link_status['available']:
                    link_color = 'lightblue'
                    link_width = 2
                else:
                    link_color = 'lightgray'
                    link_width = 1

                fig.add_trace(go.Scatter(
                    x=xs, y=ys,
                    mode='lines',
                    line=dict(color=link_color, width=link_width),
                    hoverinfo='text',
                    hovertext=f"{source} <-> {dest}<br>"
                             f"Type: {link_status['type']}<br>"
                             f"RTT: {link_status['rtt_ms']:.1f}ms<br>"
                             f"State: {link_status['state']}",
                    showlegend=False
                ))

        # Draw sites
        for site_name, site_status in state['sites'].items():
            pos = site_status['position']
            # Handle both tuple and list positions
            if isinstance(pos, (list, tuple)) and len(pos) >= 2:
                pos_x, pos_y = float(pos[0]), float(pos[1])
            else:
                continue  # Skip invalid positions

            error_cat = site_status['time_error_category']

            # Check for critical failures
            power_available = site_status.get('power_available', True)
            equipment_degraded = site_status.get('equipment_degradation_factor', 1.0) > 1.5

            # Color based on status (power failure overrides timing error)
            if not power_available:
                color = 'black'  # Power outage
                symbol = 'x'
            elif equipment_degraded:
                color = 'purple'  # Equipment failure
                symbol = 'triangle-up'
            elif error_cat == 'good':
                color = 'green'
                symbol = 'circle'
            elif error_cat == 'moderate':
                color = 'orange'
                symbol = 'circle'
            else:
                color = 'red'
                symbol = 'circle'

            # Size based on site type
            if site_status['is_grandmaster']:
                size = 20
            else:
                size = 15

            # Build hover text with status info
            hover_parts = [
                f"{site_name}",
                f"Type: {site_status['type']}",
                f"Error: {site_status['time_error_ms']:.3f}ms",
                f"GNSS: {'Locked' if site_status['gnss_available'] else 'Outage'}",
                f"Power: {'ON' if power_available else 'OFF'}",
                f"Equipment: {'Normal' if not equipment_degraded else 'Degraded'}",
                f"Temp: {site_status['temperature_c']:.1f}°C"
            ]

            fig.add_trace(go.Scatter(
                x=[pos_x],
                y=[pos_y],
                mode='markers+text',
                marker=dict(
                    size=size,
                    color=color,
                    symbol=symbol,
                    line=dict(width=2, color='white')
                ),
                text=site_name,
                textposition='top center',
                hoverinfo='text',
                hovertext='<br>'.join(hover_parts),
                showlegend=False
            ))

        # Update layout
        fig.update_layout(
            title="Nunavut Sites and Links",
            xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
            plot_bgcolor='#f0f8ff',
            hovermode='closest',
            margin=dict(l=20, r=20, t=40, b=20)
        )

        return fig

    def _create_metrics_display(self, state: dict) -> html.Div:
        """Create metrics panel with tooltips."""
        # Calculate metrics
        time_errors = [abs(s['time_error_ms']) for s in state['sites'].values()]
        max_error = max(time_errors) if time_errors else 0
        mean_error = np.mean(time_errors) if time_errors else 0

        sites_good = sum(1 for s in state['sites'].values() if s['time_error_category'] == 'good')
        sites_total = len(state['sites'])

        gnss_locked = sum(1 for s in state['sites'].values() if s['gnss_available'])

        links_up = sum(1 for l in state['links'].values() if l['available'])
        links_total = len(state['links'])

        # Calculate percentages
        sites_in_spec_pct = (sites_good / sites_total * 100) if sites_total > 0 else 0
        gnss_pct = (gnss_locked / sites_total * 100) if sites_total > 0 else 0
        links_pct = (links_up / links_total * 100) if links_total > 0 else 0

        return html.Div([
            html.P(
                f"Max Time Error: {max_error:.3f} ms",
                title=get_metric_tooltip('max_time_error'),
                style={'cursor': 'help'}
            ),
            html.P(
                f"Mean Time Error: {mean_error:.3f} ms",
                title=get_metric_tooltip('mean_time_error'),
                style={'cursor': 'help'}
            ),
            html.P(
                f"Sites in Spec: {sites_good}/{sites_total} ({sites_in_spec_pct:.0f}%)",
                title=get_metric_tooltip('sites_in_spec'),
                style={'cursor': 'help'}
            ),
            html.P(
                f"GNSS Locked: {gnss_locked}/{sites_total} ({gnss_pct:.0f}%)",
                title=get_metric_tooltip('gnss_lock'),
                style={'cursor': 'help'}
            ),
            html.P(
                f"Links Up: {links_up}/{links_total} ({links_pct:.0f}%)",
                title=get_metric_tooltip('link_availability'),
                style={'cursor': 'help'}
            ),
            html.P(f"Storm Active: {'Yes' if state.get('storm_active', False) else 'No'}")
        ])

    def _create_site_details(self, state: dict) -> html.Div:
        """Create site details panel."""
        details = []
        for site_name, site_status in state['sites'].items():
            # Build status indicators
            indicators = []

            # GNSS status
            gnss_icon = "✓" if site_status['gnss_available'] else "✗"
            gnss_color = 'green' if site_status['gnss_available'] else 'red'

            # Power status
            power_icon = "⚡" if site_status.get('power_available', True) else "⚠"
            power_color = 'green' if site_status.get('power_available', True) else 'red'

            # Equipment status
            equip_degradation = site_status.get('equipment_degradation_factor', 1.0)
            equip_icon = "⚙" if equip_degradation <= 1.0 else "⚠"
            equip_color = 'green' if equip_degradation <= 1.0 else 'orange'

            details.append(html.Div([
                html.Strong(f"{site_name}: "),
                html.Span(f"{site_status['time_error_ms']:.3f}ms "),
                html.Span(f"{power_icon}", style={'color': power_color, 'marginLeft': '5px'}),
                html.Span(f"{gnss_icon}", style={'color': gnss_color, 'marginLeft': '3px'}),
                html.Span(f"{equip_icon}", style={'color': equip_color, 'marginLeft': '3px'})
            ], style={'marginBottom': '3px'}))

        return html.Div(details)

    def _create_event_log(self, current_time: float) -> html.Div:
        """Create event log display showing events up to current time."""
        if not hasattr(self, 'event_log'):
            return html.Div("No events yet", style={'color': '#999', 'fontStyle': 'italic'})

        # Filter events up to current time and get last 10
        current_events = [e for e in self.event_log if e['time'] <= current_time]
        recent_events = sorted(current_events, key=lambda x: x['time'], reverse=True)[:10]

        if not recent_events:
            return html.Div("No events yet", style={'color': '#999', 'fontStyle': 'italic'})

        # Create event entries
        event_entries = []
        for event in recent_events:
            # Color based on severity
            severity_colors = {
                'critical': '#dc3545',
                'warning': '#ffc107',
                'info': '#17a2b8'
            }
            color = severity_colors.get(event['severity'], '#6c757d')

            event_entries.append(html.Div([
                html.Span(f"[{event['time']:.1f}h] ", style={'color': '#666', 'fontWeight': 'bold'}),
                html.Span(event['message'], style={'color': color})
            ], style={'marginBottom': '5px'}))

        return html.Div(event_entries)

    def run(self, debug=False, port=8050):
        """Run the dashboard."""
        self.app.run_server(debug=debug, port=port)


def main():
    """Main entry point."""
    # Get config paths
    base_dir = Path(__file__).parent.parent.parent
    sites_config = str(base_dir / 'config' / 'sites.json')
    params_config = str(base_dir / 'config' / 'parameters.yaml')

    # Create and run dashboard
    dashboard = Dashboard(sites_config, params_config)
    print("Starting Nunavut Timing Simulator...")
    print("Open your browser to http://localhost:8050")
    dashboard.run(debug=True)


if __name__ == '__main__':
    main()
