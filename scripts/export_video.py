#!/usr/bin/env python3
"""
Standalone script to export Nunavut Timing Simulator as video.

Usage Examples:
    # Basic export (default settings with context overlays):
    python scripts/export_video.py

    # Custom strategy and output:
    python scripts/export_video.py --strategy hybrid --output hybrid_demo.mp4

    # Target video length (5 minutes):
    python scripts/export_video.py --target-length 300 --output short_demo.mp4

    # 10x speed (compress 48h simulation into shorter video):
    python scripts/export_video.py --speed 10.0 --output fast_demo.mp4

    # High-quality 4K export:
    python scripts/export_video.py --resolution 3840x2160 --quality ultra --fps 30

    # Time-lapse (manual frame skip):
    python scripts/export_video.py --frame-skip 10 --fps 30

    # Export as GIF:
    python scripts/export_video.py --format gif --output demo.gif

    # Education mode with disasters (5-minute video with full context):
    python scripts/export_video.py --education-mode --disasters all --target-length 300

    # Map-only video (no context overlays):
    python scripts/export_video.py --no-context --output map_only.mp4
"""

import sys
import argparse
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from src.visualization.dashboard import Dashboard
from src.visualization.video_export import VideoExporter


def parse_resolution(resolution_str: str) -> tuple:
    """Parse resolution string like '1920x1080' into tuple."""
    try:
        width, height = map(int, resolution_str.split('x'))
        return (width, height)
    except (ValueError, AttributeError):
        raise ValueError(f"Invalid resolution format: {resolution_str}. Use format like '1920x1080'")


def main():
    parser = argparse.ArgumentParser(
        description='Export Nunavut Timing Simulator as video',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Basic export
  %(prog)s --strategy gnss_only --output simulation.mp4

  # 5-minute video (300 seconds)
  %(prog)s --target-length 300 --output short.mp4

  # 10x speed compression
  %(prog)s --speed 10.0 --output fast.mp4

  # High quality 4K
  %(prog)s --resolution 3840x2160 --quality ultra --fps 30

  # Education mode with disasters (5 min)
  %(prog)s --education-mode --disasters all --target-length 300

  # GIF with time-lapse
  %(prog)s --format gif --frame-skip 5 --output demo.gif
        """
    )

    # Simulation settings
    sim_group = parser.add_argument_group('Simulation Settings')
    sim_group.add_argument(
        '--strategy',
        choices=['gnss_only', 'gnss_ptp', 'ntp_satellite', 'hybrid'],
        default='gnss_only',
        help='Timing strategy to simulate (default: gnss_only)'
    )
    sim_group.add_argument(
        '--duration',
        type=int,
        default=48,
        help='Simulation duration in hours (default: 48)'
    )
    sim_group.add_argument(
        '--education-mode',
        action='store_true',
        help='Enable education mode (more visible failures)'
    )
    sim_group.add_argument(
        '--war-mode',
        action='store_true',
        help='Enable war mode (extreme stress testing with very frequent failures)'
    )
    sim_group.add_argument(
        '--disasters',
        type=str,
        help='Comma-separated list of disasters to enable, or "all" (e.g., solar_storm,blizzard)'
    )

    # Video output settings
    video_group = parser.add_argument_group('Video Output Settings')
    video_group.add_argument(
        '--output', '-o',
        default='simulation.mp4',
        help='Output file path (default: simulation.mp4)'
    )
    video_group.add_argument(
        '--format',
        choices=['mp4', 'gif', 'webm'],
        default='mp4',
        help='Output format (default: mp4)'
    )
    video_group.add_argument(
        '--resolution',
        default='1920x1080',
        help='Video resolution in WIDTHxHEIGHT format (default: 1920x1080)'
    )
    video_group.add_argument(
        '--fps',
        type=int,
        default=10,
        help='Frames per second (default: 10)'
    )
    video_group.add_argument(
        '--quality',
        choices=['low', 'medium', 'high', 'ultra'],
        default='high',
        help='Video quality preset (default: high)'
    )
    video_group.add_argument(
        '--speed',
        type=float,
        help='Playback speed multiplier (e.g., 2.0 = 2x speed, 0.5 = half speed). Overrides --frame-skip.'
    )
    video_group.add_argument(
        '--target-length',
        type=int,
        help='Target video length in seconds (e.g., 300 = 5 minutes). Overrides --speed and --frame-skip.'
    )

    # Advanced options
    advanced_group = parser.add_argument_group('Advanced Options')
    advanced_group.add_argument(
        '--frame-skip',
        type=int,
        default=1,
        help='Export every Nth frame for time-lapse effect (default: 1 = all frames)'
    )
    advanced_group.add_argument(
        '--start-frame',
        type=int,
        default=0,
        help='Starting frame index (default: 0)'
    )
    advanced_group.add_argument(
        '--end-frame',
        type=int,
        help='Ending frame index (default: all frames)'
    )
    advanced_group.add_argument(
        '--no-context',
        action='store_true',
        help='Disable contextual overlays (status summary, metrics, events banner, legend)'
    )
    advanced_group.add_argument(
        '--theme',
        choices=['default', 'wargames'],
        default='default',
        help='Visual theme/style (default: default). Options: default (clean professional), wargames (80s retro terminal)'
    )
    advanced_group.add_argument(
        '--codec',
        default='libx264',
        help='Video codec (default: libx264)'
    )

    # Configuration paths
    config_group = parser.add_argument_group('Configuration')
    config_group.add_argument(
        '--sites-config',
        default='config/sites.json',
        help='Path to sites configuration (default: config/sites.json)'
    )
    config_group.add_argument(
        '--params-config',
        default='config/parameters.yaml',
        help='Path to parameters configuration (default: config/parameters.yaml)'
    )

    args = parser.parse_args()

    try:
        resolution = parse_resolution(args.resolution)
    except ValueError as e:
        parser.error(str(e))

    print("=" * 70)
    print("Nunavut Timing Simulator - Video Export")
    print("=" * 70)

    # Step 1: Create and configure dashboard
    print(f"\n[1/3] Setting up simulation...")
    print(f"  Strategy: {args.strategy}")
    print(f"  Duration: {args.duration} hours")
    print(f"  Education mode: {'Enabled' if args.education_mode else 'Disabled'}")
    print(f"  War mode: {'Enabled' if args.war_mode else 'Disabled'}")

    dashboard = Dashboard(args.sites_config, args.params_config)

    if args.education_mode:
        dashboard.engine.education_mode = True

    if args.war_mode:
        dashboard.engine.war_mode = True

    if args.disasters:
        from src.simulation.disaster_catalog import DisasterType

        if args.disasters.lower() == 'all':
            dashboard.engine.event_generator.enabled_disasters = list(DisasterType)
            print(f"  Disasters: All enabled")
        else:
            disaster_names = [d.strip() for d in args.disasters.split(',')]
            enabled = []
            for name in disaster_names:
                try:
                    disaster = DisasterType(name)
                    enabled.append(disaster)
                except ValueError:
                    print(f"  Warning: Unknown disaster '{name}', skipping")
            dashboard.engine.event_generator.enabled_disasters = enabled
            print(f"  Disasters: {', '.join(d.value for d in enabled)}")

    dashboard.engine.duration = args.duration * 3600.0

    # Step 2: Run simulation
    print(f"\n[2/3] Running simulation...")
    dashboard.run_simulation(args.strategy)
    total_frames = len(dashboard.engine.history)
    sim_duration_hours = dashboard.engine.history[-1]['time_hours']
    print(f"  ✓ Simulation complete: {total_frames} frames")
    print(f"  Duration: {sim_duration_hours:.1f} hours")

    # Calculate frame_skip based on --target-length, --speed, or --frame-skip
    frame_skip = args.frame_skip
    calculated_method = "manual"

    if args.target_length:
        # Calculate frame_skip to achieve target video length
        # target_length (seconds) * fps = total frames needed in video
        target_frames = args.target_length * args.fps
        frame_skip = max(1, int(total_frames / target_frames))
        calculated_method = "target-length"
        actual_video_length = (total_frames / frame_skip) / args.fps
        print(f"\n  Calculating frame skip for {args.target_length}s target length:")
        print(f"    Frame skip: {frame_skip}")
        print(f"    Actual video length: {actual_video_length:.1f}s")
    elif args.speed:
        # Calculate frame_skip to achieve desired playback speed
        # speed = 2.0 means video should be 2x faster (show 2x more simulation time per video second)
        # Natural video length (all frames): total_frames / fps
        # Desired video length: natural_length / speed
        # Frames needed: desired_length * fps = (total_frames / fps / speed) * fps = total_frames / speed
        target_frames = int(total_frames / args.speed)
        frame_skip = max(1, int(total_frames / target_frames))
        calculated_method = "speed"
        actual_video_length = (total_frames / frame_skip) / args.fps
        actual_speed = total_frames / (actual_video_length * args.fps)
        print(f"\n  Calculating frame skip for {args.speed}x speed:")
        print(f"    Frame skip: {frame_skip}")
        print(f"    Video length: {actual_video_length:.1f}s ({actual_video_length/60:.1f} min)")
        print(f"    Actual speed: {actual_speed:.1f}x")
        print(f"    ({sim_duration_hours:.1f}h simulation in {actual_video_length:.1f}s video)")

    # Step 3: Export video
    print(f"\n[3/3] Exporting video...")
    print(f"  Format: {args.format.upper()}")
    print(f"  Resolution: {resolution[0]}x{resolution[1]}")
    print(f"  FPS: {args.fps}")
    print(f"  Quality: {args.quality}")
    print(f"  Theme: {args.theme}")
    if frame_skip > 1:
        print(f"  Frame skip: {frame_skip} ({calculated_method})")
    else:
        print(f"  Frame skip: {frame_skip} (all frames)")
    print(f"  Context overlays: {'Enabled' if not args.no_context else 'Disabled'}")

    exporter = VideoExporter(dashboard, fps=args.fps, resolution=resolution, theme=args.theme)

    try:
        if args.format == 'gif':
            exporter.export_gif(
                output_path=args.output,
                start_frame=args.start_frame,
                end_frame=args.end_frame,
                frame_skip=max(frame_skip, 3),  # GIFs need more skip for size
                include_context=not args.no_context
            )
        else:
            exporter.export_video(
                output_path=args.output,
                start_frame=args.start_frame,
                end_frame=args.end_frame,
                frame_skip=frame_skip,
                quality=args.quality,
                include_context=not args.no_context,
                codec=args.codec
            )

        print("\n" + "=" * 70)
        print("✓ Export complete!")
        print("=" * 70)
        print(f"\nOutput: {args.output}")
        print("\nYou can now use this video for:")
        print("  • Presentations and demos")
        print("  • Documentation and tutorials")
        print("  • Social media and marketing")
        print("  • Educational materials")

    except FileNotFoundError as e:
        print(f"\n✗ Error: {e}")
        print("\nTo fix:")
        if 'kaleido' in str(e).lower():
            print("  pip install kaleido")
        if 'ffmpeg' in str(e).lower():
            print("  macOS: brew install ffmpeg")
            print("  Linux: apt-get install ffmpeg")
            print("  Windows: Download from https://ffmpeg.org")
        sys.exit(1)
    except Exception as e:
        print(f"\n✗ Error during export: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
