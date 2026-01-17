# MPEG-TS Encoder with Broadcast Standards

This script uses PyAV to encode video to MPEG-TS format with broadcast-standard PCR (Program Clock Reference) and timing, suitable for professional broadcasting and streaming applications.

## Features

- **Accurate PCR timing**: PCR every 20ms (DVB standard compliant)
- **Proper PAT/PMT tables**: Periodic transmission as per broadcast standards
- **High-precision timestamps**: Microsecond-level PTS/DTS accuracy
- **CBR mode**: Constant bitrate for broadcast compatibility
- **Configurable parameters**: Resolution, frame rate, bitrate, etc.
- **Live streaming support**: Read from stdin, output to stdout for real-time pipelines
- **Flexible input**: Test patterns, file re-encoding, or raw video from ffmpeg

## Broadcast Standards Implemented

### PCR (Program Clock Reference)
- **Period**: 20ms (configurable)
- **Standard**: DVB requires PCR at least every 40ms; we use 20ms for extra accuracy
- **Purpose**: Synchronizes decoder clock with encoder clock

### PSI Tables (Program Specific Information)
- **PAT (Program Association Table)**: Every 100ms
- **PMT (Program Map Table)**: Every 100ms
- **SDT (Service Description Table)**: Every 500ms
- **Standard**: DVB requires PAT/PMT at least every 500ms

### Stream Settings
- **Muxrate**: Constant 10 Mbps (configurable)
- **PID allocation**: Starting from PID 256
- **Header resend**: Enabled for robustness

## Installation

```bash
pip install av numpy
```

## Usage

### Generate Test Pattern Video

```bash
# Create 10-second 1080p25 test pattern
python mpegts_encoder.py -o output.ts

# Custom resolution and frame rate
python mpegts_encoder.py -o output.ts -w 1280 -y 720 -r 30 -d 30

# Higher bitrate for better quality
python mpegts_encoder.py -o output.ts -b 10M -d 60
```

### Re-encode Existing Video

```bash
# Convert existing video to broadcast-standard MPEG-TS
python mpegts_encoder.py -i input.mp4 -o output.ts -b 8M
```

### Live Streaming from stdin

The script can read raw video frames from stdin and output MPEG-TS to stdout, enabling real-time streaming workflows.

#### Basic stdin pipe

```bash
# Pipe raw video from ffmpeg to the encoder
ffmpeg -f lavfi -i testsrc=size=1280x720:rate=25 -t 10 \
  -f rawvideo -pix_fmt yuv420p - | \
  python mpegts_encoder.py --stdin -w 1280 -y 720 -r 25 > output.ts
```

#### Live camera capture

```bash
# Capture from webcam and stream to MPEG-TS
ffmpeg -f v4l2 -i /dev/video0 -s 1920x1080 -r 30 \
  -f rawvideo -pix_fmt yuv420p - | \
  python mpegts_encoder.py --stdin -w 1920 -y 1080 -r 30 -b 8M > stream.ts
```

#### Screen capture

```bash
# Capture screen and encode to MPEG-TS
ffmpeg -f x11grab -i :0.0 -s 1920x1080 -r 25 \
  -f rawvideo -pix_fmt yuv420p - | \
  python mpegts_encoder.py --stdin -w 1920 -y 1080 -r 25 -b 6M > screen.ts
```

#### Network streaming

```bash
# Stream to network using netcat
ffmpeg -f lavfi -i testsrc2=size=1920x1080:rate=30 \
  -f rawvideo -pix_fmt yuv420p - | \
  python mpegts_encoder.py --stdin -w 1920 -y 1080 -r 30 | \
  nc destination.ip.addr 1234
```

#### Live playback

```bash
# Real-time encoding and playback
ffmpeg -f v4l2 -i /dev/video0 -s 1280x720 -r 25 \
  -f rawvideo -pix_fmt yuv420p - | \
  python mpegts_encoder.py --stdin -w 1280 -y 720 -r 25 | \
  ffplay -
```

#### Save and stream simultaneously

```bash
# Use tee to save to file and stream to network
ffmpeg -i input.mp4 -f rawvideo -pix_fmt yuv420p - | \
  python mpegts_encoder.py --stdin -w 1920 -y 1080 -r 25 | \
  tee output.ts | nc streaming.server 1234
```

## Command-Line Options

### Input/Output Options
- `--stdin`: Read raw video frames from stdin (outputs to stdout)
- `-i, --input`: Input video file (optional, generates test pattern if omitted)
- `-o, --output`: Output .ts file (not used with --stdin)

### Video Parameters
- `-w, --width`: Video width in pixels (required for --stdin, default: 1920 for test pattern)
- `-y, --height`: Video height in pixels (required for --stdin, default: 1080 for test pattern)
- `-r, --fps`: Frame rate (required for --stdin, default: 25 for test pattern)
- `-d, --duration`: Duration in seconds for test pattern (default: 10)
- `-b, --bitrate`: Video bitrate, e.g., '5M', '10M' (default: 5M)
- `--pix-fmt`: Pixel format for stdin input (default: yuv420p)

## Technical Details

### PCR Timing
The Program Clock Reference is critical for:
- Decoder synchronization
- Buffer management
- Jitter prevention
- Lip-sync in A/V streams

### Time Base Precision
- **Video time base**: 1/1,000,000 (microsecond precision)
- **PTS calculation**: Frame number × (1,000,000 / fps)
- **DTS handling**: Automatic by encoder for B-frames

### H.264 Encoding Parameters

```python
{
    'preset': 'medium',        # Balance speed/quality
    'profile': 'high',         # High profile for better compression
    'level': '4.1',           # Supports up to 1080p60
    'g': fps * 2,             # GOP size: 2 seconds
    'keyint_min': fps,        # Minimum GOP size
    'bf': 3,                  # B-frames for efficiency
    'x264opts': 'nal-hrd=cbr:force-cfr=1'  # CBR + constant frame rate
}
```

### MPEG-TS Muxer Parameters

```python
{
    'pcr_period': '20',              # PCR every 20ms
    'muxrate': '10000000',           # 10 Mbps constant muxrate
    'sdt_period': '500',             # SDT every 500ms
    'pat_period': '100',             # PAT every 100ms
    'pmt_period': '100',             # PMT every 100ms
    'mpegts_flags': 'resend_headers', # Periodic header resend
    'mpegts_copyts': '1',            # Preserve timestamps
}
```

## Verification

You can verify the MPEG-TS output using FFmpeg tools:

```bash
# Analyze stream structure
ffprobe -show_packets -show_streams output.ts

# Check PCR timing
ffprobe -show_packets -select_streams v -print_format json output.ts | grep pcr

# Play the file
ffplay output.ts

# Convert to other formats
ffmpeg -i output.ts -c copy output.mp4
```

## Common Use Cases

### 1. Broadcasting
- Television broadcast transmission
- IPTV streaming
- Cable/satellite distribution

### 2. Professional Video
- Studio playout systems
- Video editing workflows
- Archive systems

### 3. Live Streaming
- HLS/DASH segment generation
- DVB streaming
- OTT platforms
- Real-time camera/screen capture
- Network broadcasting (UDP/TCP)
- Live event streaming

## Standards Compliance

This encoder follows these standards:
- **ISO/IEC 13818-1**: MPEG-2 Systems (Transport Streams)
- **ITU-T H.222.0**: Generic coding of moving pictures
- **DVB**: Digital Video Broadcasting standards
- **ATSC**: Advanced Television Systems Committee (US)

## Advanced Configuration

### Custom PCR Period

For specialized applications, modify the `pcr_period`:

```python
container.options = {
    'pcr_period': '10',  # More frequent PCR (every 10ms)
    # ... other options
}
```

### Variable Bitrate (VBR)

For non-broadcast applications, you can use VBR:

```python
video_stream.options = {
    'preset': 'medium',
    'crf': '23',  # Quality-based encoding
    # Remove 'x264opts' CBR constraint
}
```

### Multiple Audio Tracks

```python
audio_en = container.add_stream('aac', rate=48000)
audio_es = container.add_stream('aac', rate=48000)
# Configure each stream separately
```

## Troubleshooting

### Issue: Discontinuity errors
**Solution**: Ensure constant frame rate and proper PTS progression

### Issue: Audio/video sync problems
**Solution**: Verify PCR period is ≤40ms and PTS values are accurate

### Issue: Buffer underflow/overflow
**Solution**: Check muxrate matches total bitrate of all streams

## Performance Notes

- Test pattern generation: ~100-200 fps encoding speed
- Re-encoding from file: Depends on input complexity and CPU
- Memory usage: ~100-500 MB for typical HD streams
- Disk I/O: Sequential writes, typically not a bottleneck

## stdin Streaming Architecture

### How it Works

1. **FFmpeg** captures/decodes video and outputs raw YUV420p frames to stdout
2. **mpegts_encoder.py** reads raw frames from stdin, encodes to H.264, and muxes to MPEG-TS
3. Output MPEG-TS stream goes to stdout for piping to other tools

### Frame Format

The stdin mode expects raw video in **YUV420p** format:
- **Y plane**: width × height bytes (luminance)
- **U plane**: (width/2) × (height/2) bytes (chrominance)
- **V plane**: (width/2) × (height/2) bytes (chrominance)
- **Total**: width × height × 1.5 bytes per frame

### Performance Considerations

- **Latency**: Minimal buffering, near real-time encoding
- **Throughput**: Depends on resolution and CPU, typically 25-50 fps for 1080p on modern CPUs
- **Memory**: Low memory footprint, processes frames one at a time
- **Pipe buffer**: Uses OS pipe buffers efficiently, no additional buffering

### Error Handling

The stdin mode handles:
- **EOF detection**: Clean shutdown when input stream ends
- **Broken pipe**: Graceful termination if downstream consumer stops
- **Incomplete frames**: Warning and proper stream finalization
- **Keyboard interrupt**: Ctrl+C handling with encoder flush

## Future Enhancements

- [ ] Support for AC-3/E-AC-3 audio in stdin mode
- [ ] Additional pixel formats (NV12, YUV422p)
- [ ] Teletext/subtitle stream insertion
- [ ] Multiple video streams (multi-angle)
- [ ] SCTE-35 ad insertion markers
- [ ] DVB subtitles support

## License

This script is provided as-is for educational and professional use.

## References

- [FFmpeg MPEG-TS Muxer Documentation](https://ffmpeg.org/ffmpeg-formats.html#mpegts)
- [PyAV Documentation](https://pyav.org/)
- [ISO/IEC 13818-1 Standard](https://www.iso.org/standard/74427.html)
- [DVB Standards](https://www.dvb.org/)
