"""Proton VPN: servers, connection, profiles, settings, devices and statistics."""
from __future__ import annotations

from typing import Literal, Optional, TypedDict

from ._core import NOW, Receipt, new_id, receipt, rng, state, write
from ._productivity import changes as _changes, find as _find

Country = Literal["Japan", "South Korea", "United States", "United Kingdom", "Germany", "Switzerland", "Singapore", "Australia",
                  "France", "Canada", "Netherlands", "Taiwan"]
Feature = Literal["streaming", "p2p", "tor", "secure_core"]
Protocol = Literal["Smart", "WireGuard", "OpenVPN", "Stealth"]


class Server(TypedDict):
    id: str
    name: str
    country: Country
    city: str
    load_percent: int
    latency_ms: int
    ip: str  # the user's public IP while connected
    features: list[Feature]


class CountrySummary(TypedDict):
    country: Country
    server_count: int
    cities: list[str]
    lowest_load_percent: int
    lowest_latency_ms: int


class Connection(TypedDict):
    status: Literal["Protected", "Unprotected"]
    server_id: Optional[str]
    server_name: Optional[str]
    ip: str
    ip_location: str
    protocol: Optional[str]
    connected_since: Optional[str]


class Settings(TypedDict):
    protocol: Protocol
    kill_switch: bool      # block the internet if the VPN drops
    netshield: Literal["off", "malware", "malware_ads_trackers"]
    auto_connect: bool
    allow_lan: bool        # reach printers and other home devices


class Profile(TypedDict):
    id: str
    name: str
    country: Optional[Country]
    feature: Optional[Feature]
    protocol: Protocol


class Session(TypedDict):
    server_id: str
    server_name: str
    country: Country
    city: str
    started_at: str
    minutes: Optional[int]  # None while connected


class SplitTunnelApp(TypedDict):
    app: str
    uses_vpn: bool


class Device(TypedDict):
    id: str
    name: str
    platform: str
    is_this_device: bool
    last_active: str


class Account(TypedDict):
    email: str
    plan: str
    renews_on: str
    max_devices: int
    devices_in_use: int


class NetShieldStats(TypedDict):
    days: int
    ads_blocked: int
    trackers_stopped: int
    malware_blocked: int
    data_saved_mb: int


_CITIES = [("JP", "Japan", ["Tokyo", "Tokyo", "Osaka"], 35), ("KR", "South Korea", ["Seoul", "Seoul"], 6),
           ("US", "United States", ["Los Angeles", "New York"], 150), ("UK", "United Kingdom", ["London"], 240),
           ("DE", "Germany", ["Frankfurt", "Berlin"], 230), ("CH", "Switzerland", ["Zurich"], 245),
           ("SG", "Singapore", ["Singapore"], 75), ("AU", "Australia", ["Sydney"], 140), ("FR", "France", ["Paris"], 235),
           ("CA", "Canada", ["Toronto", "Vancouver"], 135), ("NL", "Netherlands", ["Amsterdam", "Amsterdam"], 232), ("TW", "Taiwan", ["Taipei"], 45)]
_FEATURES = {"tor": {"ch-1", "de-1", "us-2"}, "secure_core": {"ch-1", "nl-2"}}
_OWN_IP = "192.0.2.24"  # documentation address ranges only


def _all() -> list[Server]:
    out = []
    for code, country, cities, ms in _CITIES:
        for i, city in enumerate(cities):
            r, sid = rng("vpn", code, i), f"{code.lower()}-{i + 1}"
            out.append({"id": sid, "name": f"{code}#{r.randint(10, 99)}", "country": country, "city": city,
                        "load_percent": r.randint(12, 88), "latency_ms": ms + r.randint(0, 12), "ip": f"203.0.113.{len(out) + 10}",
                        "features": ["streaming"] + (["p2p"] if i == 0 else []) + [f for f, ids in _FEATURES.items() if sid in ids]})
    return out


def _settings() -> Settings:
    return state("proton_vpn.settings", {"protocol": "Smart", "kill_switch": False, "netshield": "malware", "auto_connect": False, "allow_lan": True})


def _profiles() -> list[Profile]:
    return state("proton_vpn.profiles", [{"id": "pf1", "name": "Streaming US", "country": "United States", "feature": "streaming", "protocol": "Smart"},
                                         {"id": "pf2", "name": "School Wi-Fi", "country": "South Korea", "feature": None, "protocol": "Stealth"}])


def _session(server_id: str, started_at: str, minutes: Optional[int] = None) -> Session:
    s = _find(_all(), server_id)
    return {"server_id": server_id, "server_name": s["name"], "country": s["country"], "city": s["city"], "started_at": started_at, "minutes": minutes}


def _history() -> list[Session]:
    return state("proton_vpn.history", [_session("kr-1", "2026-12-15T19:30", 85), _session("us-1", "2026-12-13T21:05", 120),
                                        _session("jp-2", "2026-12-10T20:40", 45), _session("sg-1", "2026-12-04T18:10", 30)])


def _devices() -> list[Device]:
    return state("proton_vpn.devices", [
        {"id": "dv1", "name": "Minseo's phone", "platform": "Android", "is_this_device": True, "last_active": NOW},
        {"id": "dv2", "name": "Home laptop", "platform": "Windows", "is_this_device": False, "last_active": "2026-12-15T22:10"},
        {"id": "dv3", "name": "Old tablet", "platform": "iPadOS", "is_this_device": False, "last_active": "2026-08-20T17:45"}])


def _connect(server_id: str, protocol: str) -> str:
    s = _find(_all(), server_id)
    now = state("proton_vpn.connection", {"server_id": None, "protocol": None})
    if now["server_id"] == server_id:
        raise ValueError(f"already connected to {s['name']}")
    _close()
    now.update(server_id=server_id, protocol=protocol)
    _history().insert(0, _session(server_id, NOW))
    return f"Protected: connected to {s['name']}. New IP {s['ip']} in {s['city']}, {s['country']}"


def _close() -> None:
    for h in _history():
        if h["minutes"] is None:
            h["minutes"] = 0  # the clock does not move during a session


def list_countries(feature: Optional[Feature] = None) -> list[CountrySummary]:
    """List countries with servers, their cities, lowest load and lowest latency, fastest first."""
    groups = {}
    for s in _all():
        if feature is None or feature in s["features"]:
            groups.setdefault(s["country"], []).append(s)
    return sorted(({"country": c, "server_count": len(ss), "cities": sorted({s["city"] for s in ss}),
                    "lowest_load_percent": min(s["load_percent"] for s in ss), "lowest_latency_ms": min(s["latency_ms"] for s in ss)}
                   for c, ss in groups.items()), key=lambda c: c["lowest_latency_ms"])


def list_servers(country: Optional[Country] = None, city: str = "", sort_by: Literal["load", "latency"] = "load",
                 feature: Optional[Feature] = None, limit: int = 12) -> list[Server]:
    """List VPN servers, optionally in one country or city or with a feature, least loaded or fastest first."""
    key = "load_percent" if sort_by == "load" else "latency_ms"
    return sorted((s for s in _all() if country in (None, s["country"]) and city.lower() in s["city"].lower()
                   and (feature is None or feature in s["features"])), key=lambda s: s[key])[:limit]


def get_connection() -> Connection:
    """Get the current connection state, server, public IP and its location."""
    now = state("proton_vpn.connection", {"server_id": None, "protocol": None})
    if not now["server_id"]:
        return {"status": "Unprotected", "server_id": None, "server_name": None, "ip": _OWN_IP, "ip_location": "Seoul, South Korea",
                "protocol": None, "connected_since": None}
    s = _find(_all(), now["server_id"])
    return {"status": "Protected", "server_id": s["id"], "server_name": s["name"], "ip": s["ip"], "ip_location": f"{s['city']}, {s['country']}",
            "protocol": now["protocol"], "connected_since": NOW}


@write
def connect_server(server_id: str) -> Receipt:
    """Connect to a server, replacing any current connection."""
    return receipt("vpn", _connect(server_id, _settings()["protocol"]), id=server_id)


@write
def disconnect_server() -> Receipt:
    """Disconnect the VPN and go back to the user's own IP."""
    _close()
    state("proton_vpn.connection", {"server_id": None, "protocol": None}).update(server_id=None, protocol=None)
    return receipt("vpn", f"Unprotected: VPN disconnected. IP {_OWN_IP} in Seoul, South Korea")


def list_profiles() -> list[Profile]:
    """List saved connection profiles."""
    return [dict(p) for p in _profiles()]


@write
def create_profile(name: str, country: Optional[Country] = None, feature: Optional[Feature] = None, protocol: Protocol = "Smart") -> Receipt:
    """Save a connection profile; without a country it uses the fastest one."""
    if not name.strip() or not list_servers(country, feature=feature):
        raise ValueError("the name is empty, or no server has this country and feature")
    pid = new_id("profile")
    _profiles().append({"id": pid, "name": name, "country": country, "feature": feature, "protocol": protocol})
    return receipt("profile", f"Saved the profile {name}: {country or 'fastest country'}" + (f", {feature}" if feature else "") + f", {protocol}", id=pid)


@write
def delete_profile(profile_id: str) -> Receipt:
    """Delete a connection profile."""
    p = _find(_profiles(), profile_id)
    _profiles().remove(p)
    return receipt("profile", f"Deleted the profile {p['name']}", id=profile_id)


@write
def connect_profile(profile_id: str) -> Receipt:
    """Connect to the fastest server that fits a profile."""
    p = _find(_profiles(), profile_id)
    s = list_servers(p["country"], sort_by="latency", feature=p["feature"])[0]
    return receipt("vpn", f"{p['name']}: {_connect(s['id'], p['protocol'])}", id=s["id"])


def list_connection_history(limit: int = 10) -> list[Session]:
    """List recent connections with their length, newest first."""
    return [dict(h) for h in _history()[:limit]]


def get_settings() -> Settings:
    """Get the protocol, kill switch, NetShield, auto-connect and local network settings."""
    return dict(_settings())


@write
def update_settings(protocol: Optional[Protocol] = None, kill_switch: Optional[bool] = None,
                    netshield: Optional[Literal["off", "malware", "malware_ads_trackers"]] = None,
                    auto_connect: Optional[bool] = None, allow_lan: Optional[bool] = None) -> Receipt:
    """Change the given VPN settings; a new protocol is used from the next connection."""
    new = {"protocol": protocol, "kill_switch": kill_switch, "netshield": netshield, "auto_connect": auto_connect, "allow_lan": allow_lan}
    text = _changes(**new)
    _settings().update({k: v for k, v in new.items() if v is not None})
    return receipt("settings", f"VPN settings: {text}")


def list_split_tunnel_apps() -> list[SplitTunnelApp]:
    """List apps and whether their traffic goes through the VPN."""
    return [{"app": a, "uses_vpn": u} for a, u in _apps().items()]


def _apps() -> dict:
    return state("proton_vpn.apps", {"Chrome": True, "YouTube": True, "Toss": False, "KakaoTalk": True, "Netflix": True, "Naver Map": False})


@write
def set_split_tunnel_app(app: str, uses_vpn: bool) -> Receipt:
    """Send an app's traffic through the VPN or keep it outside."""
    if app not in _apps():
        raise ValueError(f"unknown app: {app}; installed apps: {', '.join(_apps())}")
    _apps()[app] = uses_vpn
    return receipt("settings", f"{app} {'uses' if uses_vpn else 'does not use'} the VPN", id=app)


def get_account() -> Account:
    """Get the plan, renewal date and number of devices in use."""
    return {"email": "minseo@mail.example", "plan": "VPN Plus", "renews_on": "2027-03-02", "max_devices": 10, "devices_in_use": len(_devices())}


def list_devices() -> list[Device]:
    """List devices that are signed in to the account."""
    return [dict(d) for d in _devices()]


@write
def disconnect_device(device_id: str) -> Receipt:
    """Sign another device out of the account."""
    d = _find(_devices(), device_id)
    if d["is_this_device"]:
        raise ValueError("this device cannot sign itself out here")
    _devices().remove(d)
    return receipt("device", f"Signed out {d['name']} ({d['platform']})", id=device_id)


def get_netshield_stats(days: int = 7) -> NetShieldStats:
    """Get how many ads, trackers and malware sites NetShield blocked in the last days."""
    if not 1 <= days <= 365:
        raise ValueError("days must be 1 to 365")
    r = [rng("netshield", d) for d in range(days)]
    ads = [x.randint(40, 180) for x in r]
    return {"days": days, "ads_blocked": sum(ads), "trackers_stopped": sum(x.randint(60, 260) for x in r),
            "malware_blocked": sum(x.random() < 0.2 for x in r), "data_saved_mb": round(sum(ads) * 0.09)}
