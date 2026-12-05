"""Generate the Unraid CA templates. Run from the repo root: python scripts/generate.py ."""
import sys
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

OWNER = "thedudearinoabides"
TPL_BASE = f"https://raw.githubusercontent.com/{OWNER}/unraid-templates/main/templates"
HARDEN = "--user 99:100 --read-only --cap-drop ALL --security-opt no-new-privileges --tmpfs /tmp"
APPDATA = "/mnt/user/appdata"

COMMON_TAIL = (
    "Runs as nobody:users (99:100) with a read-only root filesystem, all Linux capabilities "
    "dropped and no-new-privileges; these flags are in Extra Parameters, so keep them there. "
    "Appdata must be owned by 99:100 (Unraid creates new appdata folders that way; for data from "
    "another image run: chown -R 99:100 on the folder). PUID and PGID are not used. "
    "Updates come only as new images, the app's own updater is off. "
    "Images are signed with Sigstore cosign, see the image README for how to verify. "
    "Unraid's Tailscale integration replaces the entrypoint and adds capabilities, so leave it off. "
    "Independent build, not affiliated with or supported by the upstream project."
)


def port(name, target, default, mode="tcp", desc="", required=True, display="always"):
    return dict(Name=name, Target=str(target), Default=str(default), Mode=mode,
                Description=desc, Type="Port", Display=display,
                Required=str(required).lower(), Mask="false")


def path(name, target, default, mode="rw", desc="", required=True, display="always"):
    return dict(Name=name, Target=target, Default=default, Mode=mode,
                Description=desc, Type="Path", Display=display,
                Required=str(required).lower(), Mask="false")


def var(name, target, default, desc="", required=False, display="always", mask=False):
    return dict(Name=name, Target=target, Default=default, Mode="",
                Description=desc, Type="Variable", Display=display,
                Required=str(required).lower(), Mask=str(mask).lower())


APPS = [
    dict(
        file="plex", name="plex-hardened", image="plex", repo="plex",
        project="https://www.plex.tv/",
        category="MediaServer:Video MediaServer:Music MediaServer:Photos",
        webui="http://[IP]:[PORT:32400]/web",
        icon="https://raw.githubusercontent.com/plexinc/pms-docker/master/img/plex-server.png",
        extra=HARDEN,
        overview=(
            "Plex Media Server, hardened and minimal: a multi-arch image on Wolfi built from Plex's "
            "official package (public channel), never installed, no maintainer scripts. tini is PID 1, "
            "so --init is not needed. "
            "Claim a new server by opening the WebUI from your local network and signing in; there is no "
            "PLEX_CLAIM variable. With bridge networking set Settings, Network, LAN Networks. Set the "
            "transcoder temporary directory to /transcode. Optional ports (1900/udp DLNA, "
            "32410 and 32412-32414/udp GDM, 32469 DLNA, 8324 Roku) can be added as extra ports, or use "
            "host networking. NVIDIA: add --runtime=nvidia to Extra Parameters and the variables "
            "NVIDIA_VISIBLE_DEVICES and NVIDIA_DRIVER_CAPABILITIES=all. Intel/AMD: add the /dev/dri device "
            "and --group-add with the render group's GID. "
        ),
        configs=[
            port("WebUI and API", 32400, 32400, desc="Plex web app and API (required)."),
            path("Config", "/config", f"{APPDATA}/plex-hardened",
                 desc="Plex database, metadata, Preferences.xml and logs. Must be writable by 99:100."),
            path("Transcode", "/transcode", f"{APPDATA}/plex-hardened/transcode",
                 desc="Transcoder temporary files. A fast disk is best; for RAM, clear this and add "
                      "--tmpfs /transcode:size=8g to Extra Parameters."),
            path("Media", "/data", "/mnt/user/data/", mode="ro",
                 desc="Media libraries, read-only. Add more paths (for example /movies, /shows) as you like."),
            path("Movies", "/movies", "", mode="ro", required=False,
                 desc="Optional movie library, read-only. Leave empty to skip."),
            path("Shows", "/shows", "", mode="ro", required=False,
                 desc="Optional TV library, read-only. Leave empty to skip."),
        ],
    ),
    dict(
        file="radarr", name="radarr-hardened", image="radarr", repo="radarr",
        project="https://radarr.video/",
        category="Downloaders: MediaApp:Video",
        webui="http://[IP]:[PORT:7878]/",
        icon="https://raw.githubusercontent.com/Radarr/Radarr/develop/Logo/256.png",
        extra=HARDEN,
        overview=(
            "Radarr, hardened and minimal: a multi-arch Alpine image of Radarr's official "
            "linux-musl-core release with only the runtime libraries it needs. To move from another "
            "Radarr image, point Config at the same folder (it holds config.xml and radarr.db). "
        ),
        configs=[
            port("WebUI", 7878, 7878, desc="Radarr web UI."),
            path("Config", "/config", f"{APPDATA}/radarr-hardened",
                 desc="config.xml and radarr.db. Must be writable by 99:100."),
            path("Data", "/data", "/mnt/user/data/",
                 desc="Media and downloads under one root (hard links work within it)."),
            path("Downloads", "/downloads", "", required=False,
                 desc="Optional separate downloads folder. Leave empty to skip."),
            path("Movies", "/movies", "", required=False,
                 desc="Optional separate movie library. Leave empty to skip."),
        ],
    ),
    dict(
        file="sonarr", name="sonarr-hardened", image="sonarr", repo="sonarr",
        project="https://sonarr.tv/",
        category="Downloaders: MediaApp:Video",
        webui="http://[IP]:[PORT:8989]/",
        icon="https://raw.githubusercontent.com/Sonarr/Sonarr/develop/Logo/256.png",
        extra=HARDEN,
        overview=(
            "Sonarr, hardened and minimal: a multi-arch Alpine image of Sonarr's official release with "
            "only the libraries it needs (ICU, SQLite, CA certificates, tzdata, the C++ runtime). To move "
            "from another Sonarr image, point Config at the same folder (it holds config.xml and sonarr.db). "
        ),
        configs=[
            port("WebUI", 8989, 8989, desc="Sonarr web UI."),
            path("Config", "/config", f"{APPDATA}/sonarr-hardened",
                 desc="config.xml and sonarr.db. Must be writable by 99:100."),
            path("Data", "/data", "/mnt/user/data/",
                 desc="Media and downloads under one root (hard links work within it)."),
            path("Downloads", "/downloads", "", required=False,
                 desc="Optional separate downloads folder. Leave empty to skip."),
            path("Shows", "/shows", "", required=False,
                 desc="Optional separate TV library. Leave empty to skip."),
        ],
    ),
    dict(
        file="sabnzbd", name="sabnzbd-hardened", image="sabnzbd", repo="sabnzbd",
        project="https://sabnzbd.org/",
        category="Downloaders:",
        webui="http://[IP]:[PORT:8080]/",
        icon="https://raw.githubusercontent.com/sabnzbd/sabnzbd/develop/interfaces/Config/templates/staticcfg/ico/apple-touch-icon-180x180-precomposed.png",
        extra=HARDEN,
        overview=(
            "SABnzbd, hardened and minimal: a multi-arch Alpine image built from SABnzbd's official "
            "source release, with UnRAR compiled from RARLAB's source, 7-Zip and par2. Defaults point the "
            "temporary folder at /incomplete-downloads and the completed folder at /downloads. On first "
            "start open the WebUI for the setup wizard; if you reach it by a host name, add that name "
            "under Config, Special, host_whitelist. An existing sabnzbd.ini keeps its own port. "
            "Port 8080 is also UniFi's inform port; change one host port if you run both. "
        ),
        configs=[
            port("WebUI", 8080, 8080, desc="SABnzbd web UI. An existing sabnzbd.ini keeps its own port: if yours is not 8080, set the container port (and the WebUI link) to match."),
            path("Config", "/config", f"{APPDATA}/sabnzbd-hardened",
                 desc="sabnzbd.ini, queue and logs. Must be writable by 99:100."),
            path("Downloads", "/downloads", "/mnt/user/data/usenet/complete/",
                 desc="Completed downloads. Must be writable by 99:100."),
            path("Incomplete Downloads", "/incomplete-downloads", "/mnt/user/data/usenet/incomplete/",
                 desc="Downloads in progress. Must be writable by 99:100."),
        ],
    ),
    dict(
        file="tautulli", name="tautulli-hardened", image="tautulli", repo="tautulli",
        project="https://tautulli.com/",
        category="MediaServer:Other Tools:",
        webui="http://[IP]:[PORT:8181]/",
        icon="https://raw.githubusercontent.com/Tautulli/Tautulli/master/data/interfaces/default/images/logo-circle.png",
        extra=HARDEN,
        overview=(
            "Tautulli, hardened: a multi-arch image built from the upstream source of each release on a "
            "minimal Alpine root (Python, tzdata, CA bundle, busybox; no package manager). The health check "
            "calls /status over HTTP on 8181, so turning on Tautulli's built-in HTTPS or changing its HTTP "
            "root makes the container report unhealthy. Restarting from the Tautulli UI works. "
        ),
        configs=[
            port("WebUI", 8181, 8181, desc="Tautulli web UI."),
            path("Config", "/config", f"{APPDATA}/tautulli-hardened",
                 desc="Database, config file, logs, backups and cache. Must be writable by 99:100."),
        ],
    ),
    dict(
        file="seerr", name="seerr-hardened", image="seerr", repo="seerr",
        project="https://github.com/seerr-team/seerr",
        category="MediaApp:Video Tools:",
        webui="http://[IP]:[PORT:5055]/",
        icon="https://raw.githubusercontent.com/seerr-team/seerr/develop/public/android-chrome-512x512.png",
        extra="--init " + HARDEN,
        overview=(
            "Seerr, hardened: the media request manager for Plex, Jellyfin and Emby, built from the "
            "upstream source of each release on a minimal Alpine root with Node.js 22 (no npm, pnpm or "
            "package manager). Nothing is written outside /app/config and /tmp. A config folder from the "
            "upstream image works as is (same path, /app/config). Postgres (DB_TYPE=postgres and the DB_ "
            "variables) works as in the upstream image; add those variables if you use it. "
        ),
        configs=[
            port("WebUI", 5055, 5055, desc="Seerr web UI."),
            path("Config", "/app/config", f"{APPDATA}/seerr-hardened",
                 desc="settings.json, the SQLite database, logs and the image cache. Must be writable by 99:100."),
        ],
    ),
    dict(
        file="unifi-network", name="unifi-network-hardened", image="unifi-network", repo="unifi-network",
        project="https://ui.com/download/unifi",
        category="Network:Management",
        webui="https://[IP]:[PORT:8443]/",
        icon="https://raw.githubusercontent.com/linuxserver/docker-templates/master/linuxserver.io/img/unifi-controller-icon.png",
        extra=HARDEN,
        requires=(
            "A MongoDB server (for example mongo:7.0) that this container can reach, with a user for UniFi. "
            "Put both containers on the same custom Docker network so MONGO_HOST can be the database "
            "container's name. linuxserver's init-mongo.sh creates the user on a new database."
        ),
        overview=(
            "UniFi Network application (standalone controller, without UniFi OS), hardened and minimal: a "
            "multi-arch Wolfi image built from Ubiquiti's official Debian package, never installed. A drop-in "
            "replacement for linuxserver/unifi-network-application: same /config layout, same MONGO_ and "
            "MEM_ variables, same ports. MongoDB is not included; run it separately. The MONGO_ variables are "
            "only used while /config/data/system.properties has no database settings. Set Inform Host "
            "(Settings, System, Advanced) to an address devices can reach. Optional ports 1900/udp (L2 "
            "discovery) and 5514/udp (remote syslog) can be added. Port 8080 is also SABnzbd's default. "
        ),
        configs=[
            port("Web UI (HTTPS)", 8443, 8443, desc="Web UI and API."),
            port("Device inform", 8080, 8080, desc="Devices must reach this port."),
            port("STUN", 3478, 3478, mode="udp", desc="STUN."),
            port("Device discovery", 10001, 10001, mode="udp", desc="Device discovery."),
            port("Mobile speed test", 6789, 6789, desc="Mobile speed test.", display="advanced"),
            port("Guest portal HTTP", 8880, 8880, desc="Guest portal redirect (HTTP).", display="advanced"),
            port("Guest portal HTTPS", 8843, 8843, desc="Guest portal redirect (HTTPS).", display="advanced"),
            path("Config", "/config", f"{APPDATA}/unifi-network-hardened",
                 desc="system.properties, keystore, backups, sites and logs. Must be writable by 99:100."),
            var("MongoDB host", "MONGO_HOST", "", required=True,
                desc="MongoDB host name or IP. Required on first start."),
            var("MongoDB port", "MONGO_PORT", "27017", desc="MongoDB port."),
            var("MongoDB user", "MONGO_USER", "unifi", required=True, desc="MongoDB user."),
            var("MongoDB password", "MONGO_PASS", "", required=True, mask=True,
                desc="MongoDB password. Characters such as @ : / ? must be URL-encoded."),
            var("MongoDB database", "MONGO_DBNAME", "unifi",
                desc="Database name; NAME_stat is used for statistics."),
            var("MongoDB auth source", "MONGO_AUTHSOURCE", "admin",
                desc="Authentication database."),
            var("MongoDB TLS", "MONGO_TLS", "false|true", display="advanced",
                desc="true to connect to MongoDB with TLS."),
            var("Java max heap (MiB)", "MEM_LIMIT", "1024", display="advanced",
                desc="Java maximum heap in MiB (-Xmx)."),
            var("Java initial heap (MiB)", "MEM_STARTUP", "1024", display="advanced",
                desc="Java initial heap in MiB (-Xms), capped at MEM_LIMIT."),
        ],
    ),
]


def render(app):
    gh = f"https://github.com/{OWNER}/{app['repo']}"
    e = lambda s: escape(s)
    lines = [
        '<?xml version="1.0"?>',
        '<Container version="2">',
        f"  <Name>{e(app['name'])}</Name>",
        f"  <Repository>ghcr.io/{OWNER}/{app['image']}:latest</Repository>",
        f"  <Registry>https://github.com/{OWNER}/{app['repo']}/pkgs/container/{app['image']}</Registry>",
        "  <Network>bridge</Network>",
        "  <Shell>sh</Shell>",
        "  <Privileged>false</Privileged>",
        f"  <Support>https://forums.unraid.net/topic/201535-support-thedudearinoabides-hardened-plex-radarr-sonarr-sabnzbd-tautulli-seerr-and-unifi-network/</Support>",
        f"  <Project>{e(app['project'])}</Project>",
        f"  <ReadMe>{gh}#readme</ReadMe>",
        f"  <Overview>{e(app['overview'] + COMMON_TAIL)}</Overview>",
        f"  <Category>{e(app['category'])}</Category>",
        f"  <WebUI>{e(app['webui'])}</WebUI>",
        f"  <TemplateURL>{TPL_BASE}/{app['file']}.xml</TemplateURL>",
        f"  <Icon>{e(app['icon'])}</Icon>",
        f"  <ExtraParams>{e(app['extra'])}</ExtraParams>",
        "  <PostArgs/>",
    ]
    if app.get("requires"):
        lines.append(f"  <Requires>{e(app['requires'])}</Requires>")
    for c in app["configs"]:
        default = c["Default"]
        value = default.split("|")[0]
        attrs = " ".join(f"{k}={quoteattr(v)}" for k, v in c.items())
        lines.append(f"  <Config {attrs}>{e(value)}</Config>")
    lines.append("</Container>")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    out = Path(sys.argv[1]) / "templates"
    out.mkdir(parents=True, exist_ok=True)
    for app in APPS:
        (out / f"{app['file']}.xml").write_text(render(app), encoding="utf-8", newline="\n")
        print("wrote", app["file"])
