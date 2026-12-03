#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Send one audio source to a running PiFmRds audio socket."""

import argparse
import contextlib
import socket
import subprocess
import sys


def send_audio(socket_path, source):
    command = [
        "ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error",
        "-i", source if source != "-" else "pipe:0",
        "-map", "0:a:0", "-vn", "-ac", "2", "-ar", "48000",
        "-c:a", "pcm_f32le", "-f", "f32le", "pipe:1",
    ]
    with subprocess.Popen(command, stdout=subprocess.PIPE) as decoder:
        try:
            chunk = decoder.stdout.read1(4096)
            if not chunk:
                decoder.wait()
                raise ValueError("Input did not produce any audio.")
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as output:
                output.connect(socket_path)
                while chunk:
                    output.sendall(chunk)
                    chunk = decoder.stdout.read1(4096)
        except (BrokenPipeError, ConnectionResetError):
            # A newer sender took over or the receiver closed the connection.
            print("Audio receiver closed the connection.", file=sys.stderr)
            return 1
        finally:
            decoder.stdout.close()
            if decoder.poll() is None:
                try:
                    decoder.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    with contextlib.suppress(ProcessLookupError):
                        decoder.kill()
                    decoder.wait()
        return decoder.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("socket", help="path passed to PiFmRds -audio-socket")
    parser.add_argument("source", help="audio/video file, or - for media on stdin")
    args = parser.parse_args()
    try:
        return send_audio(args.socket, args.source)
    except (OSError, ValueError) as error:
        parser.exit(1, f"{parser.prog}: {error}\n")


if __name__ == "__main__":
    sys.exit(main())
