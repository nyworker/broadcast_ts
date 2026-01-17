#!/usr/bin/env python3
"""
MPEG-TS Encoder with Broadcast Standard PCR and Timing
Uses PyAV to encode video to MPEG-TS with accurate Program Clock Reference (PCR)
"""

import av
import numpy as np
import argparse
import sys
from fractions import Fraction


def create_test_frame(width, height, frame_num, pix_fmt='yuv420p'):
    """Generate a test pattern frame with frame counter"""
    # Create a simple gradient pattern with frame number
    frame = av.VideoFrame(width, height, pix_fmt)
    
    # Generate test pattern (grayscale gradient)
    y_plane = np.zeros((height, width), dtype=np.uint8)
    for i in range(height):
        y_plane[i, :] = int((i / height) * 255)
    
    # Add frame number visualization (simple approach)
    y_plane[10:50, 10:100] = (frame_num % 256)
    
    frame.planes[0].update(y_plane.tobytes())
    
    # U and V planes (neutral gray for YUV420p)
    if pix_fmt == 'yuv420p':
        uv_plane = np.full((height // 2, width // 2), 128, dtype=np.uint8)
        frame.planes[1].update(uv_plane.tobytes())
        frame.planes[2].update(uv_plane.tobytes())
    
    return frame


def encode_to_mpegts(output_file, width=1920, height=1080, fps=25, duration=10,
                     video_bitrate='5M', audio=False):
    """
    Encode video to MPEG-TS with broadcast-standard settings
    
    Args:
        output_file: Output .ts file path
        width: Video width
        height: Video height
        fps: Frames per second
        duration: Duration in seconds
        video_bitrate: Video bitrate (e.g., '5M', '10M')
        audio: Whether to include audio track
    """
    
    # Configure MPEG-TS muxer options for broadcast standards
    mpegts_options = {
        # PCR (Program Clock Reference) settings - critical for broadcast
        'pcr_period': '20',  # PCR every 20ms (DVB standard requires max 40ms)
        'muxrate': '10000000',  # Constant muxrate in bits/sec (10 Mbps)

        # PAT/PMT repetition (DVB standards)
        'sdt_period': '500',  # Service Description Table period (ms)
        'pat_period': '100',  # Program Association Table every 100ms
        'pmt_period': '100',  # Program Map Table every 100ms

        # Additional TS settings
        'mpegts_flags': 'resend_headers',  # Resend PAT/PMT periodically
        'mpegts_copyts': '1',  # Copy timestamps
        'mpegts_start_pid': '256',  # Starting PID for streams
    }

    # Open output container with MPEG-TS format
    container = av.open(output_file, 'w', format='mpegts', options=mpegts_options)
    
    # Add video stream
    video_stream = container.add_stream('h264', rate=fps)
    video_stream.width = width
    video_stream.height = height
    video_stream.pix_fmt = 'yuv420p'
    video_stream.bit_rate = int(video_bitrate.replace('M', '000000').replace('k', '000'))
    video_stream.time_base = Fraction(1, fps * 1000)  # Microsecond precision
    
    # H.264 encoder options for broadcast quality
    video_stream.options = {
        'preset': 'medium',
        'tune': 'film',
        'profile': 'high',
        'level': '4.1',
        'g': str(fps * 2),  # GOP size: 2 seconds
        'keyint_min': str(fps),  # Minimum GOP size
        'sc_threshold': '40',  # Scene change threshold
        'bf': '3',  # B-frames
        'refs': '3',  # Reference frames
        'crf': '18',  # Constant Rate Factor (high quality)
        'x264opts': 'nal-hrd=cbr:force-cfr=1',  # CBR mode for broadcast
    }
    
    audio_stream = None
    if audio:
        # Add audio stream (AAC)
        audio_stream = container.add_stream('aac', rate=48000)
        audio_stream.channels = 2
        audio_stream.bit_rate = 128000
        audio_stream.time_base = Fraction(1, 48000)
    
    total_frames = int(duration * fps)
    
    print(f"Encoding {total_frames} frames to MPEG-TS...")
    print(f"Resolution: {width}x{height} @ {fps} fps")
    print(f"Video bitrate: {video_bitrate}")
    print(f"PCR period: 20ms (broadcast standard)")
    
    # Encoding loop
    for frame_num in range(total_frames):
        # Generate test frame
        frame = create_test_frame(width, height, frame_num)
        
        # Set presentation timestamp (PTS) with high precision
        # PTS in time_base units (microseconds)
        pts = int(frame_num * 1000000 / fps)
        frame.pts = pts
        frame.time_base = Fraction(1, 1000000)  # Microsecond time base
        
        # Encode frame
        for packet in video_stream.encode(frame):
            # Ensure proper PCR/PTS/DTS alignment
            container.mux(packet)
        
        if frame_num % fps == 0:
            print(f"Encoded {frame_num}/{total_frames} frames ({frame_num/fps:.1f}s)")
    
    # Flush remaining frames
    for packet in video_stream.encode():
        container.mux(packet)
    
    print(f"Finalizing MPEG-TS file...")
    container.close()
    print(f"✓ Encoding complete: {output_file}")


def encode_from_source(input_file, output_file, video_bitrate='5M'):
    """
    Re-encode existing video file to broadcast-standard MPEG-TS
    
    Args:
        input_file: Input video file
        output_file: Output .ts file
        video_bitrate: Target video bitrate
    """
    
    # Open input
    input_container = av.open(input_file)
    input_video = input_container.streams.video[0]

    # Configure MPEG-TS muxer for broadcast
    mpegts_options = {
        'pcr_period': '20',
        'muxrate': '10000000',
        'sdt_period': '500',
        'pat_period': '100',
        'pmt_period': '100',
        'mpegts_flags': 'resend_headers',
        'mpegts_copyts': '1',
    }

    # Open output with MPEG-TS format
    output_container = av.open(output_file, 'w', format='mpegts', options=mpegts_options)
    
    # Add video stream matching input properties
    output_video = output_container.add_stream('h264', rate=input_video.average_rate)
    output_video.width = input_video.width
    output_video.height = input_video.height
    output_video.pix_fmt = 'yuv420p'
    output_video.bit_rate = int(video_bitrate.replace('M', '000000').replace('k', '000'))
    output_video.time_base = Fraction(1, int(input_video.average_rate) * 1000)
    
    output_video.options = {
        'preset': 'medium',
        'profile': 'high',
        'level': '4.1',
        'g': str(int(input_video.average_rate) * 2),
        'x264opts': 'nal-hrd=cbr:force-cfr=1',
    }
    
    print(f"Re-encoding {input_file} to MPEG-TS...")
    print(f"Input: {input_video.width}x{input_video.height} @ {input_video.average_rate} fps")
    
    frame_count = 0
    for packet in input_container.demux(input_video):
        for frame in packet.decode():
            # Re-timestamp frame for accurate timing
            frame.pts = int(frame_count * 1000000 / float(input_video.average_rate))
            frame.time_base = Fraction(1, 1000000)
            
            for out_packet in output_video.encode(frame):
                output_container.mux(out_packet)
            
            frame_count += 1
            if frame_count % int(input_video.average_rate) == 0:
                print(f"Processed {frame_count} frames ({frame_count/float(input_video.average_rate):.1f}s)")
    
    # Flush
    for packet in output_video.encode():
        output_container.mux(packet)
    
    output_container.close()
    input_container.close()
    
    print(f"✓ Re-encoding complete: {output_file}")


def encode_from_stdin(width, height, fps, pix_fmt='yuv420p', video_bitrate='5M'):
    """
    Encode raw video frames from stdin to broadcast-standard MPEG-TS on stdout

    Args:
        width: Video width
        height: Video height
        fps: Frames per second
        pix_fmt: Pixel format (default: yuv420p)
        video_bitrate: Video bitrate (e.g., '5M', '10M')
    """

    # Calculate frame size based on pixel format
    if pix_fmt == 'yuv420p':
        # Y plane: width * height
        # U plane: (width/2) * (height/2)
        # V plane: (width/2) * (height/2)
        frame_size = int(width * height * 1.5)
    else:
        print(f"Error: Unsupported pixel format '{pix_fmt}'. Only yuv420p is currently supported.",
              file=sys.stderr)
        sys.exit(1)

    # Configure MPEG-TS muxer options for broadcast
    mpegts_options = {
        'pcr_period': '20',
        'muxrate': '10000000',
        'sdt_period': '500',
        'pat_period': '100',
        'pmt_period': '100',
        'mpegts_flags': 'resend_headers',
        'mpegts_copyts': '1',
        'mpegts_start_pid': '256',
    }

    # Open output to stdout using pipe: protocol
    try:
        output_container = av.open('pipe:', 'w', format='mpegts', options=mpegts_options)
    except Exception as e:
        print(f"Error: Failed to open output pipe: {e}", file=sys.stderr)
        sys.exit(1)

    # Add video stream
    video_stream = output_container.add_stream('h264', rate=fps)
    video_stream.width = width
    video_stream.height = height
    video_stream.pix_fmt = pix_fmt
    video_stream.bit_rate = int(video_bitrate.replace('M', '000000').replace('k', '000'))
    video_stream.time_base = Fraction(1, fps * 1000)

    # H.264 encoder options for broadcast quality
    video_stream.options = {
        'preset': 'medium',
        'tune': 'film',
        'profile': 'high',
        'level': '4.1',
        'g': str(fps * 2),  # GOP size: 2 seconds
        'keyint_min': str(fps),
        'sc_threshold': '40',
        'bf': '3',
        'refs': '3',
        'crf': '18',
        'x264opts': 'nal-hrd=cbr:force-cfr=1',
    }

    print(f"Reading raw {pix_fmt} frames from stdin...", file=sys.stderr)
    print(f"Resolution: {width}x{height} @ {fps} fps", file=sys.stderr)
    print(f"Frame size: {frame_size} bytes", file=sys.stderr)
    print(f"Video bitrate: {video_bitrate}", file=sys.stderr)
    print(f"Outputting MPEG-TS stream to stdout...", file=sys.stderr)

    frame_num = 0

    try:
        while True:
            # Read one frame worth of data from stdin
            frame_data = sys.stdin.buffer.read(frame_size)

            # Check for EOF or incomplete frame
            if len(frame_data) == 0:
                # Clean EOF
                break
            elif len(frame_data) < frame_size:
                print(f"Warning: Incomplete frame read ({len(frame_data)}/{frame_size} bytes). "
                      f"Ending stream.", file=sys.stderr)
                break

            # Create VideoFrame and populate with raw data
            frame = av.VideoFrame(width, height, pix_fmt)

            # Calculate plane sizes for yuv420p
            y_size = width * height
            uv_size = (width // 2) * (height // 2)

            # Update Y plane
            frame.planes[0].update(frame_data[0:y_size])

            # Update U plane
            frame.planes[1].update(frame_data[y_size:y_size + uv_size])

            # Update V plane
            frame.planes[2].update(frame_data[y_size + uv_size:y_size + 2 * uv_size])

            # Set presentation timestamp (PTS) with microsecond precision
            pts = int(frame_num * 1000000 / fps)
            frame.pts = pts
            frame.time_base = Fraction(1, 1000000)

            # Encode frame
            for packet in video_stream.encode(frame):
                output_container.mux(packet)

            frame_num += 1

            # Progress update every second
            if frame_num % fps == 0:
                print(f"Processed {frame_num} frames ({frame_num/fps:.1f}s)", file=sys.stderr)

    except KeyboardInterrupt:
        print(f"\nInterrupted by user. Flushing encoder...", file=sys.stderr)
    except BrokenPipeError:
        print(f"\nOutput pipe broken. Ending stream.", file=sys.stderr)
    except Exception as e:
        print(f"Error during encoding: {e}", file=sys.stderr)
        raise
    finally:
        # Flush remaining frames
        try:
            for packet in video_stream.encode():
                output_container.mux(packet)
        except:
            pass  # Ignore errors during flush if pipe is broken

        try:
            output_container.close()
        except:
            pass  # Ignore errors during close if pipe is broken

        print(f"Encoded {frame_num} frames total ({frame_num/fps:.1f}s)", file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(
        description='Encode video to MPEG-TS with broadcast-standard PCR and timing'
    )
    parser.add_argument('--stdin', action='store_true',
                        help='Read raw video frames from stdin (requires -w, -y, -r)')
    parser.add_argument('-i', '--input', help='Input video file (optional, generates test pattern if omitted)')
    parser.add_argument('-o', '--output', help='Output .ts file (not used with --stdin, outputs to stdout)')
    parser.add_argument('-w', '--width', type=int, help='Video width (required for --stdin, default: 1920 for test pattern)')
    parser.add_argument('-y', '--height', type=int, help='Video height (required for --stdin, default: 1080 for test pattern)')
    parser.add_argument('-r', '--fps', type=int, help='Frame rate (required for --stdin, default: 25 for test pattern)')
    parser.add_argument('-d', '--duration', type=int, default=10, help='Duration in seconds (default: 10, only for test pattern)')
    parser.add_argument('-b', '--bitrate', default='5M', help='Video bitrate (default: 5M)')
    parser.add_argument('--pix-fmt', default='yuv420p', help='Pixel format for stdin input (default: yuv420p)')

    args = parser.parse_args()

    # Handle stdin mode
    if args.stdin:
        # Validate required parameters for stdin mode
        if not (args.width and args.height and args.fps):
            parser.error("--stdin requires -w/--width, -y/--height, and -r/--fps")

        encode_from_stdin(
            width=args.width,
            height=args.height,
            fps=args.fps,
            pix_fmt=args.pix_fmt,
            video_bitrate=args.bitrate
        )

    # Handle input file re-encoding
    elif args.input:
        if not args.output:
            parser.error("-i/--input requires -o/--output")
        encode_from_source(args.input, args.output, args.bitrate)

    # Generate test pattern
    else:
        if not args.output:
            parser.error("Test pattern mode requires -o/--output")

        encode_to_mpegts(
            args.output,
            width=args.width or 1920,
            height=args.height or 1080,
            fps=args.fps or 25,
            duration=args.duration,
            video_bitrate=args.bitrate
        )


if __name__ == '__main__':
    main()
