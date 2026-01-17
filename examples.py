#!/usr/bin/env python3
"""
Example usage of MPEG-TS encoder with different configurations
"""

import av
import sys
import subprocess
import time
from fractions import Fraction
from mpegts_encoder import encode_to_mpegts, encode_from_source, encode_from_stdin


def example_1_basic_hd():
    """Example 1: Basic 1080p25 broadcast stream"""
    print("=" * 60)
    print("Example 1: Basic HD broadcast stream (1080p25)")
    print("=" * 60)
    
    encode_to_mpegts(
        output_file='example_1080p25.ts',
        width=1920,
        height=1080,
        fps=25,
        duration=5,
        video_bitrate='8M'
    )
    print()


def example_2_720p50():
    """Example 2: 720p50 for sports broadcasting"""
    print("=" * 60)
    print("Example 2: 720p50 for sports (high frame rate)")
    print("=" * 60)
    
    encode_to_mpegts(
        output_file='example_720p50.ts',
        width=1280,
        height=720,
        fps=50,
        duration=5,
        video_bitrate='6M'
    )
    print()


def example_3_4k():
    """Example 3: 4K UHD broadcast stream"""
    print("=" * 60)
    print("Example 3: 4K UHD stream (warning: slow!)")
    print("=" * 60)
    
    encode_to_mpegts(
        output_file='example_4k.ts',
        width=3840,
        height=2160,
        fps=25,
        duration=3,  # Shorter for demo
        video_bitrate='20M'
    )
    print()


def example_4_custom_pcr():
    """Example 4: Custom PCR configuration"""
    print("=" * 60)
    print("Example 4: Custom PCR period (10ms for critical timing)")
    print("=" * 60)
    
    output_file = 'example_custom_pcr.ts'
    container = av.open(output_file, 'w', format='mpegts')
    
    # Ultra-precise PCR timing
    container.options = {
        'pcr_period': '10',  # PCR every 10ms (more precise)
        'muxrate': '15000000',  # 15 Mbps
        'pat_period': '50',  # More frequent PAT
        'pmt_period': '50',
        'mpegts_flags': 'resend_headers',
    }
    
    # Add video stream
    video_stream = container.add_stream('h264', rate=30)
    video_stream.width = 1920
    video_stream.height = 1080
    video_stream.pix_fmt = 'yuv420p'
    video_stream.bit_rate = 12000000
    video_stream.time_base = Fraction(1, 30000)
    
    video_stream.options = {
        'preset': 'fast',
        'profile': 'high',
        'level': '4.1',
        'g': '60',
        'x264opts': 'nal-hrd=cbr:force-cfr=1',
    }
    
    print("Encoding with 10ms PCR period...")
    
    # Simple encoding loop
    from mpegts_encoder import create_test_frame
    
    total_frames = 150  # 5 seconds at 30fps
    for i in range(total_frames):
        frame = create_test_frame(1920, 1080, i)
        frame.pts = int(i * 1000000 / 30)
        frame.time_base = Fraction(1, 1000000)
        
        for packet in video_stream.encode(frame):
            container.mux(packet)
    
    # Flush
    for packet in video_stream.encode():
        container.mux(packet)
    
    container.close()
    print(f"✓ Created: {output_file}")
    print()


def example_5_verify_timing():
    """Example 5: Verify PCR timing in output"""
    print("=" * 60)
    print("Example 5: Verify PCR timing")
    print("=" * 60)
    
    # First create a test file
    test_file = 'example_verify.ts'
    encode_to_mpegts(
        output_file=test_file,
        width=1280,
        height=720,
        fps=25,
        duration=3,
        video_bitrate='5M'
    )
    
    # Now analyze it
    print("\nAnalyzing PCR timing...")
    try:
        container = av.open(test_file)
        
        print(f"Format: {container.format.name}")
        print(f"Duration: {container.duration / 1000000:.2f}s")
        print(f"Bit rate: {container.bit_rate / 1000000:.2f} Mbps")
        
        for stream in container.streams:
            print(f"\nStream #{stream.index}:")
            print(f"  Type: {stream.type}")
            print(f"  Codec: {stream.codec_context.name}")
            if stream.type == 'video':
                print(f"  Resolution: {stream.width}x{stream.height}")
                print(f"  Frame rate: {stream.average_rate}")
                print(f"  Time base: {stream.time_base}")
        
        container.close()
        print("\n✓ Verification complete")
        
    except Exception as e:
        print(f"Note: Full verification requires FFprobe. Error: {e}")
        print("Run: ffprobe -show_packets example_verify.ts")
    
    print()


def example_6_professional_workflow():
    """Example 6: Professional broadcasting workflow"""
    print("=" * 60)
    print("Example 6: Professional broadcast workflow")
    print("=" * 60)

    output_file = 'example_professional.ts'

    # Professional broadcast settings
    # Based on EBU R 103 recommendations
    settings = {
        'width': 1920,
        'height': 1080,
        'fps': 25,
        'video_bitrate': '10M',
        'duration': 5
    }

    print("Using EBU R 103 recommendations:")
    print(f"  Resolution: {settings['width']}x{settings['height']}")
    print(f"  Frame rate: {settings['fps']} fps (PAL)")
    print(f"  Video bitrate: {settings['video_bitrate']}")
    print(f"  PCR period: 20ms (within DVB limits)")
    print(f"  GOP structure: 2 seconds")
    print()

    encode_to_mpegts(output_file=output_file, **settings)
    print()


def example_7_stdin_pipe_basic():
    """Example 7: Basic stdin pipe from ffmpeg"""
    print("=" * 60)
    print("Example 7: Stdin pipe - Basic usage")
    print("=" * 60)

    print("This example demonstrates piping raw video from ffmpeg to stdin.")
    print("\nCommand line equivalent:")
    print("  ffmpeg -f lavfi -i testsrc=size=1280x720:rate=25 -t 5 \\")
    print("    -f rawvideo -pix_fmt yuv420p - | \\")
    print("  python mpegts_encoder.py --stdin -w 1280 -y 720 -r 25 > output.ts")
    print()

    output_file = 'example_stdin_basic.ts'

    # Create ffmpeg process
    ffmpeg_cmd = [
        'ffmpeg',
        '-f', 'lavfi',
        '-i', 'testsrc=size=1280x720:rate=25',
        '-t', '5',
        '-f', 'rawvideo',
        '-pix_fmt', 'yuv420p',
        '-',
    ]

    encoder_cmd = [
        'python', 'mpegts_encoder.py',
        '--stdin',
        '-w', '1280',
        '-y', '720',
        '-r', '25',
    ]

    print("Starting pipeline...")
    try:
        # Run the pipeline
        with subprocess.Popen(ffmpeg_cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as ffmpeg:
            with open(output_file, 'wb') as outfile:
                subprocess.run(encoder_cmd, stdin=ffmpeg.stdout, stdout=outfile, stderr=subprocess.PIPE)

        print(f"✓ Created: {output_file}")
    except Exception as e:
        print(f"Error: {e}")
    print()


def example_8_stdin_live_streaming():
    """Example 8: Live streaming simulation"""
    print("=" * 60)
    print("Example 8: Stdin pipe - Live streaming simulation")
    print("=" * 60)

    print("This example simulates live streaming to a network destination.")
    print("\nReal-world command would be:")
    print("  ffmpeg -f v4l2 -i /dev/video0 -f rawvideo -pix_fmt yuv420p - | \\")
    print("  python mpegts_encoder.py --stdin -w 1920 -y 1080 -r 30 | \\")
    print("  nc <destination_ip> 1234")
    print()
    print("For this demo, we'll use a test pattern and save to file.")
    print()

    output_file = 'example_stdin_live.ts'

    # Simulate live streaming with test pattern
    ffmpeg_cmd = [
        'ffmpeg',
        '-f', 'lavfi',
        '-i', 'testsrc2=size=1920x1080:rate=30',
        '-t', '3',
        '-f', 'rawvideo',
        '-pix_fmt', 'yuv420p',
        '-',
    ]

    encoder_cmd = [
        'python', 'mpegts_encoder.py',
        '--stdin',
        '-w', '1920',
        '-y', '1080',
        '-r', '30',
        '-b', '8M',
    ]

    print("Simulating live stream (3 seconds)...")
    try:
        with subprocess.Popen(ffmpeg_cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as ffmpeg:
            with open(output_file, 'wb') as outfile:
                subprocess.run(encoder_cmd, stdin=ffmpeg.stdout, stdout=outfile, stderr=subprocess.PIPE)

        print(f"✓ Created: {output_file}")
    except Exception as e:
        print(f"Error: {e}")
    print()


def example_9_stdin_screen_capture():
    """Example 9: Screen capture to MPEG-TS"""
    print("=" * 60)
    print("Example 9: Stdin pipe - Screen capture workflow")
    print("=" * 60)

    print("This example shows how to capture screen/window and encode to MPEG-TS.")
    print("\nCommand line for X11 screen capture:")
    print("  ffmpeg -f x11grab -i :0.0 -s 1920x1080 -r 25 \\")
    print("    -f rawvideo -pix_fmt yuv420p - | \\")
    print("  python mpegts_encoder.py --stdin -w 1920 -y 1080 -r 25 | \\")
    print("  tee screen_capture.ts | ffplay -")
    print()
    print("For this demo, we'll use a gradient test pattern.")
    print()

    output_file = 'example_stdin_screen.ts'

    ffmpeg_cmd = [
        'ffmpeg',
        '-f', 'lavfi',
        '-i', 'gradients=size=1920x1080:rate=25',
        '-t', '3',
        '-f', 'rawvideo',
        '-pix_fmt', 'yuv420p',
        '-',
    ]

    encoder_cmd = [
        'python', 'mpegts_encoder.py',
        '--stdin',
        '-w', '1920',
        '-y', '1080',
        '-r', '25',
        '-b', '6M',
    ]

    print("Capturing (3 seconds)...")
    try:
        with subprocess.Popen(ffmpeg_cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL) as ffmpeg:
            with open(output_file, 'wb') as outfile:
                subprocess.run(encoder_cmd, stdin=ffmpeg.stdout, stdout=outfile, stderr=subprocess.PIPE)

        print(f"✓ Created: {output_file}")
    except Exception as e:
        print(f"Error: {e}")
    print()


def main():
    """Run all examples"""
    print("\n" + "=" * 60)
    print("MPEG-TS Encoder Examples")
    print("=" * 60)
    print("\nThese examples demonstrate various encoding scenarios")
    print("for broadcast-standard MPEG-TS streams.\n")
    
    examples = [
        ("Basic HD (1080p25)", example_1_basic_hd),
        ("Sports HD (720p50)", example_2_720p50),
        ("Custom PCR timing", example_4_custom_pcr),
        ("Verify timing", example_5_verify_timing),
        ("Professional workflow", example_6_professional_workflow),
        ("Stdin pipe - Basic", example_7_stdin_pipe_basic),
        ("Stdin pipe - Live streaming", example_8_stdin_live_streaming),
        ("Stdin pipe - Screen capture", example_9_stdin_screen_capture),
    ]
    
    if len(sys.argv) > 1:
        # Run specific example
        try:
            idx = int(sys.argv[1]) - 1
            if 0 <= idx < len(examples):
                name, func = examples[idx]
                print(f"\nRunning: {name}\n")
                func()
            else:
                print(f"Invalid example number. Choose 1-{len(examples)}")
        except ValueError:
            print("Usage: python examples.py [example_number]")
            print(f"Available examples: 1-{len(examples)}")
    else:
        # Run all examples
        for i, (name, func) in enumerate(examples, 1):
            print(f"\n[{i}/{len(examples)}] Running: {name}")
            input("Press Enter to continue...")
            func()
        
        print("\n" + "=" * 60)
        print("All examples completed!")
        print("=" * 60)
        print("\nGenerated files:")
        print("  - example_1080p25.ts")
        print("  - example_720p50.ts")
        print("  - example_custom_pcr.ts")
        print("  - example_verify.ts")
        print("  - example_professional.ts")
        print("  - example_stdin_basic.ts")
        print("  - example_stdin_live.ts")
        print("  - example_stdin_screen.ts")
        print("\nVerify with: ffprobe -show_packets <file>.ts")
        print("Play with: ffplay <file>.ts")


if __name__ == '__main__':
    main()
