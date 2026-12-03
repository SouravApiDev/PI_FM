# PI_FM

PI_FM runs an FM/RDS transmitter on Raspberry Pi. In continuous-audio mode, the transmitter keeps its configured carrier and RDS running while you switch between local media and audio arriving over SSH. A file plays once. At the end of the file or after a live disconnect, the transmitter continues with silent program audio until a new source arrives.

## Hardware and scope

The upstream transmitter uses GPIO 4 (physical header pin 7). Upstream documents Raspberry Pi 1, 2, 3, 4, Zero and Zero 2 compatibility. Build for the exact Pi and OS architecture on which you plan to run it. This version has one FM carrier and accepts frequencies from 76 to 108 MHz. AM, simultaneous carriers and 1 kHz–1 GHz coverage are outside this GPIO implementation.

Use an authorized frequency and an appropriate RF test setup. The audio sender was checked with mocked decoder and socket I/O. The modified transmitter has yet to be verified on a Raspberry Pi.

## Install and build

On a supported Pi running Raspberry Pi OS Lite:

```sh
sudo apt update
sudo apt install git build-essential libsndfile1-dev python3 ffmpeg
git clone https://github.com/SouravApiDev/PI_FM.git
cd PI_FM/src
make clean
make
cd ..
```

`libsndfile1-dev` supplies the audio library used by the native build. Python and FFmpeg power the media sender. The Pi build also relies on the Raspberry Pi mailbox driver. `make clean` removes previous object files when you switch platform or architecture. `make` builds `src/pi_fm_rds` on a supported Pi.

## Start continuous-audio mode

In the repository root on the Pi, set `TX_MHZ` to an authorized frequency in MHz, then run:

```sh
sudo install -d -m 0700 /run/pifmrds
sudo ./src/pi_fm_rds -freq "${TX_MHZ:?Set TX_MHZ first}" \
    -audio-socket /run/pifmrds/audio.sock -ps PI_FM -rt "Continuous audio"
```

Keep this terminal running. The first command creates a private runtime directory. The second starts FM/RDS and opens the audio socket. Use a second terminal for the sender commands below. On normal shutdown, the transmitter removes its socket. After a forced stop, verify that no transmitter is running before removing a stale socket.

## Play or replace a local file

Run either command from the repository root on the Pi:

```sh
sudo python3 src/send_audio.py /run/pifmrds/audio.sock track.wav
sudo python3 src/send_audio.py /run/pifmrds/audio.sock clip.mp4
```

The sender decodes the first audio track and streams it once. To replace a playing file, launch another sender from a separate terminal. The new sender opens the socket after obtaining decoded audio. When the receiver accepts that connection, it closes the previous source. A previous sender may report that its connection was closed.

## Send media or live audio over SSH

Replace `user@raspberrypi` with your Pi login, and adjust the remote checkout path. The example assumes the remote account already has authorized, non-interactive access to the sender command through sudo. `-T` keeps a terminal out of the binary stream. The sender argument `-` reads media from standard input.

```sh
ssh -T user@raspberrypi \
  'sudo -n python3 /opt/PI_FM/src/send_audio.py /run/pifmrds/audio.sock -' \
  < track.wav
```

For live sound from a Linux machine with an ALSA capture device, encode the microphone as streamable Ogg/Opus and send it through the same SSH command:

```sh
ffmpeg -f alsa -i default -c:a libopus -f ogg pipe:1 |
  ssh -T user@raspberrypi \
    'sudo -n python3 /opt/PI_FM/src/send_audio.py /run/pifmrds/audio.sock -'
```

Stopping the capture closes that source. Start another sender to resume audio without restarting the transmitter. Some MP4 files need a seekable input and should be played from a file on the Pi.

## Command reference

| Command or option | Purpose |
| --- | --- |
| `pi_fm_rds -freq MHz` | Select the single FM carrier in MHz. |
| `-audio-socket PATH` | Accept successive local audio sources and keep the transmitter active during silence. |
| `-audio FILE` or `-audio -` | Use the legacy file or standard-input mode. Local files can loop. Choose either this option or `-audio-socket`. |
| `-ps TEXT` | Set the RDS station name, up to eight RDS characters. |
| `-rt TEXT` | Set RDS radio text, up to 64 RDS characters. |
| `-pi HEX` | Set the hexadecimal RDS programme identification code. |
| `-ppm VALUE` | Apply clock timing calibration. |
| `-ctl PIPE` | Enable the upstream RDS metadata FIFO. Its initial open waits for a writer. |
| `send_audio.py SOCKET SOURCE` | Decode and send one audio or video source. Use `-` for stdin. |
| `Ctrl+C` in the transmitter terminal | Stop the transmitter and clean up the audio socket. |
| `make rds_strings_test` from `src` | Build and run the upstream RDS text checks without transmitting. |

## How the code fits together

- `src/pi_fm_rds.c` parses options and drives the Raspberry Pi GPIO clock through DMA.
- `src/fm_mpx.c` reads legacy audio or non-blocking PCM from the socket, filters it and combines it with the FM stereo and RDS components. Socket input uses 48 kHz stereo little-endian 32-bit float PCM.
- `src/send_audio.py` uses FFmpeg to convert local files and stdin streams into that PCM format.
- `src/rds.c` and `src/rds_strings.c` generate RDS data and encode station text. `src/control_pipe.c` handles live metadata updates.
- `src/rds_wav.c` and the waveform-generation scripts support upstream baseband inspection and development. Sample media is available in the upstream repository.

## Credits and license

Based on [PiFmRds by Christophe Jacquet and contributors](https://github.com/ChristopheJacquet/PiFmRds). The original transmitter work credits Oliver Mattos, Oskar Weigl and Richard Hirst. Changes in this repository add continuous audio input, source switching and the media sender. The included source retains its upstream copyright and license notices. See [LICENSE](LICENSE) for the GNU General Public License.
