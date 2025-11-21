"""
Video export functionality for Nunavut Timing Simulator.

Uses Kaleido to render Plotly figures to images, then FFmpeg to stitch into video.
This approach maintains compatibility with existing visualization code while
providing high-quality video exports.
"""

import plotly.io as pio
from pathlib import Path
import subprocess
import shutil
from typing import Optional, Tuple, List, Dict, Any
import time


# Video Export Style Themes
THEMES = {
    'default': {
        'name': 'Default',
        'description': 'Clean professional style with light background',
        'plot_bgcolor': '#f0f8ff',  # Light blue
        'site_colors': {
            'good': 'green',
            'moderate': 'orange',
            'poor': 'red',
            'power_out': 'black',
            'degraded': 'purple'
        },
        'link_color_active': 'lightblue',
        'link_color_inactive': 'lightgray',
        'text_color': '#333333',
        'site_label_bg': 'rgba(255, 255, 255, 0.9)',  # White background for site labels
        'site_label_text': '#000000',                  # Black text
        'context_box_bg': 'rgba(255, 255, 255, 0.95)',
        'context_box_border': '#666666',
        'context_text_color': '#000000',
        'status_box_bg': 'rgba(231, 243, 255, 0.95)',
        'status_box_border': '#007bff',
        'status_text_color': '#000000',
        'events_box_bg': 'rgba(220, 53, 69, 0.95)',
        'events_box_border': '#dc3545',
        'events_text_color': 'white',
        'font_family': 'Arial, sans-serif',
        'marker_line_color': 'white'
    },
    'wargames': {
        'name': 'War Games',
        'description': '1980s retro terminal aesthetic with green monochrome phosphor display',
        'plot_bgcolor': '#000000',  # Black terminal background
        'site_colors': {
            'good': '#00ff00',      # Bright phosphor green
            'moderate': '#ffff00',  # Yellow (to match legend)
            'poor': '#ff0000',      # Red (to match legend)
            'power_out': '#003300', # Very dark green (almost off)
            'degraded': '#ff00ff'   # Magenta for equipment issues
        },
        'link_color_active': '#00ff00',    # Bright green
        'link_color_inactive': '#004400',  # Dark green
        'text_color': '#00ff00',           # Phosphor green
        'site_label_bg': '#00ff00',        # Green background for site labels
        'site_label_text': '#000000',      # Black text on green background
        'context_box_bg': 'rgba(0, 40, 0, 0.85)',     # Dark green terminal
        'context_box_border': '#00ff00',              # Bright green border
        'context_text_color': '#00ff00',              # Green text
        'status_box_bg': 'rgba(0, 40, 0, 0.85)',
        'status_box_border': '#00ff00',
        'status_text_color': '#00ff00',
        'events_box_bg': 'rgba(0, 80, 0, 0.90)',      # Slightly brighter for alerts
        'events_box_border': '#00ff00',
        'events_text_color': '#00ff00',
        'font_family': 'Courier New, monospace',     # Monospace terminal font
        'marker_line_color': '#000000'                # Black outline on markers
    }
}


class VideoExporter:
    """
    Export simulation visualization to video files.

    Uses a two-step process:
    1. Render each simulation frame to a static image using Kaleido
    2. Stitch images together using FFmpeg to create video

    Supports various output formats, resolutions, and frame rates.
    """

    def __init__(self, dashboard, fps: int = 10, resolution: Tuple[int, int] = (1920, 1080), theme: str = 'default'):
        """
        Initialize video exporter.

        Args:
            dashboard: Dashboard instance with completed simulation
            fps: Frames per second for output video (default: 10)
            resolution: Output resolution as (width, height) tuple (default: 1920x1080)
            theme: Visual theme/style name (default: 'default')
                   Available themes: 'default', 'wargames'

        Raises:
            ValueError: If theme is not recognized or dashboard is invalid
        """
        self.dashboard = dashboard
        self.fps = fps
        self.resolution = resolution

        # Validate and set theme
        if theme not in THEMES:
            available = ', '.join(THEMES.keys())
            raise ValueError(f"Unknown theme '{theme}'. Available themes: {available}")
        self.theme_name = theme
        self.theme = THEMES[theme]

        # Check that simulation has been run
        if not hasattr(dashboard, 'engine') or not dashboard.engine.history:
            raise ValueError("Dashboard must have a completed simulation before exporting")

    def export_video(
        self,
        output_path: str,
        start_frame: int = 0,
        end_frame: Optional[int] = None,
        frame_skip: int = 1,
        quality: str = 'high',
        include_context: bool = True,
        codec: str = 'libx264'
    ) -> None:
        """
        Export simulation to video file.

        Args:
            output_path: Path to output video file (e.g., 'simulation.mp4')
            start_frame: Starting frame index (default: 0)
            end_frame: Ending frame index (default: None = all frames)
            frame_skip: Export every Nth frame for time-lapse effect (default: 1 = all frames)
            quality: Video quality preset: 'low', 'medium', 'high', 'ultra' (default: 'high')
            include_context: Whether to include status summary, metrics, and other context (default: True)
            codec: Video codec to use (default: 'libx264')

        Note:
            Videos are exported full-frame with no title or margins for maximum visualization area.

        Raises:
            ValueError: If frame range is invalid
            RuntimeError: If FFmpeg is not installed or fails
            FileNotFoundError: If Kaleido is not installed
        """
        # Validate inputs
        if end_frame is None:
            end_frame = len(self.dashboard.engine.history)

        if start_frame < 0 or end_frame > len(self.dashboard.engine.history):
            raise ValueError(f"Invalid frame range: {start_frame}-{end_frame}")

        if start_frame >= end_frame:
            raise ValueError("start_frame must be less than end_frame")

        # Check for FFmpeg
        if not self._check_ffmpeg():
            raise RuntimeError("FFmpeg not found. Please install FFmpeg to export videos.")

        # Create temp directory for frames
        temp_dir = Path('temp_video_frames')
        temp_dir.mkdir(exist_ok=True)

        try:
            # Generate frames
            print(f"Generating {(end_frame - start_frame) // frame_skip} frames...")
            start_time = time.time()

            frame_count = 0
            total_frames = len(self.dashboard.engine.history)
            for i in range(start_frame, end_frame, frame_skip):
                self._render_frame(i, temp_dir, frame_count, include_context, total_frames)
                frame_count += 1

                # Progress indicator
                if (frame_count % 100 == 0) or (i == end_frame - frame_skip):
                    progress = (i - start_frame) / (end_frame - start_frame) * 100
                    elapsed = time.time() - start_time
                    fps_actual = frame_count / elapsed if elapsed > 0 else 0
                    print(f"  Progress: {progress:.1f}% ({frame_count} frames, {fps_actual:.1f} fps)")

            render_time = time.time() - start_time
            print(f"✓ Frame rendering complete ({render_time:.1f}s)")

            # Stitch frames into video
            print(f"Encoding video with {codec}...")
            self._encode_video(temp_dir, output_path, quality, codec)

            encode_time = time.time() - start_time - render_time
            total_time = time.time() - start_time

            # Get file size
            file_size = Path(output_path).stat().st_size / (1024 * 1024)  # MB

            print(f"✓ Video export complete!")
            print(f"  Output: {output_path}")
            print(f"  Size: {file_size:.1f} MB")
            print(f"  Duration: {frame_count / self.fps:.1f} seconds")
            print(f"  Resolution: {self.resolution[0]}x{self.resolution[1]}")
            print(f"  Render time: {render_time:.1f}s")
            print(f"  Encode time: {encode_time:.1f}s")
            print(f"  Total time: {total_time:.1f}s")

        finally:
            # Cleanup temp frames
            if temp_dir.exists():
                shutil.rmtree(temp_dir)

    def _render_frame(
        self,
        frame_idx: int,
        output_dir: Path,
        frame_number: int,
        include_context: bool = True,
        total_frames: int = None
    ) -> None:
        """
        Render a single frame to an image file.

        Args:
            frame_idx: Index in simulation history
            output_dir: Directory to save frame image
            frame_number: Sequential frame number for filename
            include_context: Whether to include status summary and contextual overlays
            total_frames: Total number of frames (for progress indicator)

        Note:
            Frames are rendered full-frame with no title or margins.
        """
        state = self.dashboard.engine.history[frame_idx]

        # Create figure for this frame
        fig = self.dashboard._create_map_figure(state)

        # Apply theme to map figure
        self._apply_theme_to_map(fig, state)

        # Calculate frame height - no extra height needed
        frame_height = self.resolution[1]

        # Update layout for video export - no title, full frame
        fig.update_layout(
            title="",  # No title
            width=self.resolution[0],
            height=frame_height,
            font=dict(size=12, family=self.theme['font_family'], color=self.theme['text_color']),
            plot_bgcolor=self.theme['plot_bgcolor']
        )

        # Add contextual information if requested
        if include_context:
            # Add consolidated context box (legend, metrics, timeline in one box)
            self._add_consolidated_context_box(fig, state, frame_idx, total_frames or len(self.dashboard.engine.history))

            # Add events banner (separate, at top when active)
            self._add_events_banner(fig, state)

            # Add status summary (separate, at bottom)
            self._add_status_summary(fig, state)

        # Set margins to 0 for full-frame plot (no white bleed)
        fig.update_layout(
            margin=dict(l=0, r=0, t=0, b=0)
        )

        # Render to image
        frame_path = output_dir / f"frame_{frame_number:06d}.png"

        try:
            pio.write_image(
                fig,
                frame_path,
                width=self.resolution[0],
                height=frame_height,
                scale=1
            )
        except Exception as e:
            if 'kaleido' in str(e).lower():
                raise FileNotFoundError(
                    "Kaleido not found. Install with: pip install kaleido"
                ) from e
            raise

    def _encode_video(
        self,
        frames_dir: Path,
        output_path: str,
        quality: str,
        codec: str
    ) -> None:
        """
        Encode frames into video using FFmpeg.

        Args:
            frames_dir: Directory containing frame images
            output_path: Output video file path
            quality: Quality preset
            codec: Video codec to use

        Raises:
            RuntimeError: If FFmpeg encoding fails
        """
        # Quality settings (CRF values for libx264)
        # Lower CRF = higher quality, larger file
        quality_map = {
            'low': '28',
            'medium': '23',
            'high': '18',
            'ultra': '15'
        }
        crf = quality_map.get(quality, '18')

        # Build FFmpeg command
        ffmpeg_cmd = [
            'ffmpeg',
            '-y',  # Overwrite output file
            '-framerate', str(self.fps),
            '-i', str(frames_dir / 'frame_%06d.png'),
            '-c:v', codec,
            '-pix_fmt', 'yuv420p',  # Compatibility with most players
            '-crf', crf,
            '-preset', 'medium',  # Encoding speed/quality tradeoff
            '-movflags', '+faststart',  # Web optimization
            output_path
        ]

        try:
            result = subprocess.run(
                ffmpeg_cmd,
                check=True,
                capture_output=True,
                text=True
            )
        except subprocess.CalledProcessError as e:
            raise RuntimeError(f"FFmpeg encoding failed: {e.stderr}") from e

    def _check_ffmpeg(self) -> bool:
        """
        Check if FFmpeg is installed and accessible.

        Returns:
            True if FFmpeg is available, False otherwise
        """
        try:
            subprocess.run(
                ['ffmpeg', '-version'],
                check=True,
                capture_output=True
            )
            return True
        except (subprocess.CalledProcessError, FileNotFoundError):
            return False

    def _apply_theme_to_map(self, fig, state: dict) -> None:
        """
        Apply theme colors to map figure traces (sites and links).

        Args:
            fig: Plotly figure to modify
            state: Current simulation state

        Note:
            Modifies fig.data in-place to update colors of site markers and link lines.
            Also adds annotation boxes for site labels with themed backgrounds.
        """
        # Map of site colors based on status
        sites = state['sites']
        site_color_map = {}
        site_positions = {}  # Store site positions for label annotations

        for site_name, site_status in sites.items():
            power_available = site_status.get('power_available', True)
            equipment_degraded = site_status.get('equipment_degradation_factor', 1.0) > 1.5
            error_cat = site_status['time_error_category']

            # Determine color key
            if not power_available:
                color_key = 'power_out'
            elif equipment_degraded:
                color_key = 'degraded'
            elif error_cat == 'good':
                color_key = 'good'
            elif error_cat == 'moderate':
                color_key = 'moderate'
            else:  # poor
                color_key = 'poor'

            site_color_map[site_name] = self.theme['site_colors'][color_key]

        # Update trace colors and collect site positions
        for trace in fig.data:
            # Check if this is a site marker (has text property with site name)
            if hasattr(trace, 'text') and trace.text:
                if isinstance(trace.text, str) and trace.text in site_color_map:
                    # Update site marker color
                    trace.marker.color = site_color_map[trace.text]
                    trace.marker.line.color = self.theme['marker_line_color']

                    # Store position for annotation label
                    site_positions[trace.text] = (trace.x[0], trace.y[0])

                    # Remove text from marker (we'll add as annotation with background)
                    trace.mode = 'markers'  # Remove 'text' from mode
                    trace.text = None
                    trace.textposition = None
            # Check if this is a link line (mode='lines')
            elif hasattr(trace, 'mode') and trace.mode == 'lines':
                # Update link color based on whether it's active
                # Links are colored based on original color (lightblue=active, lightgray=inactive)
                if trace.line.color == 'lightblue':
                    trace.line.color = self.theme['link_color_active']
                else:
                    trace.line.color = self.theme['link_color_inactive']

        # Add site labels as annotations with backgrounds
        for site_name, (x, y) in site_positions.items():
            fig.add_annotation(
                x=x, y=y,
                text=site_name,
                showarrow=False,
                yshift=20,  # Position above marker (increased from 15 to prevent overlap)
                font=dict(
                    size=11,
                    family=self.theme['font_family'],
                    color=self.theme['site_label_text']
                ),
                bgcolor=self.theme['site_label_bg'],
                borderpad=3,
                bordercolor=self.theme.get('site_label_border', self.theme['site_label_bg']),
                borderwidth=1
            )

    def _add_consolidated_context_box(self, fig, state: dict, frame_idx: int, total_frames: int) -> None:
        """
        Add single consolidated context box in top-right containing legend, metrics, and timeline.

        Args:
            fig: Plotly figure to add annotation to
            state: Current simulation state
            frame_idx: Current frame index
            total_frames: Total number of frames
        """
        # Calculate metrics
        sites = state['sites']
        time_errors = [abs(s['time_error_ms']) for s in sites.values()]
        max_error = max(time_errors) if time_errors else 0
        mean_error = sum(time_errors) / len(time_errors) if time_errors else 0

        sites_good = sum(1 for s in sites.values() if s['time_error_category'] == 'good')
        sites_total = len(sites)

        gnss_locked = sum(1 for s in sites.values() if s['gnss_available'])

        links = state['links']
        links_up = sum(1 for l in links.values() if l['available'])
        links_total = len(links)

        # Get timeline info
        time_hours = state['time_hours']
        progress_pct = (frame_idx / total_frames) * 100 if total_frames > 0 else 0

        # Build consolidated text
        context_text = (
            "<b>Legend:</b>              <b>System Metrics:</b><br>"
            "🟢 Good (<1ms)       Max Error: {:.3f} ms<br>"
            "🟠 Moderate          Mean Error: {:.3f} ms<br>"
            "🔴 Poor (>10ms)      Sites Good: {}/{}<br>"
            "✕ Power Out          GNSS Locked: {}/{}<br>"
            "▲ Equipment Issue    Links Up: {}/{}<br>"
            "─────────────────────────────<br>"
            "<b>Time:</b> {:.1f}h ({:.1f} days)<br>"
            "<b>Progress:</b> {:.1f}%"
        ).format(
            max_error, mean_error, sites_good, sites_total,
            gnss_locked, sites_total, links_up, links_total,
            time_hours, time_hours/24, progress_pct
        )

        # Add as single annotation box in top-right
        fig.add_annotation(
            text=context_text,
            xref="paper", yref="paper",
            x=0.99, y=0.99,
            xanchor='right', yanchor='top',
            showarrow=False,
            font=dict(size=10, family=self.theme['font_family'], color=self.theme['context_text_color']),
            align='left',
            bgcolor=self.theme['context_box_bg'],
            bordercolor=self.theme['context_box_border'],
            borderwidth=2,
            borderpad=8
        )

    def _add_status_summary(self, fig, state: dict) -> None:
        """
        Add status summary panel at the bottom inside the plot area.

        Args:
            fig: Plotly figure to add annotation to
            state: Current simulation state
        """
        from src.visualization.explanations import get_status_narrative

        narrative = get_status_narrative(state)

        # Add status summary as annotation box at bottom of plot area
        fig.add_annotation(
            text=f"<b>Status Summary:</b> {narrative}",
            xref="paper", yref="paper",
            x=0.5, y=0.01,  # Bottom center, inside plot area
            xanchor='center',
            yanchor='bottom',
            showarrow=False,
            font=dict(size=12, family=self.theme['font_family'], color=self.theme['status_text_color']),
            align='center',
            bgcolor=self.theme['status_box_bg'],
            bordercolor=self.theme['status_box_border'],
            borderwidth=2,
            borderpad=8
        )

    def _add_metrics_overlay(self, fig, state: dict) -> None:
        """
        Add key metrics overlay in top-right corner inside plot area.

        Args:
            fig: Plotly figure to add annotation to
            state: Current simulation state
        """
        # Calculate metrics
        sites = state['sites']
        time_errors = [abs(s['time_error_ms']) for s in sites.values()]
        max_error = max(time_errors) if time_errors else 0
        mean_error = sum(time_errors) / len(time_errors) if time_errors else 0

        sites_good = sum(1 for s in sites.values() if s['time_error_category'] == 'good')
        sites_total = len(sites)

        gnss_locked = sum(1 for s in sites.values() if s['gnss_available'])

        links = state['links']
        links_up = sum(1 for l in links.values() if l['available'])
        links_total = len(links)

        # Format metrics text
        metrics_text = (
            f"<b>System Metrics</b><br>"
            f"Max Error: {max_error:.3f} ms<br>"
            f"Mean Error: {mean_error:.3f} ms<br>"
            f"Sites Good: {sites_good}/{sites_total}<br>"
            f"GNSS Locked: {gnss_locked}/{sites_total}<br>"
            f"Links Up: {links_up}/{links_total}"
        )

        # Add as annotation box in top-right, inside plot area
        fig.add_annotation(
            text=metrics_text,
            xref="paper", yref="paper",
            x=0.99, y=0.99,
            xanchor='right', yanchor='top',
            showarrow=False,
            font=dict(size=10, family='monospace'),
            align='left',
            bgcolor='rgba(255, 255, 255, 0.92)',
            bordercolor='#666',
            borderwidth=1,
            borderpad=6
        )

    def _add_timeline_indicator(self, fig, state: dict, frame_idx: int, total_frames: int) -> None:
        """
        Add timeline and progress indicator at bottom-left inside plot area.

        Args:
            fig: Plotly figure to add annotation to
            state: Current simulation state
            frame_idx: Current frame index
            total_frames: Total number of frames
        """
        time_hours = state['time_hours']
        progress_pct = (frame_idx / total_frames) * 100 if total_frames > 0 else 0

        timeline_text = (
            f"<b>Time:</b> {time_hours:.1f}h ({time_hours/24:.1f} days)<br>"
            f"<b>Progress:</b> {progress_pct:.1f}%"
        )

        fig.add_annotation(
            text=timeline_text,
            xref="paper", yref="paper",
            x=0.01, y=0.13,  # Bottom-left, above status summary
            xanchor='left', yanchor='bottom',
            showarrow=False,
            font=dict(size=10, family='monospace'),
            align='left',
            bgcolor='rgba(255, 255, 255, 0.92)',
            bordercolor='#28a745',
            borderwidth=1,
            borderpad=5
        )

    def _add_events_banner(self, fig, state: dict) -> None:
        """
        Add banner showing active events/disasters at the top inside plot area.

        Args:
            fig: Plotly figure to add annotation to
            state: Current simulation state
        """
        # Check for active conditions
        active_events = []

        sites = state['sites']

        # Check for GNSS outages
        no_gnss_sites = [name for name, s in sites.items()
                        if not s.get('gnss_available', True)]
        if no_gnss_sites:
            if len(no_gnss_sites) <= 3:
                active_events.append(f"⚠️ GPS OUTAGE: {', '.join(no_gnss_sites)}")
            else:
                active_events.append(f"⚠️ GPS OUTAGE: {len(no_gnss_sites)} sites")

        # Check for power outages
        no_power_sites = [name for name, s in sites.items()
                         if not s.get('power_available', True)]
        if no_power_sites:
            active_events.append(f"🔴 POWER OUT: {', '.join(no_power_sites)}")

        # Check for equipment degradation
        degraded_sites = [name for name, s in sites.items()
                         if s.get('equipment_degradation_factor', 1.0) > 1.5]
        if degraded_sites:
            if len(degraded_sites) <= 3:
                active_events.append(f"⚙️ EQUIP ISSUE: {', '.join(degraded_sites)}")
            else:
                active_events.append(f"⚙️ EQUIP ISSUE: {len(degraded_sites)} sites")

        # Add banner if events exist
        if active_events:
            banner_text = " | ".join(active_events)

            fig.add_annotation(
                text=banner_text,
                xref="paper", yref="paper",
                x=0.5, y=0.99,  # Top center, inside plot area
                xanchor='center',
                yanchor='top',
                showarrow=False,
                font=dict(size=11, family=self.theme['font_family'], color=self.theme['events_text_color']),
                align='center',
                bgcolor=self.theme['events_box_bg'],
                bordercolor=self.theme['events_box_border'],
                borderwidth=2,
                borderpad=6
            )

    def _add_enhanced_legend(self, fig) -> None:
        """
        Add comprehensive legend explaining visual elements at top-left inside plot area.

        Args:
            fig: Plotly figure to add annotation to
        """
        legend_text = (
            "<b>Legend:</b><br>"
            "🟢 Good (<1ms)<br>"
            "🟠 Moderate (1-10ms)<br>"
            "🔴 Poor (>10ms)<br>"
            "✕ Power Out<br>"
            "▲ Equipment Issue"
        )

        fig.add_annotation(
            text=legend_text,
            xref="paper", yref="paper",
            x=0.01, y=0.99,
            xanchor='left', yanchor='top',
            showarrow=False,
            font=dict(size=9),
            align='left',
            bgcolor='rgba(248, 249, 250, 0.92)',
            bordercolor='#dee2e6',
            borderwidth=1,
            borderpad=5
        )

    def export_gif(
        self,
        output_path: str,
        start_frame: int = 0,
        end_frame: Optional[int] = None,
        frame_skip: int = 5,
        max_colors: int = 256,
        include_context: bool = True
    ) -> None:
        """
        Export simulation as animated GIF (useful for web/presentations).

        Args:
            output_path: Path to output GIF file
            start_frame: Starting frame index
            end_frame: Ending frame index
            frame_skip: Export every Nth frame (default: 5 for smaller file)
            max_colors: Maximum colors in palette (default: 256)
            include_context: Whether to include status summary and contextual overlays (default: True)

        Note:
            GIFs are limited to 256 colors and larger file sizes.
            Consider using WebM for web use instead.
        """
        if end_frame is None:
            end_frame = len(self.dashboard.engine.history)

        temp_dir = Path('temp_gif_frames')
        temp_dir.mkdir(exist_ok=True)

        try:
            print(f"Generating GIF frames...")

            frame_count = 0
            total_frames = len(self.dashboard.engine.history)
            for i in range(start_frame, end_frame, frame_skip):
                self._render_frame(i, temp_dir, frame_count, include_context, total_frames)
                frame_count += 1

            print(f"Encoding GIF with {max_colors} colors...")

            # Use FFmpeg with palette generation for better quality
            palette_cmd = [
                'ffmpeg', '-y',
                '-i', str(temp_dir / 'frame_%06d.png'),
                '-vf', f'fps={self.fps},scale={self.resolution[0]}:{self.resolution[1]}:flags=lanczos,palettegen=max_colors={max_colors}',
                str(temp_dir / 'palette.png')
            ]
            subprocess.run(palette_cmd, check=True, capture_output=True)

            gif_cmd = [
                'ffmpeg', '-y',
                '-framerate', str(self.fps),
                '-i', str(temp_dir / 'frame_%06d.png'),
                '-i', str(temp_dir / 'palette.png'),
                '-lavfi', f'fps={self.fps},scale={self.resolution[0]}:{self.resolution[1]}:flags=lanczos[x];[x][1:v]paletteuse',
                output_path
            ]
            subprocess.run(gif_cmd, check=True, capture_output=True)

            file_size = Path(output_path).stat().st_size / (1024 * 1024)
            print(f"✓ GIF exported: {output_path} ({file_size:.1f} MB)")

        finally:
            if temp_dir.exists():
                shutil.rmtree(temp_dir)


def quick_export(
    sites_config: str = 'config/sites.json',
    params_config: str = 'config/parameters.yaml',
    strategy: str = 'gnss_only',
    output_path: str = 'simulation.mp4',
    fps: int = 10,
    resolution: Tuple[int, int] = (1920, 1080)
) -> None:
    """
    Quick export function for command-line use.

    Args:
        sites_config: Path to sites configuration
        params_config: Path to parameters configuration
        strategy: Timing strategy to simulate
        output_path: Output video file path
        fps: Frames per second
        resolution: Video resolution

    Example:
        >>> from src.visualization.video_export import quick_export
        >>> quick_export(strategy='gnss_only', output_path='demo.mp4')
    """
    from src.visualization.dashboard import Dashboard

    print("=" * 60)
    print("Nunavut Timing Simulator - Video Export")
    print("=" * 60)

    # Run simulation
    print(f"\n1. Running simulation with {strategy} strategy...")
    dashboard = Dashboard(sites_config, params_config)
    dashboard.run_simulation(strategy)
    print(f"   ✓ Simulation complete: {len(dashboard.engine.history)} frames")

    # Export video
    print(f"\n2. Exporting video...")
    exporter = VideoExporter(dashboard, fps=fps, resolution=resolution)
    exporter.export_video(output_path)

    print("\n" + "=" * 60)
    print("Export complete!")
    print("=" * 60)
