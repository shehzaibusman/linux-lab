# Linux lab

40 beginner Linux challenges in eight levels, with a real Linux machine running right next to them in your browser. Nothing to install: no Docker, no server, no admin rights.

## Start

1. Download this repo: green **Code** button, then **Download ZIP**. Or `git clone` it.
2. Unzip it. On Windows, right-click the ZIP and choose **Extract All** first; opening `index.html` from inside the ZIP won't work.
3. Double-click `index.html`.

That's it. The page opens in your browser and boots a small Linux machine (Alpine Linux) in the terminal on the right. It's built to work offline on any computer with a current Chrome, Edge, Firefox or Safari.

Keep the `lab` folder next to `index.html`: the page loads the Linux machine from it.

## How it works

- **The machine is real Linux:** a real Linux kernel with bash, sudo, nano and the usual tools, emulated in the browser by [v86](https://github.com/copy/v86). It can't see or change your own files.
- **You are user `learner`,** with sudo and no password.
- **Save** stores the whole machine in your browser, so your files are there next time. It also saves itself every couple of minutes while you work. **Start over** throws it away and boots a fresh one.
- **The machine is offline.** `sudo apk add` installs from a small local package store (`tree`, `htop`).
- **Your progress** (ticked challenges) is saved in your browser.

## Rebuilding the Linux image (maintainers only)

People using the lab never need this. To change what's installed on the machine, edit `build/rootfs.sh` or the files in `build/overlay/`, then run:

```bash
build/build.sh
```

It needs Docker, Node/npm, Python 3 and curl. It rebuilds the files in `lab/`.

## Licenses and sources

| Part | License | Source |
|---|---|---|
| v86 emulator (`lab/libv86.js`, `lab/data-wasm.js`) | BSD-2-Clause | https://github.com/copy/v86 |
| SeaBIOS and VGA BIOS (`lab/data-bios.js`, `lab/data-vgabios.js`) | LGPL-3.0 | https://github.com/copy/v86/tree/master/bios |
| xterm.js (`lab/xterm.*`, `lab/addon-fit.js`) | MIT | https://github.com/xtermjs/xterm.js |
| Linux kernel and Alpine Linux packages (`lab/data-kernel.js`, `lab/data-initrd.js`), including BusyBox (GPL-2.0) and bash (GPL-3.0) | Each package's own license | Alpine Linux 3.25 (x86): https://pkgs.alpinelinux.org and https://gitlab.alpinelinux.org/alpine/aports. The exact package list is in `build/rootfs.sh` |

License texts for the bundled JavaScript are in `lab/`.
