# Skronk Hat Firmware -- RNBO VERSION  (no Pd)

<img src="https://nyquist.dev/skronk/lib/img/skronk.png" />

&nbsp;
## SD Card Flashing Instructions
- Download the latest Cycling 74 RNBO Raspberry Pi image
  - [https://rnbo.cycling74.com/resources#raspberry-pi-images](https://rnbo.cycling74.com/resources#raspberry-pi-images)
- Unzip the image
- Flash to SD card using Raspberry Pi Imager
  - [https://www.raspberrypi.com/software/](https://www.raspberrypi.com/software/)
- Raspberry Pi Imager Settings:
  - Raspberry Pi Device
    - Raspberry Pi 5
  - Operating System
    - Use Custom
      - Enable "All Files (*)"
      - Select the .dmg you just unzipped
  - Storage
    - *your SD card*
  - [ NEXT ]
  - Use OS customisation?
    - [ EDIT SETTINGS ]
  - General
    - Set hostname
      - *your hostname*
    - Set username and password\
      *username* pi *is required*
      - pi
      - *your password*
    - Configure wireless LAN
      - *your wifi name*
      - *your wifi password*
      - *your country*
      - *hidden ssid?*
    - Set locale settings
      - *your time zone*
      - *your keyboard layout*
  - Services
    - Enable SSH
      - Use password authentication
  - [ SAVE ]
  - Would you like to apply OS customisation settings?
    - [ YES ]
    - Warning
      - [ YES ]
      - Enter password
  - Write and Verify
    - Remove SD card
      - [ CONTINUE ]
      - Quit Raspberry Pi Imager
- Boot with the fresh SD card
  - Pi will power down
- Reboot
  - Activity light will flash red/green repeatedly, then stay green
- Install Skronk Firmware
## Skronk Firmware Install Instructions
- SSH into the pi\
  $ ```ssh pi@your_hostname```
- Enter the following command\
  $ ```curl https://raw.githubusercontent.com/dwingus/skronk/refs/heads/rnbo-custom/skronk/scripts/install.sh | bash```

&nbsp;
# Notes
## Menus
- Switch 17 toggles menu visibility
- button 1 - scroll through RNBO patches
- button 2 - load selected RNBO patch
- button 3 - show system STATS
- button 4 - show network information
- 
## Skronk RNBO Patches
[https://github.com/cooperbaker/skronk-rnbo](https://github.com/cooperbaker/skronk-rnbo)

## Skronk service
- display status\
  $ ```sudo systemctl status skronk```
- start now\
  $ ```sudo systemctl start skronk```
- restart now\
  $ ```sudo systemctl restart skronk```
- stop now\
  $ ```sudo systemctl stop skronk```
## Skronk command-line
- stop skronk service\
  $ ```sudo systemctl stop skronk```
- run skronk\
  $ ```cd /home/pi/skronk```\
  $ ```sudo python3 skronk.py```
- stop skronk\
  $ ```ctrl-c```
## Alsa audio system
- list all devices\
  $ ```aplay -l```
- list device names only\
  $ ```aplay -l | awk -F \: '/,/{print $2}' | awk '{print $1}' | uniq```
- termainal-based mixer\
  $ ```alsamixer```


  # Skronk Hat Firmware (RNBO Custom Branch)

Custom RNBO-focused fork of [cooperbaker/skronk](https://github.com "cooperbaker/skronk GitHub Repository") maintained on the `rnbo-custom` branch.

## Customizations in `rnbo-custom`

- **`skronk/rainbow.py` (Clean RNBO Patch Switching):** Fixed `stop()` to send integer `0` to `/rnbo/inst/control/unload`, updated `load()` to unload any active patch before loading the next one, and re-registered the UDP listener (`127.0.0.1:1235`) after each load so OSC routes and feedback stay intact across patch changes.
- **`skronk/menu.py` (RNBO-Only Navigation):** Removed the Pure Data (`pd`) menu page so the display cycles directly through **`NET` ↔ `STAT` ↔ `RNBO`**.
- **`skronk/mcp3208.py` (Potentiometer Smoothing & Hysteresis):** Fixed the 20-sample circular moving-average buffer to track each ADC channel independently and added a `0.75`-step hysteresis deadband to stop idle pot jitter from jumping on the display.

## Hardware & Service Reference

- **Menu Toggle:** Switch `17` toggles menu overlay visibility; buttons 1-4 for pages.
- **Service Control:** Use `sudo systemctl status|start|restart|stop skronk` to manage the background firmware service.
- **Manual Run:** Stop the service first, then run `cd /home/pi/skronk && sudo python3 skronk.py` (press `Ctrl+C` to exit).
- **Audio Devices:** Run `aplay -l` or `alsamixer` to inspect ALSA hardware outputs.



markdown
# Skronk Hat Firmware (RNBO Custom)

Custom RNBO-centric branch (`rnbo-custom`) of `dwingus/skronk`.

## Customizations

- **`skronk/rainbow.py`**: Unloads active slot `0` cleanly, re-subscribes `127.0.0.1:1235` on every patch load, disables `rnbooscquery` auto-start (`/rnbo/config/auto_start_last False`) for silent boots, and queries `/rnbo/inst/0/params` via OSCQuery to sync ADC pickup targets on preset and patch loads.
- **`skronk/takeover.py`, `skronk.py`, `skronk/system.py`**: Potentiometer Pickup / Soft Takeover ("Catch" / "Hook") prevents audible parameter jumps after preset or patch loads, displaying directional catch arrows (`K<N> >>> target (pos)` / `<<<`) and `HOOK` confirmation on 20×4 LCD Row 1.
- **`skronk/menus/rnbo.py`, `stat.py`, `net.py`, `rec.py`, `menu.py`**: Boots silently straight into the RNBO 4-row patch wheel picker (with an animated `"Starting PiSynth..."` loading screen while waiting for `rnbooscquery` on cold boot); **SW1** scrolls patches, **SW2** loads, **SW3** opens `STAT`, **SW4** opens `NET`, **SW5** opens `REC`, and **SW6–8** are disabled.
- **`skronk/display.py`**: Removed startup `Hello` and shutdown `Goodbye` splash screens and clears hardware HD44780 DDRAM before turning the backlight on so restarts and reboots never flash stale text.
- **`skronk/mcp3208.py`**: Independent per-channel 20-sample circular moving average with a `0.75`-step hysteresis deadband.
- **`skronk/switch.py`**: Opens `pinctrl-rp1` via `Chip.OPEN_BY_LABEL` to handle Pi 5 GPIO renumbering.
- **`skronk/system.py` & `osc.py`**: Removed unused Pure Data background processes and duplicate UDP traffic.

## Quick Setup & Service Commands

- **Install:** Run `install.sh` from the `rnbo-custom` branch of `dwingus/skronk` via `curl ... | bash` over SSH (`pi@<hostname>`).
- **Update:** `/home/pi/skronk/skronk/scripts/update.sh`
- **Service:** `sudo systemctl status|start|restart|stop skronk`
- **Manual Run:** `cd /home/pi/skronk && sudo python3 skronk.py`
