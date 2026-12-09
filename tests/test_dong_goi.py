# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2026 Desktiny Expansion Pack contributors
"""The build: per expansion one .zip per pack and per plugin, a server bundle, an install guide; nothing if a
manifest is wrong."""

import io
import json
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import dong_goi  # noqa: E402

SERVER_ZIP = f"may-chu-plugin/may-chu-plugin-{dong_goi.project_version()}.zip"


def names(path: Path) -> set[str]:
    with zipfile.ZipFile(path) as archive:
        return set(archive.namelist())


def read(path: Path, member: str) -> dict:
    with zipfile.ZipFile(path) as archive:
        return json.loads(archive.read(member))


def test_each_expansion_gets_its_pack_and_plugins_as_zips_with_an_install_guide(tmp_path):
    out = tmp_path / "dist"
    (out / "cu.txt").parent.mkdir()
    (out / "cu.txt").write_text("bản cũ", encoding="utf-8")
    built = dong_goi.build(out=out)
    paths = {path for path, _, _ in built}
    assert not (out / "cu.txt").exists()  # the folder is emptied first
    assert dong_goi.expansions() == ["lang-nghe", "mot-cua-xa", "nhan-su", "quan-tri-du-lieu", "van-hanh", "van-thu"]
    assert {
        "nhan-su/goi-nhan-su-1.2.1.zip", "nhan-su/plugin-cham-cong-1.1.1.zip", "nhan-su/plugin-luong-kpi-1.3.0.zip",
        "nhan-su/plugin-nhac-han-1.1.2.zip", "mot-cua-xa/goi-mot-cua-xa-1.3.0.zip", "mot-cua-xa/plugin-so-van-ban-1.3.0.zip",
        "mot-cua-xa/plugin-ky-so-1.3.0.zip", "mot-cua-xa/plugin-tiep-nhan-1.3.0.zip", "mot-cua-xa/plugin-tinh-han-1.1.6.zip",
        "mot-cua-xa/plugin-doc-giay-to-1.1.4.zip", "van-thu/goi-van-thu-1.1.1.zip", "van-thu/plugin-so-van-ban-den-1.1.1.zip",
        # Văn thư borrows these from Một cửa: the same zips are also in its own folder.
        "van-thu/plugin-so-van-ban-1.3.0.zip", "van-thu/plugin-ky-so-1.3.0.zip", "van-thu/plugin-tinh-han-1.1.6.zip",
        "van-hanh/goi-van-hanh-1.0.0.zip", "van-hanh/plugin-cam-bien-1.1.1.zip", "mot-cua-xa/plugin-lich-hen-1.2.0.zip",
        "lang-nghe/goi-lang-nghe-1.0.0.zip", "lang-nghe/plugin-truy-xuat-1.1.0.zip",
        # Làng nghề borrows these two.
        "lang-nghe/plugin-cam-bien-1.1.1.zip", "lang-nghe/plugin-nhac-han-1.1.2.zip",
        "quan-tri-du-lieu/plugin-luu-tru-lich-su-1.0.0.zip", SERVER_ZIP,
    } == paths  # fmt: skip
    guide = (out / "HUONG-DAN-CAI.txt").read_text(encoding="utf-8")
    assert "Cài và bật plugin truy-xuat TRƯỚC gói" in guide and guide.count("TRƯỚC gói") == 1  # only lang-nghe needs it
    assert all(path in guide for path in paths)

    pack = out / "mot-cua-xa/goi-mot-cua-xa-1.3.0.zip"
    assert {"desktiny-pack.json", "assets/logo.svg", "processes/khai-sinh.json"} <= names(pack)
    tinh_han = names(out / "mot-cua-xa/plugin-tinh-han-1.1.6.zip")
    assert {"desktiny-plugin.json", "ui/tinh-han.html", "ui/desktiny-plugin-sdk.js", "ui/chung.css"} <= tinh_han
    assert {"ui/giao-dien.css", "ui/bieu-do.js", "ui/mo-rong.js", "ui/phong-chu/be-vietnam-pro-vietnamese-700-normal.woff2"} <= tinh_han
    # A connected plugin's zip is its manifest; its server is in the server bundle, in the same layout as here.
    assert names(out / "mot-cua-xa/plugin-so-van-ban-1.3.0.zip") == {"desktiny-plugin.json", "LICENSE", "NOTICE"}
    server = names(out / SERVER_ZIP)
    assert {"lib/mo_rong/server.py", "deploy/compose.yaml", "deploy/Dockerfile",
            "expansion/mot-cua-xa/plugins/so-van-ban/server.py", "expansion/nhan-su/plugins/cham-cong/server.py",
            "expansion/van-hanh/plugins/cam-bien/server.py", "sdk/cong.css", "sdk/giay.js",
            "expansion/lang-nghe/plugins/truy-xuat/gs1.py", "expansion/lang-nghe/plugins/truy-xuat/cong/lo.html"} <= server  # fmt: skip
    assert {"desktiny-pack.json", "processes/xu-ly-su-co-thiet-bi.json", "templates/su-co-cam-bien.json"} <= names(
        out / "van-hanh/goi-van-hanh-1.0.0.zip")  # fmt: skip
    assert not any("tinh-han" in path or "packs/" in path for path in server)
    assert not any("__pycache__" in path or path == "deploy/.env" for path in server)


def test_the_same_sources_give_the_same_zip(tmp_path):
    first, second = tmp_path / "a", tmp_path / "b"
    dong_goi.build(out=first)
    dong_goi.build(out=second)
    for path in first.rglob("*.zip"):
        assert path.read_bytes() == (second / path.relative_to(first)).read_bytes()


def test_host_points_connected_plugins_at_the_real_server(tmp_path):
    dong_goi.build("plugins.co-quan.vn", out=tmp_path)
    data = read(tmp_path / "mot-cua-xa/plugin-ky-so-1.3.0.zip", "desktiny-plugin.json")
    assert data["base_url"] == "https://plugins.co-quan.vn/ky-so"
    assert dong_goi.manifest("ky-so", "10.0.0.5")["base_url"] == "https://10.0.0.5/ky-so"  # dotted: proxied
    assert dong_goi.manifest("ky-so", "may-chu")["base_url"] == "http://may-chu:9204"
    assert "base_url" not in read(tmp_path / "mot-cua-xa/plugin-tinh-han-1.1.6.zip", "desktiny-plugin.json")


def test_only_the_chosen_packs_and_plugins_are_built(tmp_path):
    built = {path for path, _, _ in dong_goi.build(out=tmp_path, only=["tinh-han", "plugin-cham-cong, ky-so"])}
    assert built == {"mot-cua-xa/plugin-tinh-han-1.1.6.zip", "nhan-su/plugin-cham-cong-1.1.1.zip",
                     "mot-cua-xa/plugin-ky-so-1.3.0.zip", SERVER_ZIP}  # fmt: skip
    # The server bundle holds only the chosen connected plugins, and the guide starts just those services.
    server = names(tmp_path / SERVER_ZIP)
    assert "expansion/nhan-su/plugins/cham-cong/server.py" in server and "expansion/mot-cua-xa/plugins/ky-so/server.py" in server
    assert not any("so-van-ban" in path or "luong-kpi" in path for path in server)
    assert "up -d --build ky-so cham-cong" in (tmp_path / "HUONG-DAN-CAI.txt").read_text(encoding="utf-8")


def test_an_expansion_name_takes_all_of_it_and_goi_takes_only_the_pack(tmp_path):
    whole = dong_goi.select(["nhan-su"])
    assert whole.packs == ["nhan-su"] and whole.plugins == ["cham-cong", "luong-kpi", "nhac-han"]
    assert dong_goi.select(["goi-nhan-su"]).plugins == []
    # Packaged plugins only: no server bundle, no docker lines in the guide.
    built = {path for path, _, _ in dong_goi.build(out=tmp_path, only=["goi-mot-cua-xa", "doc-giay-to"])}
    assert built == {"mot-cua-xa/goi-mot-cua-xa-1.3.0.zip", "mot-cua-xa/plugin-doc-giay-to-1.1.4.zip"}
    assert "docker" not in (tmp_path / "HUONG-DAN-CAI.txt").read_text(encoding="utf-8")


def test_a_borrowing_expansion_builds_complete_without_opening_the_lenders_folder(tmp_path):
    chosen = dong_goi.select(["van-thu"])
    assert chosen.packs == ["van-thu"] and chosen.folders == ["van-thu"]
    assert set(chosen.plugins) == {"so-van-ban", "ky-so", "tinh-han", "so-van-ban-den"}
    built = {path for path, _, _ in dong_goi.build(out=tmp_path, only=["van-thu"])}
    assert all(path.startswith(("van-thu/", "may-chu-plugin/")) for path in built)
    assert (tmp_path / "van-thu/plugin-ky-so-1.3.0.zip").read_bytes() == dong_goi.zipped(dong_goi.connected_plugin_files("ky-so"))
    server = names(tmp_path / SERVER_ZIP)
    assert {"expansion/van-thu/plugins/so-van-ban-den/server.py", "expansion/mot-cua-xa/plugins/ky-so/server.py"} <= server
    # Building a lender's plugin on its own puts it in the lender's folder only.
    assert {p for p, _, _ in dong_goi.build(out=tmp_path, only=["ky-so"])} == {
        "mot-cua-xa/plugin-ky-so-1.3.0.zip", SERVER_ZIP}  # fmt: skip


def test_menu_numbers_follow_the_catalog_and_unknown_names_are_refused(tmp_path):
    items = dong_goi.catalog()
    assert [i.name for i in items[:2]] == ["lang-nghe", "truy-xuat"]  # expansion by expansion, pack first
    number = next(n for n, item in enumerate(items, 1) if item.name == "so-van-ban")
    assert dong_goi.select([f"{number} so-van-ban"]).plugins == ["so-van-ban"]  # once, even if chosen twice
    with pytest.raises(SystemExit, match="Không có: khong-co"):
        dong_goi.build(out=tmp_path / "dist", only=["khong-co"])
    assert not (tmp_path / "dist").exists()


def fake_root(tmp_path, monkeypatch) -> Path:
    root = tmp_path / "goc"
    for part in ("sdk", "lib", "deploy"):
        (root / part).mkdir(parents=True)
    monkeypatch.setattr(dong_goi, "ROOT", root)
    return root


def write_pack(folder: Path, **fields):
    folder.mkdir(parents=True)
    data = {"schema": "desktiny-pack/1", "id": "vn.thu.goi", "name": "Thử", "version": "1.0.0", **fields}
    (folder / "desktiny-pack.json").write_text(json.dumps(data), encoding="utf-8")


def test_a_broken_pack_stops_the_build(tmp_path, monkeypatch):
    root = fake_root(tmp_path, monkeypatch)
    write_pack(root / "expansion/thu/packs/thu", processes=["processes/mat.json"])
    assert dong_goi.pack_problems("thu") == ["Không có tệp processes/mat.json."]
    with pytest.raises(SystemExit, match="mat.json"):
        dong_goi.build(out=tmp_path / "dist")
    assert not (tmp_path / "dist").exists()


def test_borrowing_a_plugin_that_is_not_elsewhere_stops_the_build(tmp_path, monkeypatch):
    root = fake_root(tmp_path, monkeypatch)
    write_pack(root / "expansion/mot/packs/mot")
    (root / "expansion/mot/dung-chung.json").write_text('{"plugins": ["khong-co"]}', encoding="utf-8")
    with pytest.raises(SystemExit, match="khong-co"):
        dong_goi.build(out=tmp_path / "dist")


def test_the_same_name_in_two_expansions_stops_the_build(tmp_path, monkeypatch):
    root = fake_root(tmp_path, monkeypatch)
    write_pack(root / "expansion/mot/packs/chung")
    write_pack(root / "expansion/hai/packs/chung")
    with pytest.raises(SystemExit, match="trùng.*chung"):
        dong_goi.build(out=tmp_path / "dist")


def test_a_settings_title_desktiny_would_refuse_stops_the_build(tmp_path, monkeypatch):
    """Desktiny refuses a title over 80 characters; the build used to pass it (Ký số, 28/11/2026)."""
    root = fake_root(tmp_path, monkeypatch)
    folder = root / "expansion/thu/plugins/dai"
    folder.mkdir(parents=True)
    manifest = {"schema": "desktiny-plugin/1", "id": "vn.thu.dai", "name": "Dài", "version": "1.0.0", "license": "Apache-2.0",
                "base_url": "http://localhost:9299", "settings_schema": {"type": "object", "properties": {
                    "khoa": {"type": "string", "title": "Khoá ký của cơ quan dùng để ký phiếu xác nhận của mọi văn bản được ký số trong hệ thống"}}}}  # fmt: skip
    (folder / "desktiny-plugin.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")
    with pytest.raises(SystemExit, match="settings_schema › khoa: title"):
        dong_goi.build(out=tmp_path / "dist")


def test_a_dossier_flow_without_an_ending_is_reported_but_still_built(tmp_path, capsys):
    import dong_goi

    ends_on_notify = {"graph": {"nodes": [{"id": "t", "type": "trigger"}, {"id": "a", "type": "approval"}, {"id": "n", "type": "notify", "label": "Báo"}],
                                "edges": [{"source": "t", "target": "a"}, {"source": "a", "target": "n"}]}}
    notes = dong_goi.flow_notes(ends_on_notify)
    assert len(notes) == 1 and "Báo" in notes[0] and "0.4.0" in notes[0]
    finished = {"graph": {"nodes": [*ends_on_notify["graph"]["nodes"], {"id": "x", "type": "finish"}],
                          "edges": [*ends_on_notify["graph"]["edges"], {"source": "n", "target": "x"}]}}
    assert dong_goi.flow_notes(finished) == []
    # Every shipped pack now ends each path explicitly.
    for name in ("nhan-su", "mot-cua-xa", "van-thu", "van-hanh"):
        assert dong_goi.pack_warnings(name) == [], name


def test_every_zip_carries_its_licences(tmp_path):
    """Một tệp .zip chuyển đi một mình vẫn kèm giấy phép: Apache LICENSE và NOTICE ở mọi gói; gói có phông và SDK trang
    thêm THIRD_PARTY_NOTICES.md và hai bản OFL cạnh phông."""
    out = tmp_path / "dist"
    dong_goi.build(out=out)
    zips = sorted(out.rglob("*.zip"))
    assert zips
    for path in zips:
        inside = names(path)
        assert {"LICENSE", "NOTICE"} <= inside, path.name
        if any(name.endswith(".woff2") for name in inside):
            fonts = {n.rsplit("/", 1)[0] for n in inside if n.endswith(".woff2")}
            for folder in fonts:
                assert {f"{folder}/OFL-BeVietnamPro.txt", f"{folder}/OFL-SourceSans3.txt"} <= inside, path.name
        if any(name.endswith("desktiny-plugin-sdk.js") for name in inside) and path.name.startswith("plugin-"):
            assert "THIRD_PARTY_NOTICES.md" in inside, path.name
    with zipfile.ZipFile(next(p for p in zips if p.name.startswith("plugin-") and "ui/desktiny-plugin-sdk.js" in names(p))) as z:
        notices = z.read("THIRD_PARTY_NOTICES.md").decode()
        assert "SIL OFL 1.1" in notices and "Apache-2.0" in notices
        assert b"Apache License" in z.read("LICENSE")


def test_files_in_a_zip_are_readable_by_the_plugin_user_after_unzip():
    """Python's default mode for a zip entry is 0600: unpacked on Linux, the image's non-root user could not read it."""
    with zipfile.ZipFile(io.BytesIO(dong_goi.zipped({"lib/a.py": b"1"}))) as archive:
        entry = archive.infolist()[0]
    assert (entry.create_system, entry.external_attr >> 16) == (3, 0o100644)


def test_every_one_stop_process_ends_by_handing_the_result_over_at_the_counter():
    """The last step is the officer who took the dossier in giving the result back, not a notice to that officer."""
    for path in sorted((dong_goi.ROOT / "expansion/mot-cua-xa/packs/mot-cua-xa/processes").glob("*.json")):
        graph = json.loads(path.read_text(encoding="utf-8"))["graph"]
        nodes = {n["id"]: n for n in graph["nodes"]}
        hand = nodes.get("tra_ket_qua")
        assert hand and hand["type"] == "input" and hand["label"] == "Trả kết quả cho người dân tại quầy", path.name
        # No deadline: the citizen chooses when to come, and their delay must not make the office "quá hạn".
        assert hand["data"]["resolver"] == "owner" and not hand["data"].get("due_in_days"), path.name
        assert [f["key"] for f in hand["data"]["fields"]] == ["ngay_tra", "nguoi_nhan"], path.name
        notice = nodes.get("bao_co_ket_qua")  # the officer still hears that the result is ready
        assert notice and notice["type"] == "notify" and notice["data"]["recipients"] == ["owner"], path.name
        assert [e["target"] for e in graph["edges"] if e["source"] == "bao_co_ket_qua"] == ["tra_ket_qua"], path.name
        assert [e["source"] for e in graph["edges"] if e["target"] == "tra_ket_qua"] == ["bao_co_ket_qua"], path.name
        out = [e for e in graph["edges"] if e["source"] == "tra_ket_qua"]
        assert [(e["branch"], nodes[e["target"]]["type"]) for e in out] == [("submitted", "finish")], path.name

