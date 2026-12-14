# JSON ↔ MIDI Converter

A lightweight, bidirectional Python converter for transforming JSON files into Standard MIDI Files (`.mid` / `.midi`) and MIDI files back into JSON.

Built entirely with Python's standard library. No external dependencies or third-party packages required.

## Features

- **JSON to MIDI:** Convert structured JSON data into Standard MIDI Files.
- **MIDI to JSON:** Convert Standard MIDI Files into readable, structured JSON.
- **Bidirectional conversion:** Automatically detects the input format based on its file extension.
- **MIDI event support:**
  - Note On / Note Off
  - Control Change
  - Program Change
  - Pitch Wheel
  - Polyphonic Aftertouch
  - Channel Pressure
  - Track Names
  - Tempo Changes
  - Time Signatures
  - Key Signatures
  - MIDI Port Events
  - System Exclusive (SysEx) Events
  - General Meta Events
- **Multiple MIDI tracks:** Supports MIDI formats 0, 1 and 2.
- **Running status support:** Reads MIDI files using MIDI running status.
- **Automatic output naming:** Generates the converted file alongside the original input file.
- **Path awareness:** Resolves relative input paths using the directory containing the Python script, rather than relying on the current working directory.

## Requirements

- Python 3.x
- No external libraries.
- No `pip install` required.
- No internet connection required.

All imports belong to Python's standard library:

- `argparse`
- `json`
- `struct`
- `pathlib`

## Usage

### Option 1: Double-click

Double-click the Python script to launch it.

When no command-line argument is supplied, the program asks for the input filename in the console.

Enter the path to a supported JSON or MIDI file.

### Option 2: Command line

Convert JSON to MIDI:

```bash
python converter.py example.json
```

Convert MIDI to JSON:

```bash
python converter.py example.mid
```

Specify an output filename:

```bash
python converter.py example.json -o output.mid
```

The converter automatically determines the conversion direction from the input file extension.

## Output

Unless an output filename is specified, the converted file is saved alongside the original file.

Examples:

```text
example.json → example.mid
example.mid  → example.json
```

## JSON Structure

The JSON format uses a structured representation of MIDI tracks and events.

Example:

```json
{
  "type": 1,
  "ticks_per_beat": 480,
  "tracks": [
    {
      "events": [
        {
          "time": 0,
          "type": "track_name",
          "name": "Piano"
        },
        {
          "time": 0,
          "type": "note_on",
          "channel": 0,
          "note": 60,
          "velocity": 100
        },
        {
          "time": 480,
          "type": "note_off",
          "channel": 0,
          "note": 60,
          "velocity": 0
        },
        {
          "time": 0,
          "type": "end_of_track"
        }
      ]
    }
  ]
}
```

### Event Timing

Event times represent MIDI delta times in ticks, not absolute timestamps.

The `ticks_per_beat` field determines the number of ticks per quarter note.

### MIDI Formats

The `type` field specifies the MIDI file format:

- `0` — Single-track MIDI.
- `1` — Multi-track synchronous MIDI.
- `2` — Multi-track asynchronous MIDI.

## Notes and Limitations

- SMPTE-based MIDI time division is not supported.
- MIDI delta times must be within the Standard MIDI File variable-length quantity range.
- MIDI channel numbers range from 0 to 15.
- MIDI key signatures are represented using conventional major and minor key names.
- Input JSON must follow the expected structure.
- Unsupported MIDI events or malformed data will produce an error.

## Project Structure

```text
project/
│
├── converter.py
├── README.md
│
├── example.json
└── example.mid
```

## License

Free to use, modify and distribute. Add an appropriate license file if formal licensing terms are required.
