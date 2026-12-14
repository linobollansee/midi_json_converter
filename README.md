# MIDI JSON Converter

A lightweight, bidirectional MIDI and JSON converter written entirely in Python.

Convert Standard MIDI Files (`.mid`, `.midi`) into readable JSON and JSON MIDI event data back into Standard MIDI Files.

No external libraries or dependencies required.

## Features

- **JSON → MIDI:** Convert JSON event data into standard MIDI files.
- **MIDI → JSON:** Decode MIDI files into structured JSON.
- Automatic conversion direction based on file extension.
- Multiple track support.
- MIDI running status decoding.
- Delta-time preservation.
- Tempo, time signature, and key signature support.
- Track names and MIDI port events.
- System Exclusive (SysEx) event support.
- Unknown MIDI meta events preserved as hexadecimal data.
- Custom output filenames.
- Interactive mode when no input file is provided.

## Requirements

- Python 3.6+
- Python standard library only.
- No external dependencies.

## Installation

Download `midi_json_converter.py` or clone this repository.

No installation or package setup is necessary.

## Usage

### JSON → MIDI

```bash
python midi_json_converter.py song.json
```

Creates:

```text
song.mid
```

### MIDI → JSON

```bash
python midi_json_converter.py song.mid
```

Creates:

```text
song.json
```

### Custom output filename

Use `-o` or `--output` to specify the output filename.

```bash
python midi_json_converter.py song.mid -o converted.json
```

```bash
python midi_json_converter.py song.json -o converted.mid
```

### Interactive mode

Run without arguments:

```bash
python midi_json_converter.py
```

You'll be prompted to enter the input filename:

```text
Input file: song.mid
Converted: song.mid -> song.json
```

## JSON Format

The converter uses a simple JSON structure to represent MIDI files.

### Example

```json
{
  "type": 1,
  "ticks_per_beat": 480,
  "tracks": [
    {
      "events": [
        {
          "type": "track_name",
          "time": 0,
          "name": "Piano"
        },
        {
          "type": "set_tempo",
          "time": 0,
          "tempo": 500000
        },
        {
          "type": "note_on",
          "time": 0,
          "channel": 0,
          "note": 60,
          "velocity": 100
        },
        {
          "type": "note_off",
          "time": 480,
          "channel": 0,
          "note": 60,
          "velocity": 0
        },
        {
          "type": "end_of_track",
          "time": 0
        }
      ]
    }
  ]
}
```

## Supported Events

| Event | Description |
|---|---|
| `note_on` | Starts a MIDI note. |
| `note_off` | Stops a MIDI note. |
| `control_change` | MIDI controller changes. |
| `program_change` | Instrument/program selection. |
| `pitchwheel` | Pitch bend messages. |
| `poly_aftertouch` | Polyphonic aftertouch. |
| `channel_pressure` | Channel aftertouch. |
| `midi_port` | MIDI port metadata. |
| `track_name` | Track name metadata. |
| `set_tempo` | Tempo metadata. |
| `time_signature` | Time signature metadata. |
| `key_signature` | Key signature metadata. |
| `meta_event` | Generic MIDI meta events. |
| `sysex` | System Exclusive messages. |
| `end_of_track` | Marks the end of a MIDI track. |

## Timing

MIDI events use delta timing.

The `time` property represents the number of MIDI ticks since the previous event in the same track.

For example:

```json
{
  "type": "note_on",
  "time": 480,
  "channel": 0,
  "note": 60,
  "velocity": 100
}
```

This means the event occurs 480 ticks after the previous event.

The `ticks_per_beat` property determines the MIDI timing resolution.

## MIDI File Formats

The converter supports standard MIDI file formats:

- Format 0: Single-track MIDI.
- Format 1: Multiple synchronous tracks.
- Format 2: Multiple independent tracks.

PPQN (ticks-per-quarter-note) timing is supported.

SMPTE-based timing is currently unsupported.

## Limitations

- Original MIDI binary encoding is not preserved byte-for-byte.
- Running status is decoded but not reproduced as running status when writing.
- Some MIDI system-common and system-realtime messages are not currently supported.
- SMPTE time division is not supported.
- MIDI events are preserved in their decoded form where supported.

## License

Choose and include a license before distributing this project.

---

**MIDI JSON Converter** — Simple, lightweight, bidirectional MIDI conversion with zero dependencies.
