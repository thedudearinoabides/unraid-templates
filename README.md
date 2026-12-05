# Unraid templates for hardened container images

[Unraid](https://unraid.net) Community Applications templates for these
hardened, multi-arch images, published to GHCR and signed with Sigstore cosign:

| Template | Image | Image repository | Web UI |
|---|---|---|---|
| `plex-hardened` | `ghcr.io/thedudearinoabides/plex` | [plex](https://github.com/thedudearinoabides/plex) | 32400 (`/web`) |
| `radarr-hardened` | `ghcr.io/thedudearinoabides/radarr` | [radarr](https://github.com/thedudearinoabides/radarr) | 7878 |
| `sonarr-hardened` | `ghcr.io/thedudearinoabides/sonarr` | [sonarr](https://github.com/thedudearinoabides/sonarr) | 8989 |
| `sabnzbd-hardened` | `ghcr.io/thedudearinoabides/sabnzbd` | [sabnzbd](https://github.com/thedudearinoabides/sabnzbd) | 8080 |
| `tautulli-hardened` | `ghcr.io/thedudearinoabides/tautulli` | [tautulli](https://github.com/thedudearinoabides/tautulli) | 8181 |
| `seerr-hardened` | `ghcr.io/thedudearinoabides/seerr` | [seerr](https://github.com/thedudearinoabides/seerr) | 5055 |
| `unifi-network-hardened` | `ghcr.io/thedudearinoabides/unifi-network` | [unifi-network](https://github.com/thedudearinoabides/unifi-network) | 8443 (HTTPS) |

Each image's README is the reference for its ports, volumes, variables and
how to verify the signature. These templates follow it.

Support thread on the Unraid forums:
[\[Support\] thedudearinoabides](https://forums.unraid.net/topic/201535-support-thedudearinoabides-hardened-plex-radarr-sonarr-sabnzbd-tautulli-seerr-and-unifi-network/).

## What the templates set

Every template puts the hardening flags in **Extra Parameters**:

```
--user 99:100 --read-only --cap-drop ALL --security-opt no-new-privileges --tmpfs /tmp
```

The Seerr template also adds `--init`, as its README does. Plex and UniFi
Network use `tini` as PID 1 already.

- **User 99:100** is `nobody:users`, the usual owner of Unraid appdata. Unraid
  creates missing template paths owned by 99:100, so a fresh install needs
  nothing. To reuse data from another image (linuxserver, binhex, the
  official one), stop that container, point the template's Config path at
  the same folder and run `chown -R 99:100` on it. `PUID` and `PGID` are not
  used.
- **Read-only root filesystem:** only the mapped paths and the `/tmp` tmpfs
  are writable. Do not remove `--read-only` or `--tmpfs /tmp` from Extra
  Parameters; the images are tested with exactly these flags.
- **Time zone:** Unraid passes its own `TZ` to every container, so the
  templates have no `TZ` variable.
- **Updates:** the apps' built-in updaters are off. New releases arrive as new
  images; use Unraid's update button.
- **Tailscale:** leave Unraid's Tailscale integration off for these
  containers. It replaces the entrypoint and adds `NET_ADMIN`, which does not
  work with a read-only, capability-free container.

### Per-app notes

- **Plex:** bridge networking with port 32400. Set *Settings > Network > LAN
  Networks*, and set the transcoder temporary directory to `/transcode`. Claim
  a new server by opening the web UI from your LAN and signing in (there is no
  `PLEX_CLAIM`). Optional DLNA/GDM/Roku ports are listed in the
  [Plex README](https://github.com/thedudearinoabides/plex#ports). For NVIDIA
  add `--runtime=nvidia` to Extra Parameters and the variables
  `NVIDIA_VISIBLE_DEVICES` and `NVIDIA_DRIVER_CAPABILITIES=all`. For Intel or
  AMD add `/dev/dri` as a device and `--group-add <render GID>`.
- **Radarr, Sonarr:** `/data` defaults to `/mnt/user/data/` so media and
  downloads share one root and hard links work. Separate `/downloads`,
  `/movies` or `/shows` paths are optional and skipped when left empty.
- **SABnzbd and UniFi Network** both default to host port 8080. Change one if
  you run both in bridge mode.
- **UniFi Network** needs a separate MongoDB (for example `mongo:7.0`). Put
  both containers on the same custom Docker network and set `MONGO_HOST` to
  the database container's name. See the
  [image README](https://github.com/thedudearinoabides/unifi-network#run).

## Tested on Unraid

On Unraid 7.4.1 (December 2026) every template was run through Unraid's own
template-to-command code and then used to recreate a live container in
place of its earlier template: the same data, a custom macvlan network
with a fixed IP, and site extras such as the NVIDIA runtime and a DVB
tuner added in Extra Parameters. For each app:

- the container became healthy within about 12 seconds and ran as 99:100
  with a read-only root filesystem, all capabilities dropped,
  `no-new-privileges` and a `/tmp` tmpfs (Seerr also with `--init`);
- the apps still reached each other (Seerr to Plex, Radarr and Sonarr;
  Radarr and Sonarr to SABnzbd; Tautulli to Plex) and the reverse proxy in
  front of them;
- Radarr's and Sonarr's own health checks, root folders and download client
  tests were the same before and after;
- Plex moved from 911:911 to 99:100 with a `chown -R 99:100` of its appdata
  (29 GB, about 227,000 files, 6 seconds) and stayed claimed, with its
  libraries, GPU and tuner;
- UniFi Network kept its existing `system.properties` database settings and
  all ten devices kept informing.

Unraid adds `--pids-limit 2048` unless Extra Parameters sets one. That is
plenty: the busiest image, UniFi Network, uses about 330.

## Icons

Icons are the upstream projects' own images, linked from their repositories:

| App | Source |
|---|---|
| Plex | `plexinc/pms-docker`, `img/plex-server.png` |
| Radarr | `Radarr/Radarr`, `Logo/256.png` |
| Sonarr | `Sonarr/Sonarr`, `Logo/256.png` |
| SABnzbd | `sabnzbd/sabnzbd`, `interfaces/Config/templates/staticcfg/ico/apple-touch-icon-180x180-precomposed.png` |
| Tautulli | `Tautulli/Tautulli`, `data/interfaces/default/images/logo-circle.png` |
| Seerr | `seerr-team/seerr`, `public/android-chrome-512x512.png` |
| UniFi Network | `linuxserver/docker-templates`, `linuxserver.io/img/unifi-controller-icon.png` (Ubiquiti publishes no stable icon URL) |

The product names and logos are trademarks of their owners.

## Installing without Community Applications

Until the templates are listed in the Apps tab, add them by hand: on the
Unraid server, copy an XML file to
`/boot/config/plugins/dockerMan/templates-user/my-<name>.xml`, then choose
it under *Docker > Add Container > Template*.

## Changing the templates

The XML files are generated by [scripts/generate.py](scripts/generate.py)
(standard library only). Edit the script and run it from the repository root:

```sh
python scripts/generate.py .
```

## Disclaimer

These are independent builds, not affiliated with, endorsed by or supported
by Plex, Radarr, Sonarr, SABnzbd, Tautulli, Seerr, Ubiquiti or Lime
Technology (Unraid). Report problems with an image in that image's
repository.
