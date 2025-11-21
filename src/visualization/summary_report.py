"""
Summary report generation for timing simulation.

Creates visual and exportable summary reports with:
- Charts and graphs
- Performance tables
- Recommendations
- Export to text/HTML
"""

from typing import Optional
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import numpy as np

from src.analysis.metrics import SimulationMetrics


def create_summary_charts(metrics: SimulationMetrics) -> go.Figure:
    """
    Create comprehensive summary charts from simulation metrics.

    Args:
        metrics: Simulation metrics

    Returns:
        Plotly figure with multiple subplots
    """
    # Create 2x2 subplot layout
    fig = make_subplots(
        rows=2, cols=2,
        subplot_titles=(
            'Per-Site Time in Spec',
            'Site Timing Errors',
            'Network Link Availability',
            'Site Availability (GNSS & Power)'
        ),
        specs=[
            [{'type': 'bar'}, {'type': 'bar'}],
            [{'type': 'bar'}, {'type': 'bar'}]
        ],
        vertical_spacing=0.15,
        horizontal_spacing=0.12
    )

    # Chart 1: Time in Spec per site (stacked bar)
    site_names = list(metrics.site_metrics.keys())
    good_pct = [metrics.site_metrics[s].time_in_spec for s in site_names]
    moderate_pct = [metrics.site_metrics[s].time_moderate for s in site_names]
    poor_pct = [metrics.site_metrics[s].time_poor for s in site_names]

    fig.add_trace(go.Bar(
        name='Good (<1ms)',
        x=site_names,
        y=good_pct,
        marker_color='green',
        text=[f'{v:.0f}%' for v in good_pct],
        textposition='inside'
    ), row=1, col=1)

    fig.add_trace(go.Bar(
        name='Moderate (1-10ms)',
        x=site_names,
        y=moderate_pct,
        marker_color='orange',
        text=[f'{v:.0f}%' for v in moderate_pct],
        textposition='inside'
    ), row=1, col=1)

    fig.add_trace(go.Bar(
        name='Poor (>10ms)',
        x=site_names,
        y=poor_pct,
        marker_color='red',
        text=[f'{v:.0f}%' for v in poor_pct],
        textposition='inside'
    ), row=1, col=1)

    # Chart 2: Max and mean errors per site
    max_errors = [metrics.site_metrics[s].max_time_error for s in site_names]
    mean_errors = [metrics.site_metrics[s].mean_time_error for s in site_names]

    fig.add_trace(go.Bar(
        name='Max Error',
        x=site_names,
        y=max_errors,
        marker_color='darkred',
        text=[f'{v:.2f}' for v in max_errors],
        textposition='outside',
        showlegend=True
    ), row=1, col=2)

    fig.add_trace(go.Bar(
        name='Mean Error',
        x=site_names,
        y=mean_errors,
        marker_color='lightcoral',
        text=[f'{v:.2f}' for v in mean_errors],
        textposition='outside',
        showlegend=True
    ), row=1, col=2)

    # Chart 3: Link availability
    if metrics.network_metrics.link_availability:
        link_names = list(metrics.network_metrics.link_availability.keys())
        link_avail = [metrics.network_metrics.link_availability[l] for l in link_names]
        link_colors = ['green' if v >= 95 else 'orange' if v >= 85 else 'red' for v in link_avail]

        fig.add_trace(go.Bar(
            x=link_names,
            y=link_avail,
            marker_color=link_colors,
            text=[f'{v:.1f}%' for v in link_avail],
            textposition='outside',
            showlegend=False
        ), row=2, col=1)

    # Chart 4: Site availability (GNSS and power)
    gnss_avail = [metrics.site_metrics[s].gnss_availability for s in site_names]
    power_uptime = [metrics.site_metrics[s].power_uptime for s in site_names]

    fig.add_trace(go.Bar(
        name='GNSS Availability',
        x=site_names,
        y=gnss_avail,
        marker_color='skyblue',
        text=[f'{v:.0f}%' for v in gnss_avail],
        textposition='inside',
        showlegend=True
    ), row=2, col=2)

    fig.add_trace(go.Bar(
        name='Power Uptime',
        x=site_names,
        y=power_uptime,
        marker_color='lightgreen',
        text=[f'{v:.0f}%' for v in power_uptime],
        textposition='inside',
        showlegend=True
    ), row=2, col=2)

    # Update layout
    fig.update_xaxes(title_text="Site", row=1, col=1, tickangle=-45)
    fig.update_yaxes(title_text="Time (%)", row=1, col=1)

    fig.update_xaxes(title_text="Site", row=1, col=2, tickangle=-45)
    fig.update_yaxes(title_text="Error (ms)", row=1, col=2)

    fig.update_xaxes(title_text="Link", row=2, col=1, tickangle=-45)
    fig.update_yaxes(title_text="Availability (%)", row=2, col=1)

    fig.update_xaxes(title_text="Site", row=2, col=2, tickangle=-45)
    fig.update_yaxes(title_text="Availability (%)", row=2, col=2)

    fig.update_layout(
        height=800,
        title_text=f"Simulation Summary: {metrics.strategy.upper()} Strategy",
        showlegend=True,
        barmode='stack',
        legend=dict(orientation="h", yanchor="bottom", y=1.05, xanchor="center", x=0.5)
    )

    return fig


def create_timeline_chart(collector) -> Optional[go.Figure]:
    """
    Create timeline chart showing timing errors over time.

    Args:
        collector: MetricsCollector with timestep data

    Returns:
        Plotly figure or None if no data
    """
    if not collector.timestamps or not collector.site_states:
        return None

    fig = go.Figure()

    # Plot time error for each site over time
    for site_name, states in collector.site_states.items():
        times = [s['time'] for s in states]
        errors = [abs(s['time_error_ms']) for s in states]

        fig.add_trace(go.Scatter(
            x=times,
            y=errors,
            mode='lines',
            name=site_name,
            line=dict(width=2)
        ))

    # Add threshold lines
    fig.add_hline(y=1.0, line_dash="dash", line_color="green",
                  annotation_text="Good (<1ms)", annotation_position="right")
    fig.add_hline(y=10.0, line_dash="dash", line_color="orange",
                  annotation_text="Moderate (10ms)", annotation_position="right")

    fig.update_layout(
        title="Time Error Over Simulation Duration",
        xaxis_title="Time (hours)",
        yaxis_title="Time Error (ms)",
        yaxis_type="log",  # Log scale to show wide range
        height=500,
        hovermode='x unified',
        showlegend=True,
        legend=dict(orientation="v", yanchor="top", y=1.0, xanchor="left", x=1.02)
    )

    return fig


def create_comparison_chart(metrics_list: list, labels: list) -> go.Figure:
    """
    Create comparison chart for multiple simulation runs.

    Args:
        metrics_list: List of SimulationMetrics objects
        labels: Labels for each simulation run

    Returns:
        Plotly figure with comparison charts
    """
    fig = make_subplots(
        rows=1, cols=3,
        subplot_titles=('Overall Success Rate', 'Mean Time Error', 'Max Time Error'),
        specs=[[{'type': 'bar'}, {'type': 'bar'}, {'type': 'bar'}]]
    )

    # Success rates
    success_rates = [m.overall_success_rate for m in metrics_list]
    colors_success = ['green' if v >= 90 else 'orange' if v >= 70 else 'red' for v in success_rates]

    fig.add_trace(go.Bar(
        x=labels,
        y=success_rates,
        marker_color=colors_success,
        text=[f'{v:.1f}%' for v in success_rates],
        textposition='outside',
        showlegend=False
    ), row=1, col=1)

    # Mean errors
    mean_errors = [m.mean_time_error for m in metrics_list]
    fig.add_trace(go.Bar(
        x=labels,
        y=mean_errors,
        marker_color='steelblue',
        text=[f'{v:.3f}ms' for v in mean_errors],
        textposition='outside',
        showlegend=False
    ), row=1, col=2)

    # Max errors
    max_errors = [m.max_time_error for m in metrics_list]
    fig.add_trace(go.Bar(
        x=labels,
        y=max_errors,
        marker_color='crimson',
        text=[f'{v:.3f}ms' for v in max_errors],
        textposition='outside',
        showlegend=False
    ), row=1, col=3)

    fig.update_yaxes(title_text="Success Rate (%)", row=1, col=1)
    fig.update_yaxes(title_text="Error (ms)", row=1, col=2)
    fig.update_yaxes(title_text="Error (ms)", row=1, col=3)

    fig.update_layout(
        height=400,
        title_text="Strategy Comparison",
        showlegend=False
    )

    return fig


def export_summary_text(metrics: SimulationMetrics) -> str:
    """
    Export summary as formatted text.

    Args:
        metrics: Simulation metrics

    Returns:
        Formatted text summary
    """
    from src.analysis.metrics import format_metrics_summary
    return format_metrics_summary(metrics)


def export_summary_html(metrics: SimulationMetrics, include_charts: bool = True) -> str:
    """
    Export summary as HTML document.

    Args:
        metrics: Simulation metrics
        include_charts: Whether to include interactive charts

    Returns:
        HTML document string
    """
    html_parts = []

    # HTML header
    html_parts.append("""
<!DOCTYPE html>
<html>
<head>
    <title>Timing Simulation Summary Report</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 40px;
            background-color: #f5f5f5;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background-color: white;
            padding: 30px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        h1 {
            color: #333;
            border-bottom: 3px solid #007bff;
            padding-bottom: 10px;
        }
        h2 {
            color: #555;
            margin-top: 30px;
            border-bottom: 1px solid #ddd;
            padding-bottom: 5px;
        }
        .metric {
            display: inline-block;
            margin: 10px 20px 10px 0;
            padding: 15px;
            background-color: #f8f9fa;
            border-radius: 5px;
            border-left: 4px solid #007bff;
        }
        .metric-label {
            font-size: 12px;
            color: #666;
            text-transform: uppercase;
        }
        .metric-value {
            font-size: 24px;
            font-weight: bold;
            color: #333;
        }
        .site-card {
            background-color: #f8f9fa;
            padding: 15px;
            margin: 10px 0;
            border-radius: 5px;
            border-left: 4px solid #28a745;
        }
        .site-name {
            font-weight: bold;
            font-size: 18px;
            margin-bottom: 10px;
        }
        .recommendation {
            background-color: #fff3cd;
            border-left: 4px solid #ffc107;
            padding: 12px;
            margin: 8px 0;
            border-radius: 4px;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
        }
        th, td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }
        th {
            background-color: #007bff;
            color: white;
        }
        tr:hover {
            background-color: #f5f5f5;
        }
        .success { color: #28a745; font-weight: bold; }
        .warning { color: #ffc107; font-weight: bold; }
        .danger { color: #dc3545; font-weight: bold; }
    </style>
</head>
<body>
<div class="container">
""")

    # Title
    html_parts.append(f"<h1>Timing Simulation Summary Report</h1>")
    html_parts.append(f"<p><em>Strategy: {metrics.strategy.upper()}</em></p>")

    # Overview metrics
    html_parts.append("<h2>Overview</h2>")
    html_parts.append(f"""
    <div class="metric">
        <div class="metric-label">Duration</div>
        <div class="metric-value">{metrics.duration_hours:.1f}h</div>
    </div>
    <div class="metric">
        <div class="metric-label">Success Rate</div>
        <div class="metric-value {'success' if metrics.overall_success_rate >= 90 else 'warning' if metrics.overall_success_rate >= 70 else 'danger'}">
            {metrics.overall_success_rate:.1f}%
        </div>
    </div>
    <div class="metric">
        <div class="metric-label">Mean Error</div>
        <div class="metric-value">{metrics.mean_time_error:.3f}ms</div>
    </div>
    <div class="metric">
        <div class="metric-label">Max Error</div>
        <div class="metric-value">{metrics.max_time_error:.3f}ms</div>
    </div>
    """)

    # Per-site details
    html_parts.append("<h2>Site Performance</h2>")
    html_parts.append("<table>")
    html_parts.append("<tr><th>Site</th><th>Time in Spec</th><th>Max Error</th><th>GNSS Avail</th><th>Power Uptime</th><th>Outages</th></tr>")

    for site_name, site_metrics in sorted(metrics.site_metrics.items()):
        spec_class = 'success' if site_metrics.time_in_spec >= 90 else 'warning' if site_metrics.time_in_spec >= 70 else 'danger'
        html_parts.append(f"""
        <tr>
            <td><strong>{site_name}</strong></td>
            <td class="{spec_class}">{site_metrics.time_in_spec:.1f}%</td>
            <td>{site_metrics.max_time_error:.3f}ms</td>
            <td>{site_metrics.gnss_availability:.1f}%</td>
            <td>{site_metrics.power_uptime:.1f}%</td>
            <td>{site_metrics.total_outages}</td>
        </tr>
        """)

    html_parts.append("</table>")

    # Recommendations
    if metrics.recommendations:
        html_parts.append("<h2>Recommendations</h2>")
        for rec in metrics.recommendations:
            html_parts.append(f'<div class="recommendation">{rec}</div>')

    # Charts (if requested)
    if include_charts:
        html_parts.append("<h2>Performance Charts</h2>")
        fig = create_summary_charts(metrics)
        chart_html = fig.to_html(include_plotlyjs='cdn', div_id='summary-charts')
        html_parts.append(chart_html)

    # Footer
    html_parts.append("""
</div>
</body>
</html>
""")

    return "\n".join(html_parts)
