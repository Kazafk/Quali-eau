import os
import zipfile

from datetime import date

from pipeline.download_data import _extract, download_all, annees_utiles, zips_a_telecharger, RAW_DIR


def test_extract_creates_year_directory_with_files(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.download_data.RAW_DIR", str(tmp_path))
    zip_path = tmp_path / "dis-2099.zip"
    with zipfile.ZipFile(zip_path, "w") as z:
        z.writestr("DIS_PLV_2099.txt", "cddept,referenceprel\n001,ABC\n")
        z.writestr("DIS_RESULT_2099.txt", "cddept,referenceprel\n001,ABC\n")

    dest_dir = _extract(str(zip_path), 2099)

    assert os.path.isdir(dest_dir)
    assert set(os.listdir(dest_dir)) == {"DIS_PLV_2099.txt", "DIS_RESULT_2099.txt"}


def test_download_all_skips_when_local_size_matches_remote(tmp_path, monkeypatch):
    monkeypatch.setattr("pipeline.download_data.RAW_DIR", str(tmp_path))
    monkeypatch.setattr("pipeline.download_data.ZIPS", [
        {"year": 2099, "filename": "dis-2099.zip", "url": "https://example.invalid/dis-2099.zip"},
    ])
    zip_path = tmp_path / "dis-2099.zip"
    with zipfile.ZipFile(zip_path, "w") as z:
        z.writestr("DIS_PLV_2099.txt", "x\n")
    local_size = os.path.getsize(zip_path)

    calls = {"download": 0}

    def fake_remote_size(url):
        return local_size

    def fake_download(url, dest):
        calls["download"] += 1

    monkeypatch.setattr("pipeline.download_data._remote_size", fake_remote_size)
    monkeypatch.setattr("pipeline.download_data._download", fake_download)

    download_all(aujourdhui=date(2099, 6, 1))

    assert calls["download"] == 0  # size matches -> no re-download
    assert os.path.isdir(tmp_path / "2099")  # but extraction still ran


def test_annees_utiles_couvre_la_fenetre_de_730_jours():
    assert annees_utiles(date(2026, 8, 1)) == {2024, 2025, 2026}
    assert annees_utiles(date(2027, 1, 15)) == {2025, 2026, 2027}


def test_zips_a_telecharger_ecarte_les_annees_hors_fenetre(monkeypatch):
    monkeypatch.setattr("pipeline.download_data.ZIPS", [
        {"year": y, "filename": f"dis-{y}.zip", "url": "https://example.invalid/"} for y in (2023, 2024, 2025, 2026)
    ])
    assert [z["year"] for z in zips_a_telecharger(date(2026, 8, 1))] == [2024, 2025, 2026]


def test_zips_a_telecharger_signale_l_annee_en_cours_manquante(monkeypatch, capsys):
    monkeypatch.setattr("pipeline.download_data.ZIPS", [
        {"year": 2026, "filename": "dis-2026.zip", "url": "https://example.invalid/"},
    ])
    zips_a_telecharger(date(2027, 1, 15))
    assert "2027" in capsys.readouterr().out
