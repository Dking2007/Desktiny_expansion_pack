# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
"""Build everything an administrator installs, as .zip files in dist/ (the folder is emptied first).

Sources, one folder per expansion:

    expansion/<bản mở rộng>/packs/<gói>/desktiny-pack.json
    expansion/<bản mở rộng>/plugins/<plugin>/desktiny-plugin.json   (+ server.py for a connected plugin)
    expansion/<bản mở rộng>/dung-chung.json   {"plugins": [...]}: plugins of other expansions this one also uses

Output:

    dist/
      <bản mở rộng>/goi-<gói>-<phiên bản>.zip            Quản trị › Gói giao diện › Tải gói lên (.zip)
      <bản mở rộng>/plugin-<plugin>-<phiên bản>.zip      Quản trị › Plugin › Cài plugin
      may-chu-plugin/may-chu-plugin-<phiên bản>.zip    servers of every connected plugin (Docker Compose)
      HUONG-DAN-CAI.txt                               what to upload where, in order

* A packaged plugin's zip holds its manifest, its pages and the shared frame SDK and styles.
* A connected plugin's zip holds its manifest only (its pages are served by its own server, at `base_url`);
  `--host` rewrites `base_url` (http://localhost:92xx) for a real deployment.
* Every manifest is checked first with the rules Desktiny applies on upload; nothing is written if one fails.
  Pack and plugin folder names are unique across expansions.
* An expansion may borrow plugins from another (`dung-chung.json`) instead of copying them: building it also
  builds those plugins, and their zips land in its own folder too, so each dist/<bản mở rộng>/ is complete.

    python scripts/dong_goi.py [TÊN ...] [--chon] [--host plugins.co-quan.vn]   (or build.bat / ./build.sh / make build)

TÊN picks what to build (all by default): an expansion (all of it), a pack or a plugin (`goi-<gói>`, `plugin-<plugin>`
or the bare name). `--chon` asks from a numbered menu instead (build.bat does this when given no arguments).
"""

from __future__ import annotations

import argparse
import io
import json
import shutil
import sys
import zipfile
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlsplit

try:
    import tomllib
except ModuleNotFoundError:  # Python 3.10 and older, e.g. Ubuntu 22.04
    sys.exit(f"Cần Python 3.11 trở lên, đang dùng {sys.version.split()[0]}. Cài bản mới, xoá thư mục .venv "
             "rồi chạy: make dist PYTHON=python3.12 (xem BUILD.md).")

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "lib"), str(ROOT / "scripts")]

import phong_chu  # noqa: E402

try:
    from desktiny_plugin.cli import problems as plugin_problems  # noqa: E402
except ModuleNotFoundError as exc:
    raise SystemExit("✗ Thiếu SDK desktiny-plugin. Chạy `make dist` (tự tạo .venv), hoặc cài vào môi trường ảo: "
                     "`pip install -r requirements.txt` (BUILD.md).") from exc

DIST = ROOT / "dist"
SERVER_DIR = "may-chu-plugin"
SHARED = ["desktiny-plugin-sdk.js", "chung.css", "mo-rong.js", "giao-dien.css", "bieu-do.js"]
SKIP = {"__pycache__", ".pytest_cache", "data", ".env"}
# Zip entries get a fixed date so the same sources always give the same archive.
STAMP = (2026, 1, 1, 0, 0, 0)


# ---- Sources -----------------------------------------------------------------------------------------


def folder(path: Path) -> dict[str, bytes]:
    return {
        file.relative_to(path).as_posix(): file.read_bytes()
        for file in sorted(path.rglob("*"))
        if file.is_file() and not SKIP & set(file.relative_to(path).parts) and file.suffix not in {".pyc", ".sqlite3"}
    }


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def project_version() -> str:
    return tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]


def expansions() -> list[str]:
    base = ROOT / "expansion"
    return sorted(p.name for p in base.iterdir() if p.is_dir()) if base.is_dir() else []


def _found(kind: str, marker: str) -> list[Path]:
    """Every expansion/*/<kind>/<name> folder that has its manifest, sorted by expansion then name."""
    return [path for expansion in expansions()
            for path in sorted((ROOT / "expansion" / expansion / kind).glob(f"*/{marker}"))]  # fmt: skip


def _dir(kind: str, marker: str, name: str) -> Path:
    for path in _found(kind, marker):
        if path.parent.name == name:
            return path.parent
    raise KeyError(f"Không có {kind[:-1]} “{name}” trong expansion/*/{kind}/.")


def pack_dir(name: str) -> Path:
    return _dir("packs", "desktiny-pack.json", name)


def plugin_dir(name: str) -> Path:
    return _dir("plugins", "desktiny-plugin.json", name)


def expansion_of(path: Path) -> str:
    """expansion/<bản mở rộng>/<packs|plugins>/<tên> → <bản mở rộng>."""
    return path.relative_to(ROOT / "expansion").parts[0]


def borrowed(expansion: str) -> list[str]:
    """Plugins of other expansions that `expansion` also uses (its dung-chung.json), in the order written there."""
    path = ROOT / "expansion" / expansion / "dung-chung.json"
    return list(read_json(path).get("plugins", [])) if path.is_file() else []


def packs(expansion: str | None = None) -> list[str]:
    paths = [p.parent for p in _found("packs", "desktiny-pack.json")]
    return [p.name for p in paths if expansion in (None, expansion_of(p))]


def plugins(expansion: str | None = None) -> tuple[list[str], list[str]]:
    """(packaged, connected) plugin folder names; a connected plugin's manifest has `base_url`."""
    packaged, connected = [], []
    for path in (p.parent for p in _found("plugins", "desktiny-plugin.json")):
        if expansion in (None, expansion_of(path)):
            (connected if read_json(path / "desktiny-plugin.json").get("base_url") else packaged).append(path.name)
    return packaged, connected


def pack_files(name: str) -> dict[str, bytes]:
    return folder(pack_dir(name)) | legal_files()


def manifest(name: str, host: str | None = None) -> dict:
    """A plugin's manifest; with `host`, a connected plugin's `base_url` points at that server instead."""
    data = read_json(plugin_dir(name) / "desktiny-plugin.json")
    if host and data.get("base_url"):
        parts = urlsplit(data["base_url"])
        # A domain name sits behind a reverse proxy (https, one path per plugin); a bare host keeps the port.
        data["base_url"] = f"https://{host}/{name}" if "." in host else f"{parts.scheme}://{host}:{parts.port}"
    return data


NOTICES = """# Giấy phép và thành phần bên thứ ba trong gói này

Mã của gói (manifest, trang, `ui/chung.css`, `ui/giao-dien.css`, `ui/mo-rong.js`, `ui/bieu-do.js`) thuộc
Desktiny Expansion Pack, giấy phép Apache-2.0: toàn văn ở `LICENSE` cạnh tệp này.

| Thành phần | Tệp trong gói | Giấy phép | Nguồn |
|---|---|---|---|
| SDK khung plugin của Desktiny, © 2026 Desktiny contributors | `ui/desktiny-plugin-sdk.js` | Apache-2.0 (`LICENSE`) | https://github.com/Dking2007/DXOS_Desktiny |
| Be Vietnam Pro, © 2021 The Be Vietnam Pro Project Authors | `ui/phong-chu/be-vietnam-pro-*.woff2` | SIL OFL 1.1 (`ui/phong-chu/OFL-BeVietnamPro.txt`) | https://github.com/bettergui/BeVietnamPro |
| Source Sans 3, © 2023 Adobe, tên dành riêng "Source" | `ui/phong-chu/source-sans-3-*.woff2` | SIL OFL 1.1 (`ui/phong-chu/OFL-SourceSans3.txt`) | https://github.com/adobe-fonts/source-sans |

Phông chữ dùng nguyên bản, không sửa; OFL cho phép phân phối kèm phần mềm, không bán riêng phông.
"""


def legal_files(fonts: bool = False) -> dict[str, bytes]:
    """What every zip carries so it can be passed on alone: the Apache LICENSE and NOTICE of this project, and,
    when it bundles the shared page SDK and fonts, THIRD_PARTY_NOTICES.md and the two OFL texts next to the fonts."""
    files = {"LICENSE": (ROOT / "LICENSE").read_bytes(), "NOTICE": (ROOT / "NOTICE").read_bytes()}
    if fonts:
        files["THIRD_PARTY_NOTICES.md"] = NOTICES.encode()
        for text in sorted(phong_chu.ensure().glob("OFL-*.txt")):
            files[f"ui/phong-chu/{text.name}"] = text.read_bytes()
    return files


def packaged_plugin_files(name: str) -> dict[str, bytes]:
    """A packaged plugin's files: its manifest, its pages, and the shared SDK and styles next to them."""
    base = plugin_dir(name)
    files = {"desktiny-plugin.json": (base / "desktiny-plugin.json").read_bytes()}
    files |= {f"ui/{path}": data for path, data in folder(base / "ui").items()}
    for shared in SHARED:
        files[f"ui/{shared}"] = (ROOT / "sdk" / shared).read_bytes()
    # Desktiny's faces for giao-dien.css (it loads them from phong-chu/ next to itself).
    for font in sorted(phong_chu.ensure().glob("*.woff2")):
        files[f"ui/phong-chu/{font.name}"] = font.read_bytes()
    if (base / "README.md").is_file():
        files["README.md"] = (base / "README.md").read_bytes()
    return files | legal_files(fonts=True)


def connected_plugin_files(name: str, host: str | None = None) -> dict[str, bytes]:
    """A connected plugin's zip: the manifest only; its pages and endpoints live on its server."""
    text = json.dumps(manifest(name, host), ensure_ascii=False, indent=2) + "\n"
    files = {"desktiny-plugin.json": text.encode()}
    if (plugin_dir(name) / "README.md").is_file():
        files["README.md"] = (plugin_dir(name) / "README.md").read_bytes()
    return files | legal_files()


def server_files(connected: list[str] | None = None) -> dict[str, bytes]:
    """What the plugin servers need to run: the server kit, the page SDK, the connected plugins (same layout), Docker
    files, and requirements.txt (the Python SDK is installed from Desktiny's source, not shipped here)."""
    connected = plugins()[1] if connected is None else connected
    phong_chu.ensure()  # into sdk/, copied below
    files: dict[str, bytes] = {}
    for part in ("lib", "sdk", "deploy"):
        files |= {f"{part}/{path}": data for path, data in folder(ROOT / part).items()}
    for name in connected:
        base = plugin_dir(name)
        prefix = base.relative_to(ROOT).as_posix()
        files |= {f"{prefix}/{path}": data for path, data in folder(base).items()}
    files |= legal_files()  # sdk/phong-chu/ above already carries the two OFL texts next to the fonts
    files["THIRD_PARTY.md"] = (ROOT / "THIRD_PARTY.md").read_bytes()
    files["requirements.txt"] = (ROOT / "requirements.txt").read_bytes()
    return files


def zipped(files: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for path, data in files.items():
            entry = zipfile.ZipInfo(path, STAMP)
            entry.create_system = 3  # Unix, also when packed on Windows: the mode below is then honoured
            entry.external_attr = 0o100644 << 16  # the default is 0600, which the plugin user in the image cannot read
            archive.writestr(entry, data, zipfile.ZIP_DEFLATED)
    return buffer.getvalue()


# ---- Checks ------------------------------------------------------------------------------------------


def pack_problems(name: str) -> list[str]:
    """What is missing or broken in a pack: its manifest fields and every file it points to."""
    base = pack_dir(name)
    try:
        data = read_json(base / "desktiny-pack.json")
    except ValueError as exc:
        return [f"desktiny-pack.json không đọc được: {exc}"]
    found = [f"Thiếu `{key}`." for key in ("id", "name", "version") if not data.get(key)]
    if data.get("schema") != "desktiny-pack/1":
        found.append("`schema` phải là desktiny-pack/1.")
    appearance = data.get("appearance") or {}
    paths = [appearance[key] for key in ("logo", "favicon") if appearance.get(key)]
    paths += [*data.get("processes", []), *data.get("templates", []), *data.get("knowledge", [])]
    for path in paths:
        target = base / path
        if not target.is_file():
            found.append(f"Không có tệp {path}.")
        elif target.suffix == ".json":
            try:
                read_json(target)
            except ValueError as exc:
                found.append(f"{path} không phải JSON hợp lệ: {exc}")
    return found


# Steps a dossier flow may end on: an approval settles the dossier itself, a finish says the result.
ENDS = {"finish", "approval"}


def flow_notes(process: dict) -> list[str]:
    """Paths of a dossier process that end on something other than a finish (or approval) step.

    Not an error: Desktiny 0.5.0 and later close such a dossier on the last decision taken ("kết thúc ngầm"). But
    Desktiny 0.4.0 leaves it "đang xử lý", and an explicit finish shows the ending on the canvas, so it is reported.
    """
    graph = process.get("graph") or {}
    outgoing = {edge.get("source") for edge in graph.get("edges", [])}
    return [
        f"Bước “{node.get('label') or node.get('id')}” ({node.get('type')}) là điểm cuối, không có bước Kết thúc. "
        "Desktiny 0.5.0 trở lên tự kết thúc hồ sơ theo quyết định cuối; 0.4.0 để hồ sơ ở “đang xử lý”. Nên thêm "
        "bước Kết thúc."
        for node in graph.get("nodes", [])
        if node.get("id") not in outgoing and node.get("type") not in ENDS | {"trigger"}
    ]


def pack_warnings(name: str) -> list[str]:
    """What is worth fixing in a pack but does not stop the build: processes without an explicit ending."""
    base = pack_dir(name)
    data = read_json(base / "desktiny-pack.json")
    return [f"{path}: {note}" for path in data.get("processes", []) for note in flow_notes(read_json(base / path))]


def layout_problems() -> dict[str, list[str]]:
    """No expansion at all, or a pack/plugin name used by two expansions (names must pick one folder)."""
    found: dict[str, list[str]] = {}
    if not expansions():
        found["expansion/"] = ["Không có bản mở rộng nào (expansion/<tên>/packs, expansion/<tên>/plugins)."]
    for kind, marker in (("packs", "desktiny-pack.json"), ("plugins", "desktiny-plugin.json")):
        twice = [name for name, count in Counter(p.parent.name for p in _found(kind, marker)).items() if count > 1]
        if twice:
            found[f"expansion/*/{kind}"] = [f"Tên trùng giữa các bản mở rộng: {', '.join(sorted(twice))}."]
    every = {p.parent.name: expansion_of(p.parent) for p in _found("plugins", "desktiny-plugin.json")}
    for expansion in expansions():
        try:
            names = borrowed(expansion)
        except (ValueError, AttributeError) as exc:
            found[f"expansion/{expansion}/dung-chung.json"] = [f"Không đọc được: {exc}"]
            continue
        wrong = [f"Không có plugin “{name}” ở bản mở rộng khác." for name in names if every.get(name) in (None, expansion)]
        if wrong:
            found[f"expansion/{expansion}/dung-chung.json"] = wrong
    return found


def all_problems(chosen: Selection | None = None) -> dict[str, list[str]]:
    """What stops the build, for the chosen packs and plugins (all of them by default)."""
    found = layout_problems()
    if found:
        return found
    chosen = chosen or select()
    for name in chosen.packs:
        found[pack_dir(name).relative_to(ROOT).as_posix()] = pack_problems(name)
    packaged = plugins()[0]
    for name in chosen.plugins:
        base = plugin_dir(name)
        found[base.relative_to(ROOT).as_posix()] = plugin_problems(read_json(base / "desktiny-plugin.json"),
                                                                   base if name in packaged else None)  # fmt: skip
    return {where: issues for where, issues in found.items() if issues}


# ---- Choosing ----------------------------------------------------------------------------------------


@dataclass
class Item:
    kind: str  # "goi" or "plugin"
    name: str
    expansion: str
    title: str


@dataclass
class Selection:
    packs: list[str] = field(default_factory=list)
    plugins: list[str] = field(default_factory=list)
    # Expansions whose own folder gets zips: those something was chosen from, or that were named.
    folders: list[str] = field(default_factory=list)


def catalog() -> list[Item]:
    """Everything that can be built, expansion by expansion: its packs, then its plugins."""
    items = []
    for expansion in expansions():
        items += [Item("goi", name, expansion, read_json(pack_dir(name) / "desktiny-pack.json").get("name", name))
                  for name in packs(expansion)]  # fmt: skip
        packaged, connected = plugins(expansion)
        items += [Item("plugin", name, expansion, manifest(name).get("name", name)) for name in packaged + connected]
    return items


def select(choices: list[str] | None = None) -> Selection:
    """The packs and plugins named by `choices` (all when empty). A choice is a number from the menu, an expansion
    (all of it), `goi-<gói>` / `plugin-<plugin>`, or a bare pack or plugin name; commas and spaces separate them."""
    items = catalog()
    words = [w for choice in choices or [] for w in choice.replace(",", " ").split()]
    named: set[str] = set()
    if not words:
        chosen, named = items, set(expansions())
    else:
        chosen, unknown = [], []
        for word in words:
            word = word.strip().lower().removesuffix(".zip")
            if word.isdigit() and 1 <= int(word) <= len(items):
                found = [items[int(word) - 1]]
            elif word in expansions():
                found = [item for item in items if item.expansion == word
                         or (item.kind == "plugin" and item.name in borrowed(word))]  # fmt: skip
                named.add(word)
            else:
                found = [item for item in items if word in (item.name, f"{item.kind}-{item.name}")]
            chosen += found
            unknown += [] if found else [word]
        if unknown:
            names = ", ".join([*expansions(), *(item.name for item in items)])
            raise SystemExit(f"✗ Không có: {', '.join(unknown)}. Chọn trong: {names}.")
    picked = [item for item in items if item in chosen]  # catalog order, once each
    # A plugin pulled in only because a named expansion borrows it does not open its home expansion's folder.
    direct = {item.expansion for item in picked if not any(item.name in borrowed(n) for n in named) or item.expansion in named}
    folders = [e for e in expansions() if e in named or e in direct]
    return Selection([i.name for i in picked if i.kind == "goi"], [i.name for i in picked if i.kind == "plugin"], folders)


def ask() -> list[str]:
    """The menu shown by build.bat: numbered packs and plugins per expansion; Enter alone builds everything."""
    _, connected = plugins()
    print("Chọn những gì cần đóng gói:\n")
    expansion = None
    for number, item in enumerate(catalog(), 1):
        if item.expansion != expansion:
            expansion = item.expansion
            shared = borrowed(expansion)
            also = f"; dùng chung: {', '.join(shared)}" if shared else ""
            print(f"  Bản mở rộng {expansion}  (gõ “{expansion}” để lấy cả bản{also})")
        kind = "gói giao diện" if item.kind == "goi" else ("plugin kết nối" if item.name in connected else "plugin đóng gói")
        print(f"   {number:>2}. {item.title}  [{kind}, {item.name}]")
    try:
        answer = input("\nNhập số hoặc tên, cách nhau bởi dấu cách (Enter = tất cả): ")
    except EOFError:
        answer = ""
    print()
    return [answer]


# ---- Build -------------------------------------------------------------------------------------------


def step_plugins(name: str) -> list[str]:
    """Plugins whose steps the pack's own processes use: Desktiny refuses the pack until they are installed."""
    used = set()
    for path in (ROOT / "expansion" / name).glob("packs/*/processes/*.json"):
        used |= {node["data"]["plugin_id"].rsplit(".", 1)[-1] for node in read_json(path)["graph"]["nodes"] if node["type"] == "plugin_action"}
    return sorted(used)


def guide(built: list[tuple[str, str, str]], host: str | None, services: list[str]) -> str:
    """HUONG-DAN-CAI.txt: each file and where it goes, in the order to install them."""
    lines = ["BỘ MỞ RỘNG DESKTINY — CÁC TỆP CẦN CÀI", "=" * 40, "",
             "Cần Desktiny 0.4.0 trở lên (API plugin bản 2, cài plugin bằng tệp .zip).", "",
             "Mỗi thư mục là một bản mở rộng. Cài gói giao diện trước, rồi plugin (bản nào ngược lại thì có ghi):",
             "  goi-*.zip     Quản trị › Gói giao diện › Tải gói lên (.zip) → xem trước → cài → Dùng giao diện này",
             "  plugin-*.zip  Quản trị › Plugin › Cài plugin → chọn tệp .zip → Duyệt quyền", ""]  # fmt: skip
    for directory in [*expansions(), SERVER_DIR]:
        rows = [(path, kind, note) for path, kind, note in built if path.startswith(directory + "/")]
        if not rows:
            continue
        if directory == SERVER_DIR:
            lines += ["MÁY CHỦ PLUGIN KẾT NỐI — giải nén trên máy chủ, điền deploy/.env, chạy:",
                      "   docker compose -f deploy/compose.yaml --env-file deploy/.env up -d --build " + " ".join(services)]  # fmt: skip
        else:
            lines.append(f"BẢN MỞ RỘNG: {directory}")
            if first := step_plugins(directory):
                lines.append(f"   Cài và bật plugin {', '.join(first)} TRƯỚC gói: quy trình trong gói dùng bước của plugin này.")
        lines += [f"   - {path}   [{kind}] {note}".rstrip() for path, kind, note in rows]
        lines.append("")
    if services:
        lines += [
            "Plugin kết nối: sau khi Duyệt quyền, Desktiny hiện TOKEN và KHOÁ KÝ một lần — chép vào deploy/.env",
            "(<TÊN>_TOKEN, <TÊN>_SECRET) rồi chạy lại docker compose. Thêm máy chủ plugin vào PLUGIN_ALLOWED_HOSTS",
            "và PLUGIN_FRAME_SOURCES của Desktiny.",
            f"base_url của plugin kết nối: {'trỏ tới ' + host if host else 'http://localhost:92xx (đóng gói lại với --host <máy chủ> khi triển khai thật)'}.",
            "localhost chỉ dùng được khi Desktiny không chạy trong container. Desktiny chạy bằng Docker Compose trên cùng",
            "máy: đóng gói với --host <tên máy> và dùng deploy/compose.cung-may.yaml (README, mục Cùng một máy với Desktiny).",
            "",
        ]  # fmt: skip
    lines.append("Chi tiết: README.md của bộ mở rộng.")
    return "\n".join(lines) + "\n"


def build(host: str | None = None, out: Path = DIST, only: list[str] | None = None) -> list[tuple[str, str, str]]:
    """Check, then write the zips of the chosen packs and plugins (`only`, see `select`; all by default) under `out`;
    returns (path in out, kind, note) for each file."""
    issues = layout_problems()
    chosen = None if issues else select(only)
    issues = issues or all_problems(chosen)
    if issues:
        message = "\n".join(f"  {where}: {issue}" for where, found in issues.items() for issue in found)
        raise SystemExit(f"✗ Chưa đóng gói được, cần sửa:\n{message}")
    for name in chosen.packs:
        for note in pack_warnings(name):
            print(f"⚠ {pack_dir(name).relative_to(ROOT).as_posix()}: {note}", file=sys.stderr)
    if out.exists():
        shutil.rmtree(out)
    built: list[tuple[str, str, str]] = []

    def write(path: str, data: bytes, kind: str, note: str = ""):
        (out / path).parent.mkdir(parents=True, exist_ok=True)
        (out / path).write_bytes(data)
        built.append((path, kind, note))

    for name in chosen.packs:
        data = read_json(pack_dir(name) / "desktiny-pack.json")
        write(f"{expansion_of(pack_dir(name))}/goi-{name}-{data['version']}.zip", zipped(pack_files(name)),
              "gói giao diện", data["name"])  # fmt: skip
    packaged = plugins()[0]
    servers = [name for name in chosen.plugins if name not in packaged]
    for name in chosen.plugins:
        data = manifest(name, host)
        files = packaged_plugin_files(name) if name in packaged else connected_plugin_files(name, host)
        kind = "plugin đóng gói, không cần máy chủ" if name in packaged else f"plugin kết nối, máy chủ {data['base_url']}"
        home = expansion_of(plugin_dir(name))
        targets = [e for e in chosen.folders if e == home or name in borrowed(e)]
        for target in targets or [home]:
            note = data["name"] if target == home else f"{data['name']} (dùng chung với {home}; đã cài thì bỏ qua)"
            write(f"{target}/plugin-{name}-{data['version']}.zip", zipped(files), kind, note)
    if servers:
        write(f"{SERVER_DIR}/may-chu-plugin-{project_version()}.zip", zipped(server_files(servers)), "máy chủ",
              f"{len(servers)} plugin kết nối: " + ", ".join(servers))  # fmt: skip
    (out / "HUONG-DAN-CAI.txt").write_text(guide(built, host, servers), encoding="utf-8")
    return built


def main():
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")  # Windows consoles default to a code page without Vietnamese
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("chon", nargs="*", metavar="TÊN",
                        help="Chỉ đóng gói những thứ này: bản mở rộng (cả bản), gói, plugin (vd. nhan-su ky-so). "
                             "Bỏ trống = tất cả.")  # fmt: skip
    parser.add_argument("--chon", dest="menu", action="store_true", help="Hiện danh sách để chọn (build.bat dùng).")
    parser.add_argument("--host", "--base-url-host", dest="host",
                        help="Máy chủ thật của các plugin kết nối, ví dụ plugins.co-quan.vn")  # fmt: skip
    parser.add_argument("--out", type=Path, default=DIST, help="Thư mục kết quả (mặc định dist/).")
    args = parser.parse_args()
    only = args.chon
    if args.menu and not only and not layout_problems():
        only = ask()
    built = build(args.host, args.out, only)
    for path, kind, note in built:
        print(f"✓ {path}  ({kind})  {note}")
    print(f"\nĐã đóng gói {len(built)} tệp vào {args.out}. Xem {args.out / 'HUONG-DAN-CAI.txt'} để biết cài vào đâu.")


if __name__ == "__main__":
    main()
